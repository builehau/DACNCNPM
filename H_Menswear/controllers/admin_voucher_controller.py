from flask import Blueprint, render_template, request, jsonify, session
from models.admin_voucher_model import get_all_vouchers, save_voucher, delete_voucher

admin_voucher_bp = Blueprint('admin_voucher', __name__, url_prefix='/admin')

@admin_voucher_bp.route('/vouchers')
def manage_vouchers():
    vouchers = get_all_vouchers()
    return render_template('admin/vouchers.html', vouchers=vouchers)

@admin_voucher_bp.route('/api/voucher/save', methods=['POST'])
def api_save_voucher():
    data = request.get_json()
    voucher_id = data.get('id')
    success, msg = save_voucher(data, voucher_id)
    if success:
        return jsonify({'status': 'success', 'message': msg})
    return jsonify({'status': 'error', 'message': msg}), 400

@admin_voucher_bp.route('/api/voucher/delete', methods=['POST'])
def api_delete_voucher():
    data = request.get_json()
    success, msg = delete_voucher(data.get('id'))
    if success:
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error', 'message': msg}), 400