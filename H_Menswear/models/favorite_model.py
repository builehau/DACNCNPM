import sqlite3
import os

def get_db_connection():
    # Lấy đường dẫn tuyệt đối tới file database/store.db
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    db_path = os.path.join(base_dir, 'database', 'store.db')
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def add_favorite(ma_kh, ma_sp):
    """Thêm vào yêu thích (Bỏ qua nếu đã tồn tại)"""
    conn = get_db_connection()
    try:
        conn.execute("INSERT OR IGNORE INTO favorites (ma_kh, ma_sp) VALUES (?, ?)", (ma_kh, ma_sp))
        conn.commit()
        return True
    except Exception as e:
        print(f"Lỗi thêm yêu thích: {e}")
        return False
    finally:
        conn.close()

def remove_favorite(ma_kh, ma_sp):
    """Xóa khỏi yêu thích"""
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM favorites WHERE ma_kh = ? AND ma_sp = ?", (ma_kh, ma_sp))
        conn.commit()
        return True
    except Exception as e:
        print(f"Lỗi xóa yêu thích: {e}")
        return False
    finally:
        conn.close()

def get_user_favorites(ma_kh):
    """Lấy danh sách sản phẩm yêu thích của khách hàng"""
    conn = get_db_connection()
    try:
        query = """
            SELECT p.id, p.ten_sp, p.hinh_anh, p.gia_ban, f.ngay_them 
            FROM favorites f
            JOIN products p ON f.ma_sp = p.id
            WHERE f.ma_kh = ?
            ORDER BY f.ngay_them DESC
        """
        cursor = conn.execute(query, (ma_kh,))
        return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Lỗi lấy danh sách yêu thích: {e}")
        return []
    finally:
        conn.close()

def get_favorite_ids(ma_kh):
    if not ma_kh:
        return set()
    conn = get_db_connection()
    try:
        return {int(row['ma_sp']) for row in conn.execute('SELECT ma_sp FROM favorites WHERE ma_kh=?', (ma_kh,)).fetchall()}
    except Exception:
        return set()
    finally:
        conn.close()
