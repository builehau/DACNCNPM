from flask import Blueprint, render_template, request
from models.admin_revenue_model import get_revenue_report

# Nếu bạn có dùng decorator phân quyền thì bỏ comment dòng dưới
# from utils.decorators import role_required 

admin_revenue_bp = Blueprint('admin_revenue', __name__, url_prefix='/admin')

@admin_revenue_bp.route('/revenue')
# @role_required('Quản lý')
def revenue():
    # Lấy các tham số lọc từ URL
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    year = request.args.get('year', '')

    total, shipped, pending, profit, profit_complete, daily_data, monthly_data, cat_data, years = get_revenue_report(start_date, end_date, year)

    # Truyền dữ liệu sang giao diện (Chỉ gõ profit=profit 1 lần duy nhất)
    return render_template('admin/revenue.html', 
                           total=total, 
                           shipped=shipped, 
                           pending=pending, 
                           profit=profit, 
                           profit_complete=profit_complete,
                           daily_chart=daily_data, 
                           monthly_chart=monthly_data, 
                           cat_chart=cat_data, 
                           years=years,
                           start_date=start_date, 
                           end_date=end_date, 
                           year=year)
