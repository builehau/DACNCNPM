import sqlite3
import os
import math
from datetime import datetime, timezone

from utils.admin_permissions import PAGE_PATHS

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_employees(search='', page=1, limit=10):
    conn = get_db_connection()
    try:
        count_query = "SELECT COUNT(*) FROM employees WHERE ten_nv LIKE ? OR ma_nv LIKE ?"
        total_records = conn.execute(count_query, (f'%{search}%', f'%{search}%')).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        offset = (page - 1) * limit
        query = """
            SELECT e.*, p.chuc_vu, el.email as login_email
            FROM employees e
            JOIN permissions p ON e.ma_chuc_vu = p.id
            LEFT JOIN employee_login el ON e.id = el.id_nv
            WHERE e.ten_nv LIKE ? OR e.ma_nv LIKE ?
            ORDER BY e.id DESC LIMIT ? OFFSET ?
        """
        employees = [dict(row) for row in conn.execute(query, (f'%{search}%', f'%{search}%', limit, offset)).fetchall()]
        return employees, total_pages
    finally:
        conn.close()

def get_roles():
    conn = get_db_connection()
    roles = conn.execute("SELECT id, chuc_vu FROM permissions").fetchall()
    conn.close()
    return [dict(r) for r in roles]

def save_employee(data, emp_id=None):
    """Lưu nhân viên CHUẨN - Có check trùng Mã NV, SĐT, Email"""
    conn = get_db_connection()
    try:
        if emp_id and str(emp_id).strip() != "":
            dup_check = conn.execute("SELECT id, ma_nv, email, sdt FROM employees WHERE (ma_nv = ? OR email = ? OR sdt = ?) AND id != ?", (data['ma_nv'], data['email'], data['sdt'], emp_id)).fetchone()
        else:
            dup_check = conn.execute("SELECT id, ma_nv, email, sdt FROM employees WHERE ma_nv = ? OR email = ? OR sdt = ?", (data['ma_nv'], data['email'], data['sdt'])).fetchone()
            
        if dup_check:
            dup_data = dict(dup_check)
            if dup_data['ma_nv'] == data['ma_nv']: return False, f"Mã nhân viên '{data['ma_nv']}' đã tồn tại!"
            elif dup_data['email'] == data['email']: return False, f"Email '{data['email']}' đã được sử dụng!"
            else: return False, f"Số điện thoại '{data['sdt']}' đã được sử dụng!"

        if emp_id and str(emp_id).strip() != "":
            conn.execute("UPDATE employees SET ma_nv=?, ten_nv=?, ma_chuc_vu=?, sdt=?, email=? WHERE id=?", (data['ma_nv'], data['ten_nv'], data['ma_chuc_vu'], data['sdt'], data['email'], emp_id))
            real_id = emp_id
        else:
            cur = conn.execute("INSERT INTO employees (ma_nv, ten_nv, ma_chuc_vu, sdt, email) VALUES (?, ?, ?, ?, ?)", (data['ma_nv'], data['ten_nv'], data['ma_chuc_vu'], data['sdt'], data['email']))
            real_id = cur.lastrowid
        
        if data.get('password'):
            conn.execute("DELETE FROM employee_login WHERE id_nv = ?", (real_id,))
            conn.execute("INSERT INTO employee_login (id_nv, email, password) VALUES (?, ?, ?)", (real_id, data['email'], data['password']))
            
        conn.commit()
        return True, "Lưu thông tin thành công!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def delete_employee(emp_id):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM employee_login WHERE id_nv = ?", (emp_id,))
        conn.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
        conn.commit()
        return True, "Đã xóa nhân viên"
    except Exception as e: return False, str(e)
    finally: conn.close()


ADMIN_PAGE_OPTIONS = [
    {'key': 'orders', 'label': 'Đơn hàng'},
    {'key': 'products', 'label': 'Sản phẩm & kho'},
    {'key': 'customers', 'label': 'Khách hàng'},
    {'key': 'manufacturers', 'label': 'Thương hiệu'},
    {'key': 'demand', 'label': 'Nhu cầu & chatbot'},
    {'key': 'reports', 'label': 'Báo cáo & phản hồi'},
    {'key': 'revenue', 'label': 'Doanh thu'},
    {'key': 'vouchers', 'label': 'Khuyến mãi'},
    {'key': 'audit', 'label': 'Nhật ký'},
]


