from flask import Blueprint, render_template, request, jsonify
from models.admin_customer_model import get_all_customers, toggle_customer_status, update_customer_points, get_customer_orders



from flask import Blueprint, render_template, request, session
from models.admin_customer_model import get_all_customers
# from utils.decorators import role_required (Nếu bạn có dùng)

admin_customer_bp = Blueprint('admin_customer', __name__, url_prefix='/admin')


@admin_customer_bp.route('/customers')
# @role_required('Quản lý', 'NV xác nhận đơn')
def manage_customers():
    search = request.args.get('search', '')
    loai_kh = request.args.get('loai_kh', '')
    
    # Bắt buộc ép kiểu page về int để phân trang chạy chuẩn
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
        
    customers, total_pages = get_all_customers(search, loai_kh, page, limit=10)
    
    return render_template('admin/customers.html', 
                           customers=customers, 
                           search=search, 
                           loai_kh=loai_kh,
                           current_page=page, 
                           total_pages=total_pages)

@admin_customer_bp.route('/api/customer/toggle', methods=['POST'])
def api_toggle_cust():
    data = request.get_json()
    success, new_status = toggle_customer_status(data.get('id'))
    return jsonify({'status': 'success', 'new_status': new_status})

@admin_customer_bp.route('/api/customer/orders/<int:cust_id>')
def api_cust_orders(cust_id):
    orders = get_customer_orders(cust_id)
    return jsonify({'status': 'success', 'data': orders})