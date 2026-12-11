import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo


def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def calculate_voucher_discount(cursor, code, subtotal):
    """Validate a voucher against a server-calculated subtotal.

    Returns (voucher_id, discount, error). This function never trusts a discount
    sent by the browser and does not consume the voucher; checkout consumes it
    inside the order transaction.
    """
    code = (code or '').strip().upper()
    subtotal = max(0, int(subtotal or 0))
    if not code:
        return None, 0, None

    voucher = cursor.execute(
        'SELECT * FROM vouchers WHERE UPPER(ma_voucher)=?', (code,)
    ).fetchone()
    if not voucher:
        return None, 0, 'Mã giảm giá không tồn tại.'
    if int(voucher['so_luong'] or 0) <= 0:
        return None, 0, 'Mã giảm giá đã hết lượt sử dụng.'
    today_vn = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date().isoformat()
    if voucher['ngay_het_han'] and str(voucher['ngay_het_han'])[:10] < today_vn:
        return None, 0, 'Mã giảm giá đã hết hạn.'
    if subtotal < int(voucher['don_toi_thieu'] or 0):
        return None, 0, f"Đơn hàng cần đạt tối thiểu {int(voucher['don_toi_thieu']):,}đ để dùng mã này."

    value = int(voucher['gia_tri'] or 0)
    if value <= 0:
        return None, 0, 'Mã giảm giá chưa được cấu hình đúng.'
    if voucher['loai_giam'] == 'Phần trăm':
        discount = subtotal * min(value, 100) // 100
    else:
        discount = value
    discount = min(subtotal, max(0, discount))
    return int(voucher['id']), discount, None


def apply_smart_voucher(ma_voucher, tong_tien_don_hang):
    """Check a voucher for preview; final checkout validates again atomically."""
    try:
        subtotal = int(tong_tien_don_hang)
        if subtotal < 0:
            raise ValueError
    except (TypeError, ValueError):
        return False, 0, 'Tổng tiền đơn hàng không hợp lệ.'

    conn = get_db_connection()
    try:
        voucher_id, discount, error = calculate_voucher_discount(conn.cursor(), ma_voucher, subtotal)
        if error:
            return False, 0, error
        return True, discount, f'Áp dụng thành công! Bạn được giảm {discount:,}đ.'
    finally:
        conn.close()
