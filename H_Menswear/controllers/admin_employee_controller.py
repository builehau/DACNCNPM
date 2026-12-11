from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, jsonify, session
from models.admin_employee_model import (
    ADMIN_PAGE_OPTIONS, get_all_employees, get_roles, save_employee, delete_employee,
    get_employee_page_permissions, grant_employee_page, revoke_employee_page,
)

admin_emp_bp = Blueprint('admin_emp', __name__, url_prefix='/admin')

@admin_emp_bp.route('/employees')
def manage_employees():
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    
    employees, total_pages = get_all_employees(search, page, 10)
    roles = get_roles()
    
    return render_template('admin/employees.html', 
                           employees=employees, 
                           roles=roles,
                           search=search, 
                           current_page=page, 
                           total_pages=total_pages,
                           page_options=ADMIN_PAGE_OPTIONS)

@admin_emp_bp.route('/api/employee/save', methods=['POST'])
def api_save_emp():
    data = request.get_json()
    emp_id = data.pop('id', None)
    success, msg = save_employee(data, emp_id)
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@admin_emp_bp.route('/api/employee/delete', methods=['POST'])
def api_delete_emp():
    data = request.get_json()
    success, msg = delete_employee(data.get('id'))
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@admin_emp_bp.route('/api/employee/<int:employee_id>/permissions')
def api_employee_permissions(employee_id):
    return jsonify({'status': 'success', 'permissions': get_employee_page_permissions(employee_id)})

@admin_emp_bp.route('/api/employee/permission/grant', methods=['POST'])
def api_grant_employee_permission():
    data = request.get_json(silent=True) or {}
    duration = data.get('duration_minutes')
    if duration in (15, 30, 1440, 2880, '15', '30', '1440', '2880'):
        starts_at = datetime.now(timezone.utc)
        expires_at = starts_at + timedelta(minutes=int(duration))
        starts_at, expires_at = starts_at.isoformat(), expires_at.isoformat()
    else:
        starts_at, expires_at = data.get('starts_at'), data.get('expires_at')
    success, message = grant_employee_page(
        data.get('employee_id'), data.get('page_key'), starts_at, expires_at, session.get('employee_id')
    )
    return jsonify({'status': 'success' if success else 'error', 'message': message}), 200 if success else 400

@admin_emp_bp.route('/api/employee/permission/revoke', methods=['POST'])
def api_revoke_employee_permission():
    data = request.get_json(silent=True) or {}
    success, message = revoke_employee_page(data.get('employee_id'), data.get('page_key'))
    return jsonify({'status': 'success' if success else 'error', 'message': message}), 200 if success else 400
