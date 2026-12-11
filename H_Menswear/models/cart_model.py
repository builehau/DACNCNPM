import os
import sqlite3


def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def get_or_create_cart(customer_id):
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        cart = conn.execute(
            "SELECT id FROM carts WHERE ma_kh=? AND trang_thai='Đang xử lý' ORDER BY id DESC LIMIT 1",
            (customer_id,),
        ).fetchone()
        if cart:
            conn.commit()
            return cart['id']
        cursor = conn.execute(
            "INSERT INTO carts(ma_kh,tong_tien,trang_thai) VALUES(?,0,'Đang xử lý')", (customer_id,)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_cart_items(customer_id):
    cart_id = get_or_create_cart(customer_id)
    conn = get_db_connection()
    try:
        items = [dict(row) for row in conn.execute('''
            SELECT cd.id AS detail_id, cd.so_luong, p.gia_ban, cd.size,
                   p.id AS product_id, p.ten_sp, p.hinh_anh, p.mau_sac,
                   p.trang_thai, COALESCE(ps.so_luong,0) AS ton_kho
            FROM cart_details cd
            JOIN products p ON p.id=cd.ma_sp
            LEFT JOIN product_stock ps ON ps.product_id=p.id AND ps.size=cd.size
            WHERE cd.ma_gh=? ORDER BY cd.id
        ''', (cart_id,)).fetchall()]
        total = sum(int(item['gia_ban']) * int(item['so_luong']) for item in items)
        conn.execute('UPDATE carts SET tong_tien=? WHERE id=?', (total, cart_id))
        conn.commit()
        return items, total
    finally:
        conn.close()


def add_to_cart(customer_id, product_id, quantity, size):
    conn = get_db_connection()
    try:
        product_id = int(product_id)
        quantity = int(quantity)
        size = str(size or '').strip()
        if quantity < 1 or quantity > 99 or not size:
            return False, 'Vui lòng chọn size và số lượng từ 1 đến 99.'
        conn.execute('BEGIN IMMEDIATE')
        product = conn.execute(
            "SELECT id,gia_ban,so_luong,ten_sp FROM products WHERE id=? AND trang_thai='Đang bán'",
            (product_id,),
        ).fetchone()
        if not product:
            raise ValueError('Sản phẩm không tồn tại hoặc đã ngừng bán.')
        cart = conn.execute(
            "SELECT id FROM carts WHERE ma_kh=? AND trang_thai='Đang xử lý' ORDER BY id DESC LIMIT 1",
            (customer_id,),
        ).fetchone()
        if not cart:
            cart_id = conn.execute(
                "INSERT INTO carts(ma_kh,tong_tien,trang_thai) VALUES(?,0,'Đang xử lý')", (customer_id,)
            ).lastrowid
        else:
            cart_id = cart['id']
        item = conn.execute(
            'SELECT id,so_luong FROM cart_details WHERE ma_gh=? AND ma_sp=? AND size=?',
            (cart_id, product_id, size),
        ).fetchone()
        existing_qty = int(item['so_luong']) if item else 0
        size_row = conn.execute(
            'SELECT so_luong FROM product_stock WHERE product_id=? AND size=?', (product_id, size)
        ).fetchone()
        has_size_stock = conn.execute(
            'SELECT 1 FROM product_stock WHERE product_id=? LIMIT 1', (product_id,)
        ).fetchone()
        available = int(size_row['so_luong']) if size_row else (0 if has_size_stock else int(product['so_luong']))
        if not size_row and has_size_stock:
            raise ValueError(f"'{product['ten_sp']}' không có size {size}.")
        if existing_qty + quantity > available:
            raise ValueError(f"'{product['ten_sp']}' size {size} hiện chỉ còn {available} sản phẩm.")
        if item:
            conn.execute('UPDATE cart_details SET so_luong=?,gia_ban=? WHERE id=?',
                         (existing_qty + quantity, product['gia_ban'], item['id']))
        else:
            conn.execute(
                'INSERT INTO cart_details(ma_gh,ma_sp,so_luong,gia_ban,size) VALUES(?,?,?,?,?)',
                (cart_id, product_id, quantity, product['gia_ban'], size),
            )
        conn.execute('''
            UPDATE carts SET tong_tien=(
                SELECT COALESCE(SUM(cd.so_luong*p.gia_ban),0)
                FROM cart_details cd JOIN products p ON p.id=cd.ma_sp WHERE cd.ma_gh=?
            ) WHERE id=?
        ''', (cart_id, cart_id))
        conn.commit()
        return True, 'Đã thêm vào giỏ hàng.'
    except (TypeError, ValueError) as exc:
        conn.rollback()
        return False, str(exc)
    except Exception as exc:
        conn.rollback()
        print('Lỗi thêm giỏ hàng:', exc)
        return False, 'Không thể thêm sản phẩm vào giỏ lúc này.'
    finally:
        conn.close()


def update_item_qty(customer_id, detail_id, new_qty):
    conn = get_db_connection()
    try:
        detail_id, new_qty = int(detail_id), int(new_qty)
        if new_qty < 1 or new_qty > 99:
            return False, 'Số lượng phải từ 1 đến 99.'
        conn.execute('BEGIN IMMEDIATE')
        item = conn.execute('''
            SELECT cd.id,cd.ma_gh,cd.ma_sp,cd.size,p.gia_ban,p.ten_sp,p.so_luong,
                   COALESCE(ps.so_luong,0) AS size_stock
            FROM cart_details cd
            JOIN carts c ON c.id=cd.ma_gh AND c.ma_kh=? AND c.trang_thai='Đang xử lý'
            JOIN products p ON p.id=cd.ma_sp AND p.trang_thai='Đang bán'
            LEFT JOIN product_stock ps ON ps.product_id=cd.ma_sp AND ps.size=cd.size
            WHERE cd.id=?
        ''', (customer_id, detail_id)).fetchone()
        if not item:
            raise ValueError('Không tìm thấy sản phẩm trong giỏ hàng.')
        has_size_stock = conn.execute(
            'SELECT 1 FROM product_stock WHERE product_id=? LIMIT 1', (item['ma_sp'],)
        ).fetchone()
        available = int(item['size_stock']) if has_size_stock else int(item['so_luong'])
        if new_qty > available:
            raise ValueError(f"'{item['ten_sp']}' size {item['size']} hiện chỉ còn {available} sản phẩm.")
        conn.execute('UPDATE cart_details SET so_luong=?,gia_ban=? WHERE id=?',
                     (new_qty, item['gia_ban'], detail_id))
        conn.execute('''
            UPDATE carts SET tong_tien=(
                SELECT COALESCE(SUM(cd.so_luong*p.gia_ban),0)
                FROM cart_details cd JOIN products p ON p.id=cd.ma_sp WHERE cd.ma_gh=?
            ) WHERE id=?
        ''', (item['ma_gh'], item['ma_gh']))
        conn.commit()
        return True, 'Đã cập nhật giỏ hàng.'
    except (TypeError, ValueError) as exc:
        conn.rollback()
        return False, str(exc)
    except Exception as exc:
        conn.rollback()
        print('Lỗi cập nhật giỏ hàng:', exc)
        return False, 'Không thể cập nhật giỏ hàng lúc này.'
    finally:
        conn.close()


def remove_item(customer_id, detail_id):
    conn = get_db_connection()
    try:
        detail_id = int(detail_id)
        conn.execute('BEGIN IMMEDIATE')
        item = conn.execute('''
            SELECT cd.ma_gh FROM cart_details cd
            JOIN carts c ON c.id=cd.ma_gh AND c.ma_kh=? AND c.trang_thai='Đang xử lý'
            WHERE cd.id=?
        ''', (customer_id, detail_id)).fetchone()
        if not item:
            raise ValueError('Không tìm thấy sản phẩm trong giỏ hàng.')
        conn.execute('DELETE FROM cart_details WHERE id=?', (detail_id,))
        conn.execute('''
            UPDATE carts SET tong_tien=(
                SELECT COALESCE(SUM(cd.so_luong*p.gia_ban),0)
                FROM cart_details cd JOIN products p ON p.id=cd.ma_sp WHERE cd.ma_gh=?
            ) WHERE id=?
        ''', (item['ma_gh'], item['ma_gh']))
        conn.commit()
        return True, 'Đã xóa sản phẩm khỏi giỏ.'
    except (TypeError, ValueError) as exc:
        conn.rollback()
        return False, str(exc)
    except Exception as exc:
        conn.rollback()
        print('Lỗi xóa giỏ hàng:', exc)
        return False, 'Không thể xóa sản phẩm lúc này.'
    finally:
        conn.close()
