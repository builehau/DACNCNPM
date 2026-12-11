import re
import sqlite3
import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from models.customer_model import get_customer_by_id

contact_bp = Blueprint('contact', __name__)

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@contact_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        ten_kh = ' '.join(request.form.get('ten_kh','').split())[:100]
        email = request.form.get('email','').strip().lower()[:254]
        chu_de = ' '.join(request.form.get('chu_de','').split())[:150]
        noi_dung = request.form.get('noi_dung','').strip()[:4000]
        if len(ten_kh)<2 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or len(chu_de)<3 or len(noi_dung)<10:
            flash('Vui lòng kiểm tra họ tên, email, chủ đề và nội dung (tối thiểu 10 ký tự).','error')
            return redirect(url_for('contact.contact'))
        
        # Bắt ID của khách hàng đang đăng nhập
        customer_id = session.get('user_id') or session.get('customer_id')

        conn = get_db_connection()
        
        # Tạo bảng feedbacks (Thêm cột customer_id)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedbacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                ten_kh TEXT NOT NULL,
                email TEXT NOT NULL,
                chu_de TEXT NOT NULL,
                noi_dung TEXT NOT NULL,
                ngay_gui TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                trang_thai TEXT DEFAULT 'Chờ xử lý'
            )
        """)
        
        # Tự động cập nhật cột customer_id nếu bảng cũ chưa có
        cols={row['name'] for row in conn.execute('PRAGMA table_info(feedbacks)').fetchall()}
        if 'customer_id' not in cols: conn.execute("ALTER TABLE feedbacks ADD COLUMN customer_id INTEGER")
        if 'admin_reply' not in cols: conn.execute("ALTER TABLE feedbacks ADD COLUMN admin_reply TEXT")

        # Ghi dữ liệu
        conn.execute("INSERT INTO feedbacks (customer_id, ten_kh, email, chu_de, noi_dung) VALUES (?, ?, ?, ?, ?)",
                     (customer_id, ten_kh, email, chu_de, noi_dung))
        conn.commit()
        conn.close()

        flash("Cảm ơn bạn! Phản hồi của bạn đã được gửi đến ban quản trị.", "success")
        return redirect(url_for('contact.contact'))

    customer_id = session.get('user_id') or session.get('customer_id')
    customer = get_customer_by_id(customer_id) if customer_id else None
    return render_template('user/contact.html', contact_customer=customer)