def get_employee_page_permissions(employee_id):
    conn = get_db_connection()
    try:
        rows = conn.execute('''
            SELECT id,page_key,starts_at,expires_at FROM employee_page_permissions
            WHERE employee_id=? AND revoked_at IS NULL AND expires_at>CURRENT_TIMESTAMP
            ORDER BY starts_at,page_key
        ''', (employee_id,)).fetchall()
        labels = {item['key']: item['label'] for item in ADMIN_PAGE_OPTIONS}
        return [{**dict(row), 'label': labels.get(row['page_key'], row['page_key'])} for row in rows]
    finally:
        conn.close()


def grant_employee_page(employee_id, page_key, starts_at, expires_at, granted_by):
    if page_key not in PAGE_PATHS or page_key == 'dashboard':
        return False, 'Trang được chọn không thể cấp quyền tạm thời.'
    try:
        employee_id, granted_by = int(employee_id), int(granted_by)
        start = datetime.fromisoformat(str(starts_at).replace('Z', '+00:00'))
        end = datetime.fromisoformat(str(expires_at).replace('Z', '+00:00'))
        if start.tzinfo is None: start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None: end = end.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        if end <= now or end <= start or (end-start).total_seconds() > 7*24*3600:
            return False, 'Thời hạn phải kết thúc trong tương lai, sau thời điểm bắt đầu và không quá 7 ngày.'
        start_sql = start.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        end_sql = end.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    except (TypeError, ValueError):
        return False, 'Thời gian cấp quyền không hợp lệ.'

    conn = get_db_connection()
    try:
        target = conn.execute('''
            SELECT e.id,p.chuc_vu FROM employees e JOIN permissions p ON p.id=e.ma_chuc_vu WHERE e.id=?
        ''', (employee_id,)).fetchone()
        if not target:
            return False, 'Không tìm thấy nhân viên.'
        if target['chuc_vu'] == 'Quản lý':
            return False, 'Không thay đổi quyền của tài khoản quản lý bằng quyền tạm thời.'
        conn.execute('''
            UPDATE employee_page_permissions SET revoked_at=CURRENT_TIMESTAMP
            WHERE employee_id=? AND page_key=? AND revoked_at IS NULL
        ''', (employee_id, page_key))
        conn.execute('''
            INSERT INTO employee_page_permissions(employee_id,page_key,granted_by,starts_at,expires_at)
            VALUES(?,?,?,?,?)
        ''', (employee_id, page_key, granted_by, start_sql, end_sql))
        conn.commit()
        return True, 'Đã cấp quyền truy cập có thời hạn.'
    except Exception as exc:
        conn.rollback()
        return False, str(exc)
    finally:
        conn.close()


def revoke_employee_page(employee_id, page_key):
    if page_key not in PAGE_PATHS:
        return False, 'Trang được chọn không hợp lệ.'
    conn = get_db_connection()
    try:
        cur = conn.execute('''
            UPDATE employee_page_permissions SET revoked_at=CURRENT_TIMESTAMP
            WHERE employee_id=? AND page_key=? AND revoked_at IS NULL
        ''', (employee_id, page_key))
        conn.commit()
        return cur.rowcount > 0, 'Đã khóa quyền truy cập.' if cur.rowcount else 'Quyền này đã hết hạn hoặc bị khóa.'
    except Exception as exc:
        conn.rollback()
        return False, str(exc)
    finally:
        conn.close()

def get_audit_logs():
    """TÍNH NĂNG MỚI: Lấy 50 lịch sử hoạt động hệ thống gần nhất"""
    conn = get_db_connection()
    try:
        logs = conn.execute("""
            SELECT a.*, e.ten_nv, e.ma_nv as ma_nhan_vien
            FROM audit_logs a JOIN employees e ON a.ma_nv = e.id
            ORDER BY a.thoi_gian DESC LIMIT 50
        """).fetchall()
        return [dict(row) for row in logs]
    except: return []
    finally: conn.close()
