import secrets

from flask import Blueprint, jsonify, request, session

from models.stylist_engine import get_style_advice
from models.stylist_conversation_model import clear_history, get_history, record_demand_signal, save_turn


stylist_bp = Blueprint('stylist', __name__)


def _owner(admin_mode=False):
    if admin_mode:
        return 'employee', str(session.get('employee_id') or session.get('admin_id'))
    customer_id = session.get('user_id') or session.get('customer_id')
    if customer_id:
        return 'customer', str(customer_id)
    if not session.get('_visitor_key'):
        session['_visitor_key'] = secrets.token_urlsafe(18)
    return 'visitor', str(session['_visitor_key'])


def _chat_response(admin_mode=False):
    data = request.get_json(silent=True) or {}
    message = ' '.join(str(data.get('message') or '').split())
    if len(message) > 500:
        return jsonify({'status': 'error', 'message': 'Tin nhắn tối đa 500 ký tự.'}), 400
    if not message and not (data.get('height_cm') and data.get('weight_kg')):
        return jsonify({'status': 'error', 'message': 'Hãy nhập nhu cầu hoặc đủ chiều cao và cân nặng.'}), 400
    owner_type, owner_key = _owner(admin_mode)
    try:
        result = get_style_advice(
            message,
            product_id=data.get('product_id'),
            height_cm=data.get('height_cm'),
            weight_kg=data.get('weight_kg'),
            admin_mode=admin_mode,
        )
        if message:
            save_turn(owner_type, owner_key, 'user', message)
            if not admin_mode:
                record_demand_signal(message, result.get('intent', 'catalog'))
        save_turn(owner_type, owner_key, 'assistant', result.get('reply', ''), result.get('products', []))
        return jsonify({'status': 'success', **result})
    except Exception as exc:
        print('Lỗi trợ lý phối đồ:', exc)
        return jsonify({
            'status': 'error',
            'message': 'Mình chưa lấy được gợi ý lúc này. Bạn có thể thử lại sau hoặc lọc sản phẩm theo danh mục.',
        }), 500


@stylist_bp.route('/api/stylist/chat', methods=['POST'])
def chat():
    return _chat_response()


@stylist_bp.route('/api/stylist/history', methods=['GET'])
def history():
    owner_type, owner_key = _owner()
    return jsonify({'status': 'success', 'messages': get_history(owner_type, owner_key)})


@stylist_bp.route('/api/stylist/history/clear', methods=['POST'])
def clear():
    owner_type, owner_key = _owner()
    clear_history(owner_type, owner_key)
    return jsonify({'status': 'success'})


@stylist_bp.route('/admin/api/stylist/chat', methods=['POST'])
def admin_chat():
    return _chat_response(admin_mode=True)


@stylist_bp.route('/admin/api/stylist/history', methods=['GET'])
def admin_history():
    owner_type, owner_key = _owner(admin_mode=True)
    return jsonify({'status': 'success', 'messages': get_history(owner_type, owner_key)})


@stylist_bp.route('/admin/api/stylist/history/clear', methods=['POST'])
def admin_clear():
    owner_type, owner_key = _owner(admin_mode=True)
    clear_history(owner_type, owner_key)
    return jsonify({'status': 'success'})
