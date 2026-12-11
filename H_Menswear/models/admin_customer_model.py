import sqlite3
import os
import math
from datetime import datetime # Thêm thư viện tính ngày

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_customers(search='', loai_kh=None, page=1, limit=10):
    conn = get_db_connection()
    try:
        page = int(page)
        limit = int(limit)
        offset = (page - 1) * limit
        search_term = f'%{search}%'
        params = [search_term, search_term, search_term]
        
        count_query = "SELECT COUNT(*) FROM customers c WHERE (IFNULL(c.ten_kh, '') LIKE ? OR IFNULL(c.email, '') LIKE ? OR IFNULL(c.sdt, '') LIKE ?)"
        
        # Thêm Subquery lấy ngày mua hàng cuối cùng
        query = """
            SELECT c.id, c.ma_kh, c.ten_kh, c.email, c.sdt, c.loai_kh, c.diem_tich_luy, c.trang_thai,
                   COALESCE(SUM(i.tong_tien), 0) as tong_chi_tieu,
                   (SELECT MAX(ngay_lap) FROM invoices WHERE ma_kh = c.id) as last_order_date
            FROM customers c
            LEFT JOIN invoices i ON c.id = i.ma_kh AND i.payment_mode!='simulation'
                AND i.payment_status='Đã thanh toán' AND i.trang_thai IN ('Đã thanh toán', 'Đã giao')
            WHERE (IFNULL(c.ten_kh, '') LIKE ? OR IFNULL(c.email, '') LIKE ? OR IFNULL(c.sdt, '') LIKE ?)
        """

        if loai_kh:
            count_query += " AND c.loai_kh = ?"
            query += " AND c.loai_kh = ?"
            params.append(loai_kh)
            
        total_records = conn.execute(count_query, params).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        query += " GROUP BY c.id ORDER BY tong_chi_tieu DESC, c.id DESC LIMIT ? OFFSET ?"
        params_with_limit = params + [limit, offset]
        
        customers = [dict(row) for row in conn.execute(query, params_with_limit).fetchall()]
        
        # --- LOGIC CẢNH BÁO RỜI BỎ ---
        for c in customers:
            c['churn_warning'] = False
            if c['loai_kh'] == 'VIP' and c['last_order_date']:
                try:
                    last_date = datetime.strptime(c['last_order_date'][:10], '%Y-%m-%d')
                    days_inactive = (datetime.now() - last_date).days
                    if days_inactive > 90:
                        c['churn_warning'] = True
                        c['days_inactive'] = days_inactive
                except: pass
        # -------------------------------
        
        return customers, total_pages
    finally:
        conn.close()

# ... (Giữ nguyên các hàm bên dưới) ...

def toggle_customer_status(cust_id):
    """Chuyển đổi trạng thái Hoạt động / Bị khóa của tài khoản"""
    conn = get_db_connection()
    try:
        curr = conn.execute("SELECT trang_thai FROM customers WHERE id = ?", (cust_id,)).fetchone()
        new_status = 'Bị khóa' if curr['trang_thai'] == 'Hoạt động' else 'Hoạt động'
        conn.execute("UPDATE customers SET trang_thai = ? WHERE id = ?", (new_status, cust_id))
        conn.commit()
        return True, new_status
    finally:
        conn.close()

def update_customer_points(cust_id, points):
    """Cập nhật điểm tích lũy của khách hàng"""
    conn = get_db_connection()
    try:
        conn.execute("UPDATE customers SET diem_tich_luy = ? WHERE id = ?", (points, cust_id))
        conn.commit()
        return True
    finally:
        conn.close()

def get_customer_orders(cust_id):
    """Lấy danh sách các đơn hàng đã đặt của một khách hàng cụ thể"""
    conn = get_db_connection()
    try:
        orders = conn.execute("SELECT * FROM invoices WHERE ma_kh = ? ORDER BY ngay_lap DESC", (cust_id,)).fetchall()
        return [dict(row) for row in orders]
    finally:
        conn.close()
