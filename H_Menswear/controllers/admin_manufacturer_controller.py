from flask import Blueprint, render_template, request, jsonify
from models.admin_manufacturer_model import get_all_manufacturers, save_manufacturer, delete_manufacturer, get_products_by_nsx

admin_nsx_bp = Blueprint('admin_nsx', __name__, url_prefix='/admin')

@admin_nsx_bp.route('/manufacturers')
def manage_manufacturers():
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    limit = 10 # Số lượng NSX mỗi trang
    
    nsx_list, total_pages = get_all_manufacturers(search, page, limit)
    
    return render_template('admin/manufacturers.html', 
                           manufacturers=nsx_list,
                           search=search,
                           current_page=page,
                           total_pages=total_pages)

@admin_nsx_bp.route('/api/manufacturer/save', methods=['POST'])
def api_save_manufacturer():
    data = request.get_json()
    nsx_id = data.pop('id', None)
    success, msg = save_manufacturer(data, nsx_id)
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@admin_nsx_bp.route('/api/manufacturer/delete', methods=['POST'])
def api_delete_manufacturer():
    data = request.get_json()
    success, msg = delete_manufacturer(data.get('id'))
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@admin_nsx_bp.route('/api/manufacturer/<int:nsx_id>/products', methods=['GET'])
def api_get_nsx_products(nsx_id):
    products = get_products_by_nsx(nsx_id)
    return jsonify({'status': 'success', 'data': products})