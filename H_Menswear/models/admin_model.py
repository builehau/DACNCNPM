import sqlite3
import os

def get_db_connection():
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    db_path = os.path.join(base_dir, 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_employee_by_email(email):
    """Lấy thông tin đăng nhập kèm theo Tên thật và Chức vụ thật"""
    conn = get_db_connection()
    try:
        query = """
            SELECT el.id, el.id_nv, el.email, el.password, 
                   e.ten_nv, p.chuc_vu 
            FROM employee_login el
            JOIN employees e ON el.id_nv = e.id
            JOIN permissions p ON e.ma_chuc_vu = p.id
            WHERE lower(el.email) = lower(?)
        """
        row = conn.execute(query, (email,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_employee_password_hash(login_id, password_hash):
    conn = get_db_connection()
    try:
        conn.execute('UPDATE employee_login SET password=? WHERE id=?', (password_hash, login_id))
        conn.commit()
    finally:
        conn.close()
