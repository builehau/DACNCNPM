import sqlite3
import os
from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.favorite_model import get_user_favorites, add_favorite, remove_favorite
from models.customer_model import get_customer_by_id, update_customer_info, update_customer_password
from models.order_model import get_user_orders, cancel_order

profile_bp = Blueprint('profile', __name__)

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@profile_bp.route('/profile')
def profile():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login', next=request.url))
    
    customer = get_customer_by_id(customer_id)
    favorites = get_user_favorites(customer_id)
    orders = get_user_orders(customer_id)
    
    conn = get_db_connection()
    try:
        # --- TỰ ĐỘNG SỬA LỖI: Tạo bảng Thông báo & Voucher nếu chưa có ---
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customer_vouchers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                voucher_id INTEGER NOT NULL,
                is_used INTEGER DEFAULT 0,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(customer_id, voucher_id)
            )
        """)
        conn.commit()
        # ---------------------------------------------------------------

        notifications = conn.execute("SELECT * FROM notifications WHERE customer_id = ? ORDER BY created_at DESC", (customer_id,)).fetchall()
        unread_count = sum(1 for n in notifications if n['is_read'] == 0)
        
        vouchers_query = """
            SELECT v.*, CASE WHEN cv.id IS NOT NULL THEN 1 ELSE 0 END as is_saved
            FROM vouchers v
            LEFT JOIN customer_vouchers cv ON v.id = cv.voucher_id AND cv.customer_id = ?
            WHERE v.so_luong > 0 AND (v.ngay_het_han IS NULL OR v.ngay_het_han >= date('now'))
            ORDER BY is_saved ASC, v.gia_tri DESC
        """
        vouchers = [dict(row) for row in conn.execute(vouchers_query, (customer_id,)).fetchall()]
    finally:
        conn.close()
    
    return render_template('user/profile.html', customer=customer, favorites=favorites, orders=orders, notifications=notifications, unread_count=unread_count, vouchers=vouchers)

# ================= CÁC API XỬ LÝ KHÁC =================
@profile_bp.route('/api/voucher/save', methods=['POST'])
def save_customer_voucher():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status': 'unauthorized'})
    data = request.get_json(silent=True) or {}
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO customer_vouchers (customer_id, voucher_id) VALUES (?, ?)", (customer_id, data.get('voucher_id')))
        conn.commit()
        return jsonify({'status': 'success', 'message': 'Đã lưu Voucher vào Ví!'})
    except sqlite3.IntegrityError:
        return jsonify({'status': 'error', 'message': 'Bạn đã lưu mã này rồi!'})
    finally:
        conn.close()

@profile_bp.route('/api/notification/read', methods=['POST'])
def read_notification():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status':'unauthorized'}),401
    data = request.get_json(silent=True) or {}
    conn = get_db_connection()
    try:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND customer_id = ?", (data.get('notif_id'), customer_id))
        conn.commit()
        return jsonify({'status': 'success'})
    finally:
        conn.close()

@profile_bp.route('/api/favorite/toggle', methods=['POST'])
def toggle_favorite():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status': 'unauthorized'}), 401
    data = request.get_json(silent=True) or {}
    try: product_id=int(data.get('product_id'))
    except (TypeError,ValueError): return jsonify({'status':'error','message':'Sản phẩm không hợp lệ'}),400
    if data.get('action') == 'add': ok=add_favorite(customer_id, product_id)
    elif data.get('action') == 'remove': ok=remove_favorite(customer_id, product_id)
    else: return jsonify({'status':'error','message':'Thao tác không hợp lệ'}),400
    return jsonify({'status': 'success' if ok else 'error', 'message':'Đã cập nhật yêu thích' if ok else 'Không thể cập nhật yêu thích'}), (200 if ok else 500)

@profile_bp.route('/api/profile/update', methods=['POST'])
def update_profile():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status':'unauthorized'}),401
    data = request.get_json(silent=True) or {}
    name=str(data.get('ten_kh') or '').strip()
    email=str(data.get('email') or '').strip().lower()
    phone=str(data.get('sdt') or '').strip()
    address=str(data.get('dia_chi') or '').strip()
    if len(name)<2 or len(name)>100 or len(email)>254 or '@' not in email or len(phone)>30 or len(address)>500:
        return jsonify({'status':'error','message':'Thông tin cá nhân chưa hợp lệ.'}),400
    if update_customer_info(customer_id, name, phone, email, address):
        session['customer_name'] = name
        return jsonify({'status': 'success', 'message': 'Cập nhật thông tin thành công!'})
    return jsonify({'status': 'error'})

@profile_bp.route('/api/profile/change-password', methods=['POST'])
def change_password():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status':'unauthorized'}),401
    data = request.get_json(silent=True) or {}
    new_password=str(data.get('new_password') or '')
    if len(new_password)<8 or len(new_password)>256:
        return jsonify({'status':'error','message':'Mật khẩu mới cần có ít nhất 8 ký tự.'}),400
    success, msg = update_customer_password(customer_id, data.get('old_password'), new_password)
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@profile_bp.route('/api/order/cancel', methods=['POST'])
def api_cancel_order():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status':'unauthorized'}),401
    data=request.get_json(silent=True) or {}
    success, message = cancel_order(data.get('order_id'), customer_id)
    return jsonify({'status': 'success' if success else 'error', 'message': message})
