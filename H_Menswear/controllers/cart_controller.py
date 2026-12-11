from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from models.cart_model import add_to_cart, get_cart_items, remove_item, update_item_qty


cart_bp = Blueprint('cart', __name__)


def _customer_id():
    return session.get('user_id') or session.get('customer_id')


@cart_bp.route('/cart')
def cart():
    customer_id = _customer_id()
    if not customer_id:
        return redirect(url_for('auth.login', next='/cart'))
    items, total = get_cart_items(customer_id)
    total_qty = sum(int(item['so_luong']) for item in items)
    return render_template('user/cart.html', items=items, tong_tien=total, total_qty=total_qty)


@cart_bp.route('/api/cart/add', methods=['POST'])
def api_add_to_cart():
    customer_id = _customer_id()
    if not customer_id:
        return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập.'}), 401
    data = request.get_json(silent=True) or {}
    success, message = add_to_cart(customer_id, data.get('product_id'), data.get('quantity', 1), data.get('size'))
    return jsonify({'status': 'success' if success else 'error', 'message': message}), (200 if success else 400)


@cart_bp.route('/api/cart/update', methods=['POST'])
def api_update_qty():
    customer_id = _customer_id()
    if not customer_id:
        return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập.'}), 401
    data = request.get_json(silent=True) or {}
    success, message = update_item_qty(customer_id, data.get('detail_id'), data.get('qty'))
    return jsonify({'status': 'success' if success else 'error', 'message': message}), (200 if success else 400)


@cart_bp.route('/api/cart/remove', methods=['POST'])
def api_remove_item():
    customer_id = _customer_id()
    if not customer_id:
        return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập.'}), 401
    data = request.get_json(silent=True) or {}
    success, message = remove_item(customer_id, data.get('detail_id'))
    return jsonify({'status': 'success' if success else 'error', 'message': message}), (200 if success else 400)
