from flask import Blueprint, render_template, session, redirect, url_for
from models.admin_dashboard_model import get_dashboard_data

admin_dashboard_bp = Blueprint('admin_dashboard', __name__, url_prefix='/admin')

@admin_dashboard_bp.route('/')
@admin_dashboard_bp.route('/dashboard')
def dashboard():
    # Kiểm tra quyền Admin (Nếu bạn đã làm phần session)
    if not session.get('admin_id'):
        return redirect(url_for('auth.login'))
        
    revenue, orders, customers, low_stock, recent_orders, chart_data = get_dashboard_data()
    
    return render_template('admin/dashboard.html',
                           revenue=revenue,
                           orders=orders,
                           customers=customers,
                           low_stock=low_stock,
                           recent_orders=recent_orders,
                           chart_data=chart_data)