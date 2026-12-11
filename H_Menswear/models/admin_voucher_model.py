import sqlite3
import os
from datetime import datetime

from utils.smart_helpers import log_action

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_vouchers():
    """Lấy danh sách toàn bộ voucher và tính toán trạng thái (Còn hạn/Hết hạn)"""
    conn = get_db_connection()
    try:
        # --- TỰ ĐỘNG SỬA LỖI: Tạo bảng vouchers nếu CSDL chưa có ---
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vouchers (
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                ma_voucher TEXT NOT NULL UNIQUE,
                loai_giam TEXT CHECK(loai_giam IN ('Phần trăm', 'Tiền mặt')),
                gia_tri INTEGER NOT NULL, 
                don_toi_thieu INTEGER DEFAULT 0,
                so_luong INTEGER DEFAULT 100, 
                ngay_het_han DATETIME
            )
        """)
        conn.commit()
        # -----------------------------------------------------------

        query = "SELECT * FROM vouchers ORDER BY id DESC"
        vouchers = [dict(row) for row in conn.execute(query).fetchall()]
        
        # Tự động gán trạng thái cho giao diện dễ hiển thị
        now = datetime.now()
        for v in vouchers:
            if v['so_luong'] <= 0:
                v['trang_thai'] = 'Hết lượt'
            elif v['ngay_het_han']:
                try:
                    exp_date = datetime.strptime(v['ngay_het_han'][:10], '%Y-%m-%d')
                    if now > exp_date:
                        v['trang_thai'] = 'Hết hạn'
                    else:
                        v['trang_thai'] = 'Đang chạy'
                except:
                    v['trang_thai'] = 'Đang chạy'
            else:
                v['trang_thai'] = 'Đang chạy'
                
        return vouchers
    finally:
        conn.close()

def save_voucher(data, voucher_id=None):
    """Thêm mới hoặc cập nhật Voucher"""
    conn = get_db_connection()
    try:
        # Check trùng mã
        if voucher_id:
            dup = conn.execute("SELECT id FROM vouchers WHERE ma_voucher = ? AND id != ?", (data['ma_voucher'], voucher_id)).fetchone()
        else:
            dup = conn.execute("SELECT id FROM vouchers WHERE ma_voucher = ?", (data['ma_voucher'],)).fetchone()
            
        if dup:
            return False, "Mã giảm giá này đã tồn tại!"

        if voucher_id:
            conn.execute("""
                UPDATE vouchers SET ma_voucher=?, loai_giam=?, gia_tri=?, don_toi_thieu=?, so_luong=?, ngay_het_han=?
                WHERE id=?
            """, (data['ma_voucher'], data['loai_giam'], data['gia_tri'], data['don_toi_thieu'], data['so_luong'], data['ngay_het_han'], voucher_id))
        else:
            conn.execute("""
                INSERT INTO vouchers (ma_voucher, loai_giam, gia_tri, don_toi_thieu, so_luong, ngay_het_han)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (data['ma_voucher'], data['loai_giam'], data['gia_tri'], data['don_toi_thieu'], data['so_luong'], data['ngay_het_han']))
            hd = "Sửa Voucher" if voucher_id else "Tạo Voucher Mới"
        log_action(conn, None, hd, f"Mã: {data['ma_voucher']} | Giảm: {data['gia_tri']}")
        conn.commit()
        return True, "Lưu Voucher thành công!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def delete_voucher(voucher_id):
    """Xóa voucher"""
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM vouchers WHERE id = ?", (voucher_id,))
        log_action(conn, None, "Xóa Voucher", f"Đã xóa ID Voucher: {voucher_id}")
        conn.commit()
        return True, "Xóa thành công"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()