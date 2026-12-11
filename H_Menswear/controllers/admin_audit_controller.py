from flask import Blueprint, render_template
from models.admin_employee_model import get_audit_logs

admin_audit_bp = Blueprint('admin_audit', __name__, url_prefix='/admin')

@admin_audit_bp.route('/audit-logs')
def view_audit_logs():
    logs = get_audit_logs()
    return render_template('admin/audit_logs.html', logs=logs)