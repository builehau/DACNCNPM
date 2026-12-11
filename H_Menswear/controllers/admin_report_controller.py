import sqlite3
import os
from flask import Blueprint, render_template, request, jsonify, session
from models.admin_report_model import get_detailed_report_data
from models.admin_demand_model import get_demand_insights, get_brand_demand_insights, get_stylist_demand_signals
from utils.smart_helpers import log_action
from utils.decorators import role_required

admin_report_bp = Blueprint('admin_report', __name__, url_prefix='/admin')

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@admin_report_bp.route('/reports')
def view_reports():
    order_status, emp_progress, feedbacks, revenue, customers, pending_cancel, needs_processing, completion_rate, pending_feedback_count = get_detailed_report_data()
    
    return render_template('admin/reports.html',
                           order_status=order_status,
                           emp_progress=emp_progress,
                           feedbacks=feedbacks,
                           revenue=revenue,
                           customers=customers,
                           pending_cancel=pending_cancel,
                           needs_processing=needs_processing,
                           completion_rate=completion_rate,
                           pending_feedback_count=pending_feedback_count)

@admin_report_bp.route('/demand')
@role_required('Quản lý')
def view_demand():
    insights, top_searches = get_demand_insights()
    brand_insights = get_brand_demand_insights()
    stylist_signals = get_stylist_demand_signals()
    restock = sum(1 for row in insights if row['recommendation'] == 'Cân nhắc nhập thêm')
    reduce = sum(1 for row in insights if row['recommendation'] == 'Giảm nhập, ưu tiên đẩy tồn')
    max_score = max((int(row['demand_score']) for row in insights), default=0)
    for row in insights:
        row['demand_percent'] = round(int(row['demand_score']) * 100 / max_score) if max_score else 0
    signals = {
        'views': sum(int(row['views']) for row in insights),
        'searches': sum(int(row['searches']) for row in insights),
        'favorites': sum(int(row['favorites']) for row in insights),
        'sold': sum(int(row['sold']) for row in insights),
    }
    signals['total'] = sum(signals.values())
    return render_template('admin/demand.html', insights=insights, top_searches=top_searches,
                           brand_insights=brand_insights, stylist_signals=stylist_signals,
                           restock=restock, reduce=reduce, signals=signals,
                           max_score=max_score)

@admin_report_bp.route('/api/feedback/reply', methods=['POST'])
def api_reply_feedback():
    data = request.get_json(silent=True) or {}
    fb_id = data.get('id')
    reply_content = ' '.join(str(data.get('reply_content') or data.get('message') or '').split())[:4000]
    if not reply_content:
        return jsonify({'status': 'error', 'message': 'Vui lòng nhập nội dung phản hồi.'}), 400
    conn = get_db_connection()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS notifications (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL, is_read INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        fb = conn.execute("SELECT customer_id,email,chu_de FROM feedbacks WHERE id=?", (fb_id,)).fetchone()
        if not fb:
            return jsonify({'status': 'error', 'message': 'Không tìm thấy yêu cầu liên hệ.'}), 404
        customer_id = fb['customer_id']
        conn.execute("UPDATE feedbacks SET trang_thai='Đã phản hồi',admin_reply=? WHERE id=?", (reply_content, fb_id))
        if customer_id:
            conn.execute("INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)",
                         (customer_id, f"Cửa hàng đã phản hồi: {fb['chu_de']}", reply_content))
        log_action(conn, None, "Phản hồi khách hàng", f"Đã lưu phản hồi cho yêu cầu #{fb_id}")
        conn.commit()
        return jsonify({'status': 'success', 'message': 'Đã lưu phản hồi và gửi thông báo trong tài khoản khách hàng.' if customer_id else 'Đã lưu phản hồi. Email này chưa liên kết tài khoản để nhận thông báo trong website.'})
    except Exception as exc:
        conn.rollback()
        print('Lỗi khi lưu phản hồi khách hàng:', exc)
        return jsonify({'status': 'error', 'message': 'Chưa thể lưu phản hồi. Vui lòng thử lại.'}), 500
    finally:
        conn.close()
