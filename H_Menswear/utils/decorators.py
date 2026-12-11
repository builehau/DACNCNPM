from functools import wraps
from flask import session, flash, redirect, request, jsonify, url_for
from utils.admin_permissions import has_active_page_grant, page_key_for_path

def role_required(*allowed_roles):
    """Decorator kiểm tra quyền truy cập dựa vào chức vụ nhân viên"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 1. Kiểm tra xem đã đăng nhập chưa
            if 'admin_id' not in session:
                if request.path.startswith('/admin/api/') or request.is_json:
                    return jsonify({'status':'unauthorized','message':'Vui lòng đăng nhập quản trị.'}),401
                flash('Vui lòng đăng nhập vào hệ thống quản trị!', 'error')
                return redirect(url_for('auth.login'))
            
            user_role = session.get('employee_role')
            
            # 2. 'Quản lý' có toàn quyền (Bypass check)
            if user_role == 'Quản lý':
                return f(*args, **kwargs)
            
            # 3. Kiểm tra các quyền khác
            page_key = page_key_for_path(request.path)
            temporary_access = has_active_page_grant(session.get('employee_id'), page_key)
            if user_role not in allowed_roles and not temporary_access:
                if request.path.startswith('/admin/api/') or request.is_json:
                    return jsonify({'status':'forbidden','message':'Bạn không có quyền thực hiện thao tác này.'}),403
                flash('Truy cập bị từ chối! Bạn không có quyền xem trang này.', 'error')
                
                # Chuyển hướng về trang làm việc tương ứng với chức vụ
                if user_role == 'NV xác nhận đơn':
                    return redirect('/admin/orders')
                elif user_role == 'NV Kho':
                    return redirect('/admin/products')
                else:
                    return redirect('/login')
                    
            return f(*args, **kwargs)
        return decorated_function
    return decorator
