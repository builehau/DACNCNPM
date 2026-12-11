from flask import Blueprint, render_template, request, jsonify, abort, session
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from models.admin_order_model import get_db_connection, get_filtered_orders, get_order_by_id, update_order_status
from utils.decorators import role_required # Phân quyền

admin_order_bp = Blueprint('admin_order', __name__, url_prefix='/admin')

# 1. TRANG DANH SÁCH ĐƠN HÀNG
@admin_order_bp.route('/orders')
@role_required('Quản lý', 'NV xác nhận đơn')
def manage_orders():
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    period = request.args.get('period', '')
    if period == 'week' and not start_date and not end_date:
        today = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
        start_date = (today - timedelta(days=today.weekday())).isoformat()
        end_date = today.isoformat()
    month = request.args.get('month', '')
    year = request.args.get('year', '')

    orders, years = get_filtered_orders(search, status, start_date, end_date, month, year)

    return render_template('admin/orders.html', 
                           orders=orders, years=years,
                           search=search, status=status, 
                           start_date=start_date, end_date=end_date, 
                           month=month, year=year, period=period)

# 2. TRANG CHI TIẾT ĐƠN HÀNG (Sửa lỗi 404 Not Found)
@admin_order_bp.route('/order/<int:order_id>')
@role_required('Quản lý', 'NV xác nhận đơn')
def order_detail(order_id):
    order = get_order_by_id(order_id)
    if not order:
        abort(404) # Trả về lỗi 404 nếu mã đơn hàng không tồn tại
    
    return render_template('admin/order_detail.html', order=order)

# 3. API CẬP NHẬT TRẠNG THÁI ĐƠN HÀNG (Khi bấm nút trong trang Chi tiết)
@admin_order_bp.route('/api/order/update-status', methods=['POST'])
@role_required('Quản lý', 'NV xác nhận đơn')
def api_update_status():
    data = request.get_json()
    order_id = data.get('order_id')
    status = data.get('status')
    emp_id = session.get('employee_id', 1)
    if update_order_status(order_id, status, emp_id):
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error', 'message': 'Không thể cập nhật trạng thái'}), 500

def get_order_by_id(order_id):
    conn = get_db_connection()
    try:
        order_query = "SELECT i.*, c.ten_kh, c.sdt, c.dia_chi as dia_chi_kh, c.email FROM invoices i JOIN customers c ON i.ma_kh = c.id WHERE i.id = ?"
        order_row = conn.execute(order_query, (order_id,)).fetchone()
        if not order_row: return None
        order = dict(order_row)
        
        # ---- TÍNH NĂNG NHẬN DIỆN BOM HÀNG ----
        # Đếm xem khách hàng này đã từng hủy bao nhiêu đơn trong quá khứ
        cancel_count = conn.execute(
            "SELECT COUNT(*) FROM invoices WHERE ma_kh = ? AND trang_thai = 'Đã hủy'", 
            (order['ma_kh'],)
        ).fetchone()[0]
        
        # Nếu hủy từ 2 đơn trở lên -> Cảnh báo đỏ
        order['is_fraud_warning'] = True if cancel_count >= 2 else False
        order['cancel_history_count'] = cancel_count
        # --------------------------------------

        items_query = "SELECT d.*, p.ten_sp, p.hinh_anh, p.ma_sp FROM invoice_details d JOIN products p ON d.ma_sp = p.id WHERE d.ma_hd = ?"
        order['items'] = [dict(row) for row in conn.execute(items_query, (order_id,)).fetchall()]
        return order
    finally:
        conn.close()
