import os
import secrets
import threading
import time

from flask import Flask, flash, jsonify, redirect, request, session, url_for

from controllers.admin_audit_controller import admin_audit_bp
from controllers.admin_customer_controller import admin_customer_bp
from controllers.admin_dashboard_controller import admin_dashboard_bp
from controllers.admin_employee_controller import admin_emp_bp
from controllers.admin_manufacturer_controller import admin_nsx_bp
from controllers.admin_order_controller import admin_order_bp
from controllers.admin_product_controller import admin_product_bp
from controllers.admin_report_controller import admin_report_bp
from controllers.admin_revenue_controller import admin_revenue_bp
from controllers.admin_voucher_controller import admin_voucher_bp
from controllers.auth_controller import auth_bp
from controllers.cart_controller import cart_bp
from controllers.checkout_controller import checkout_bp
from controllers.contact_controller import contact_bp
from controllers.home_controller import home_bp
from controllers.payment_controller import payment_bp
from controllers.product_controller import product_bp
from controllers.profile_controller import profile_bp
from controllers.store_collection_controller import store_collection_bp
from controllers.stylist_controller import stylist_bp
from controllers.user_pages_controller import user_pages_bp
from utils.db_migrations import migrate_database
from utils.admin_permissions import active_page_grants, has_active_page_grant, page_key_for_path


app = Flask(__name__)

secret_key = os.environ.get('FLASK_SECRET_KEY', '').strip()
production_mode = os.environ.get('APP_ENV', '').lower() == 'production' or os.environ.get('FLASK_ENV', '').lower() == 'production'
if not secret_key:
    if production_mode:
        raise RuntimeError('FLASK_SECRET_KEY must be configured before running in production.')
    secret_key = secrets.token_hex(32)
    app.logger.warning('FLASK_SECRET_KEY is not set; sessions will reset when the process restarts.')
secure_cookie_setting = os.environ.get('SESSION_COOKIE_SECURE')
secure_cookie = production_mode if secure_cookie_setting is None else secure_cookie_setting.lower() in ('1', 'true', 'yes')
app.config.update(
    SECRET_KEY=secret_key,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=secure_cookie,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)
migrate_database()


@app.context_processor
def inject_temporary_admin_navigation():
    employee_id = session.get('employee_id')
    role = session.get('employee_role')
    if not employee_id or role == 'Quản lý':
        menu = [
            ('dashboard','Tổng quan','/admin/dashboard','fa-house'),('orders','Đơn hàng','/admin/orders','fa-cart-flatbed'),
            ('employees','Nhân viên','/admin/employees','fa-user-group'),('products','Sản phẩm & kho','/admin/products','fa-box'),
            ('customers','Khách hàng','/admin/customers','fa-users'),
            ('manufacturers','Thương hiệu','/admin/manufacturers','fa-industry'),('demand','Nhu cầu & xu hướng','/admin/demand','fa-arrow-trend-up'),
            ('reports','Vận hành','/admin/reports','fa-chart-pie'),('revenue','Doanh thu','/admin/revenue','fa-hand-holding-dollar'),
            ('vouchers','Khuyến mãi','/admin/vouchers','fa-ticket'),('audit','Nhật ký','/admin/audit-logs','fa-file-lines'),
        ]
        return {'temporary_admin_pages': [], 'admin_visible_pages': [{'key':k,'label':n,'href':u,'icon':i} for k,n,u,i in menu] if role == 'Quản lý' else []}
    routes = {
        'dashboard': ('Tổng quan', '/admin/dashboard', 'fa-house', {'NV Kho','NV xác nhận đơn'}),
        'orders': ('Đơn hàng', '/admin/orders', 'fa-cart-flatbed', {'NV xác nhận đơn'}),
        'products': ('Sản phẩm & kho', '/admin/products', 'fa-box', {'NV Kho'}),
        'customers': ('Khách hàng', '/admin/customers', 'fa-users', set()),
        'manufacturers': ('Thương hiệu', '/admin/manufacturers', 'fa-industry', set()),
        'demand': ('Nhu cầu & xu hướng', '/admin/demand', 'fa-arrow-trend-up', set()),
        'reports': ('Báo cáo & phản hồi', '/admin/reports', 'fa-chart-pie', set()),
        'revenue': ('Doanh thu', '/admin/revenue', 'fa-hand-holding-dollar', set()),
        'vouchers': ('Khuyến mãi', '/admin/vouchers', 'fa-ticket', set()),
        'audit': ('Nhật ký', '/admin/audit-logs', 'fa-file-lines', set()),
    }
    grants = {grant['page_key']: grant for grant in active_page_grants(employee_id)}
    items, visible = [], []
    all_pages = [(key, value[0], value[1], value[2], value[3]) for key,value in routes.items()]
    for key,label,href,icon,base_roles in all_pages:
        if role in base_roles or key in grants:
            visible.append({'key':key,'label':label,'href':href,'icon':icon})
    for grant in active_page_grants(employee_id):
        item = routes.get(grant['page_key'])
        if item and role not in item[3]:
            items.append({'label': item[0], 'href': item[1], 'icon': item[2], 'expires_at': grant['expires_at']})
    return {'temporary_admin_pages': items, 'admin_visible_pages': visible}

_payment_cleanup_lock = threading.Lock()
_payment_cleanup_last = 0.0


@app.before_request
def expire_abandoned_online_orders():
    global _payment_cleanup_last
    now = time.monotonic()
    if now - _payment_cleanup_last < 60 or not _payment_cleanup_lock.acquire(blocking=False):
        return None
    try:
        from models.payment_model import expire_stale_payment_orders
        expire_stale_payment_orders()
        _payment_cleanup_last = now
    finally:
        _payment_cleanup_lock.release()
    return None


@app.before_request
def enforce_admin_access():
    if not request.path.startswith('/admin'):
        return None
    if not session.get('admin_id'):
        if request.path.startswith('/admin/api/') or request.is_json:
            return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập quản trị.'}), 401
        return redirect(url_for('auth.login', next=request.url))

    role = session.get('employee_role')
    if role == 'Quản lý':
        return None
    page_key = page_key_for_path(request.path)
    baseline_roles = {
        'dashboard': {'NV Kho', 'NV xác nhận đơn'},
        'products': {'NV Kho'},
        'orders': {'NV xác nhận đơn'},
    }
    allowed_by_role = role in baseline_roles.get(page_key, set())
    allowed_by_grant = has_active_page_grant(session.get('employee_id'), page_key)
    if not allowed_by_role and not allowed_by_grant:
        if request.path.startswith('/admin/api/') or request.is_json:
            return jsonify({'status': 'forbidden', 'message': 'Bạn không có quyền thực hiện thao tác này.'}), 403
        flash('Bạn không có quyền truy cập trang quản trị này.', 'error')
        destination = '/admin/orders' if role == 'NV xác nhận đơn' else '/admin/products' if role == 'NV Kho' else '/login'
        return redirect(destination)
    return None


for blueprint in (
    auth_bp, home_bp, product_bp, profile_bp, cart_bp, checkout_bp,
    admin_order_bp, admin_product_bp, admin_nsx_bp, admin_customer_bp,
    admin_emp_bp, admin_report_bp, contact_bp, admin_revenue_bp,
    admin_dashboard_bp, store_collection_bp, admin_voucher_bp,
    admin_audit_bp, user_pages_bp, payment_bp,
    stylist_bp,
):
    app.register_blueprint(blueprint)


if __name__ == '__main__':
    app.run(debug=False)
