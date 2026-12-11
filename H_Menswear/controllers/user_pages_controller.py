import sqlite3
import os
from flask import Blueprint, render_template, session, redirect, url_for
from models.favorite_model import get_user_favorites

user_pages_bp = Blueprint('user_pages', __name__)

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# 1. TRANG SĂN MÃ GIẢM GIÁ
@user_pages_bp.route('/vouchers')
def user_vouchers():
    customer_id = session.get('user_id') or session.get('customer_id')
    conn = get_db_connection()
    try:
        # --- TỰ ĐỘNG SỬA LỖI: Tạo bảng Kho Voucher nếu chưa có ---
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
        # --------------------------------------------------------

        if customer_id:
            query = """
                SELECT v.*, CASE WHEN cv.id IS NOT NULL THEN 1 ELSE 0 END as is_saved
                FROM vouchers v
                LEFT JOIN customer_vouchers cv ON v.id = cv.voucher_id AND cv.customer_id = ?
                WHERE v.so_luong > 0 AND (v.ngay_het_han IS NULL OR v.ngay_het_han >= date('now'))
                ORDER BY is_saved ASC, v.gia_tri DESC
            """
            vouchers = [dict(row) for row in conn.execute(query, (customer_id,)).fetchall()]
        else:
            query = "SELECT *, 0 as is_saved FROM vouchers WHERE so_luong > 0 AND (ngay_het_han IS NULL OR ngay_het_han >= date('now')) ORDER BY gia_tri DESC"
            vouchers = [dict(row) for row in conn.execute(query).fetchall()]
    finally:
        conn.close()
        
    return render_template('user/vouchers.html', vouchers=vouchers, logged_in=bool(customer_id))

# 2. TRANG SẢN PHẨM YÊU THÍCH
@user_pages_bp.route('/favorites')
def user_favorites():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login')) 
    
    favorites = get_user_favorites(customer_id)
    return render_template('user/favorites.html', favorites=favorites)


@user_pages_bp.route('/policies')
def user_policies():
    return render_template('user/policies.html')
