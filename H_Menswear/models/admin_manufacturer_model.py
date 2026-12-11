import sqlite3
import os
import math

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_manufacturers(search='', page=1, limit=10):
    """Lấy danh sách NSX có phân trang và tìm kiếm"""
    conn = get_db_connection()
    try:
        # 1. Đếm tổng số bản ghi để tính số trang
        count_query = "SELECT COUNT(*) FROM manufacturers WHERE ten_nsx LIKE ? OR ma_nsx LIKE ?"
        total_records = conn.execute(count_query, (f'%{search}%', f'%{search}%')).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        # 2. Truy vấn dữ liệu có phân trang
        offset = (page - 1) * limit
        query = """
            SELECT m.*, COUNT(p.id) as so_luong_sp 
            FROM manufacturers m
            LEFT JOIN products p ON m.id = p.ma_nsx
            WHERE m.ten_nsx LIKE ? OR m.ma_nsx LIKE ?
            GROUP BY m.id
            ORDER BY m.id DESC
            LIMIT ? OFFSET ?
        """
        nsx_list = [dict(row) for row in conn.execute(query, (f'%{search}%', f'%{search}%', limit, offset)).fetchall()]
        
        return nsx_list, total_pages
    finally:
        conn.close()

def save_manufacturer(data, nsx_id=None):
    conn = get_db_connection()
    try:
        # KIỂM TRA TRÙNG LẶP (Mã NSX hoặc Email/Liên hệ)
        if nsx_id and str(nsx_id).strip() != "":
            dup_check = conn.execute("""
                SELECT id FROM manufacturers 
                WHERE (ma_nsx = ? OR lien_he = ?) AND id != ?
            """, (data['ma_nsx'], data['lien_he'], nsx_id)).fetchone()
        else:
            dup_check = conn.execute("""
                SELECT id FROM manufacturers 
                WHERE ma_nsx = ? OR lien_he = ?
            """, (data['ma_nsx'], data['lien_he'])).fetchone()
            
        if dup_check:
            return False, "Thất bại: Mã NSX hoặc Email liên hệ này đã tồn tại trong hệ thống!"

        # NẾU KHÔNG TRÙNG THÌ TIẾN HÀNH LƯU
        if nsx_id and str(nsx_id).strip() != "":
            conn.execute("""
                UPDATE manufacturers SET ma_nsx=?, ten_nsx=?, quoc_gia=?, lien_he=? WHERE id=?
            """, (data['ma_nsx'], data['ten_nsx'], data['quoc_gia'], data['lien_he'], nsx_id))
        else:
            conn.execute("""
                INSERT INTO manufacturers (ma_nsx, ten_nsx, quoc_gia, lien_he) VALUES (?, ?, ?, ?)
            """, (data['ma_nsx'], data['ten_nsx'], data['quoc_gia'], data['lien_he']))
            
        conn.commit()
        return True, "Lưu Nhà sản xuất thành công!"
    except Exception as e:
        return False, f"Lỗi hệ thống: {str(e)}"
    finally:
        conn.close()
    conn = get_db_connection()
    try:
        if nsx_id and str(nsx_id).strip() != "":
            conn.execute("""
                UPDATE manufacturers 
                SET ma_nsx=?, ten_nsx=?, quoc_gia=?, lien_he=? 
                WHERE id=?
            """, (data['ma_nsx'], data['ten_nsx'], data['quoc_gia'], data['lien_he'], nsx_id))
        else:
            conn.execute("""
                INSERT INTO manufacturers (ma_nsx, ten_nsx, quoc_gia, lien_he) 
                VALUES (?, ?, ?, ?)
            """, (data['ma_nsx'], data['ten_nsx'], data['quoc_gia'], data['lien_he']))
        conn.commit()
        return True, "Lưu thông tin nhà sản xuất thành công!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def delete_manufacturer(nsx_id):
    conn = get_db_connection()
    try:
        sp_count = conn.execute("SELECT COUNT(id) FROM products WHERE ma_nsx=?", (nsx_id,)).fetchone()[0]
        if sp_count > 0:
            return False, f"Không thể xóa! Nhà sản xuất này đang cung cấp {sp_count} sản phẩm."
        
        conn.execute("DELETE FROM manufacturers WHERE id=?", (nsx_id,))
        conn.commit()
        return True, "Xóa nhà sản xuất thành công!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def get_products_by_nsx(nsx_id):
    conn = get_db_connection()
    try:
        query = """
            SELECT p.ma_sp, p.ten_sp, p.hinh_anh, p.gia_ban, p.so_luong, p.trang_thai 
            FROM products p 
            WHERE p.ma_nsx = ?
        """
        return [dict(row) for row in conn.execute(query, (nsx_id,)).fetchall()]
    finally:
        conn.close()