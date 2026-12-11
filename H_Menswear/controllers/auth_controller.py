from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from models.admin_model import get_employee_by_email, update_employee_password_hash
from models.customer_model import create_customer, get_customer_by_email, update_customer_password_hash


auth_bp = Blueprint('auth', __name__)


def _password_matches(stored, supplied):
    if not stored or not supplied:
        return False
    if stored == supplied:  # Legacy data is upgraded to a password hash on successful login.
        return True
    try:
        return check_password_hash(stored, supplied)
    except (ValueError, TypeError):
        return False


def _safe_next(target):
    if not target:
        return None
    if target.startswith('//') or '\\' in target:
        return None
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        if parsed.netloc != request.host or parsed.scheme not in ('http', 'https'):
            return None
    if not parsed.path.startswith('/') or parsed.path.startswith('//'):
        return None
    return target


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('user/register.html')

    fullname = ' '.join(request.form.get('fullname', '').split())
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')
    if len(fullname) < 2 or len(fullname) > 100:
        flash('Vui lòng nhập họ tên từ 2 đến 100 ký tự.', 'error')
        return render_template('user/register.html'), 400
    if len(email) > 254 or '@' not in email or email.startswith('@') or email.endswith('@'):
        flash('Địa chỉ email chưa hợp lệ.', 'error')
        return render_template('user/register.html'), 400
    if len(password) < 8 or len(password) > 256:
        flash('Mật khẩu cần có ít nhất 8 ký tự.', 'error')
        return render_template('user/register.html'), 400
    if password != confirm_password:
        flash('Mật khẩu xác nhận chưa khớp.', 'error')
        return render_template('user/register.html'), 400
    if not create_customer(fullname, email, password):
        flash('Email đã được sử dụng hoặc chưa thể tạo tài khoản. Vui lòng thử lại.', 'error')
        return render_template('user/register.html'), 400
    flash('Tạo tài khoản thành công. Vui lòng đăng nhập.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        next_url = _safe_next(request.form.get('next') or request.args.get('next'))

        admin = get_employee_by_email(email)
        if admin and _password_matches(admin['password'], password):
            if admin['password'] == password:
                update_employee_password_hash(admin['id'], generate_password_hash(password))
            session.clear()
            session['admin_id'] = admin['id_nv']
            session['employee_id'] = admin['id_nv']
            session['admin_email'] = admin['email']
            session['role'] = 'admin'
            session['employee_name'] = admin['ten_nv']
            session['employee_role'] = admin['chuc_vu']
            flash('Đăng nhập quản trị thành công.', 'success')
            return redirect(next_url or url_for('admin_dashboard.dashboard'))

        customer_row = get_customer_by_email(email)
        if customer_row:
            customer = dict(customer_row)
            if _password_matches(customer['password'], password):
                if customer['password'] == password:
                    update_customer_password_hash(customer['id'], generate_password_hash(password))
                session.clear()
                session['customer_id'] = customer['id']
                session['user_id'] = customer['id']
                session['customer_name'] = customer['ten_kh']
                session['customer_role'] = customer['loai_kh']
                flash('Đăng nhập thành công.', 'success')
                return redirect(next_url or url_for('home.index'))

        flash('Email hoặc mật khẩu không chính xác.', 'error')
        return redirect(url_for('auth.login', next=next_url) if next_url else url_for('auth.login'))

    next_url = _safe_next(request.args.get('next'))
    return render_template('user/login.html', next_url=next_url)


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Bạn đã đăng xuất thành công.', 'success')
    return redirect(url_for('auth.login'))
