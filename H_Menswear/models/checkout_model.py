import os
import re
import sqlite3
import time

from models.voucher_model import calculate_voucher_discount


COD_DEPOSIT_AMOUNT = 35_000
DELIVERY_WINDOWS = {
    'Hà Nội': (1, 2),
    'Miền Bắc': (2, 3),
    'Miền Trung': (3, 5),
    'Miền Nam': (4, 6),
}


def estimate_delivery_days(region):
    return DELIVERY_WINDOWS.get(str(region or '').strip())


def _validate_shipping_info(shipping_info, fallback_address=''):
    shipping_info = shipping_info if isinstance(shipping_info, dict) else {}
    name = str(shipping_info.get('name') or '').strip()
    phone = re.sub(r'[\s().-]', '', str(shipping_info.get('phone') or ''))
    if phone.startswith('+84'):
        phone = '0' + phone[3:]
    address = str(shipping_info.get('address') or fallback_address or '').strip()
    region = str(shipping_info.get('region') or '').strip()
    if not name or len(name) > 120:
        raise ValueError('Vui lòng nhập họ tên người nhận (tối đa 120 ký tự).')
    if not re.fullmatch(r'0\d{9}', phone):
        raise ValueError('Vui lòng nhập số điện thoại Việt Nam gồm 10 chữ số hợp lệ.')
    if not address or len(address) > 500:
        raise ValueError('Vui lòng nhập địa chỉ giao hàng chi tiết (tối đa 500 ký tự).')
    if region not in DELIVERY_WINDOWS:
        raise ValueError('Vui lòng chọn khu vực giao hàng để tính thời gian dự kiến.')
    eta_min, eta_max = DELIVERY_WINDOWS[region]
    return {
        'name': name, 'phone': phone, 'address': address, 'region': region,
        'eta_min': eta_min, 'eta_max': eta_max,
    }


def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def get_checkout_info(customer_id):
    conn = get_db_connection()
    try:
        customer = conn.execute('SELECT * FROM customers WHERE id=?', (customer_id,)).fetchone()
        cart = conn.execute(
            "SELECT * FROM carts WHERE ma_kh=? AND trang_thai='Đang xử lý' ORDER BY id DESC LIMIT 1",
            (customer_id,),
        ).fetchone()
        if not cart:
            return dict(customer) if customer else None, None, []
        items = conn.execute('''
            SELECT cd.id AS detail_id, cd.ma_sp, cd.so_luong, p.gia_ban, p.ten_sp, p.hinh_anh,
                   p.mau_sac, cd.size, COALESCE(ps.so_luong,0) AS size_stock
            FROM cart_details cd
            JOIN products p ON p.id=cd.ma_sp
            LEFT JOIN product_stock ps ON ps.product_id=p.id AND ps.size=cd.size
            WHERE cd.ma_gh=? AND p.trang_thai='Đang bán'
            ORDER BY cd.id
        ''', (cart['id'],)).fetchall()
        item_list = [dict(row) for row in items]
        subtotal = sum(int(row['gia_ban']) * int(row['so_luong']) for row in item_list)
        return dict(customer) if customer else None, {**dict(cart), 'tong_tien': subtotal}, item_list
    finally:
        conn.close()


def get_buy_now_info(customer_id, product_id, quantity, size):
    conn = get_db_connection()
    try:
        customer = conn.execute('SELECT * FROM customers WHERE id=?', (customer_id,)).fetchone()
        try:
            product_id = int(product_id)
            quantity = int(quantity or 1)
        except (TypeError, ValueError):
            return dict(customer) if customer else None, None, []
        size = str(size or '').strip()
        if quantity < 1 or quantity > 99 or not size:
            return dict(customer) if customer else None, None, []
        product = conn.execute('''
            SELECT p.*, COALESCE(ps.so_luong,0) AS size_stock
            FROM products p LEFT JOIN product_stock ps ON ps.product_id=p.id AND ps.size=?
            WHERE p.id=? AND p.trang_thai='Đang bán'
        ''', (size, product_id)).fetchone()
        if not product or int(product['size_stock']) < quantity:
            return dict(customer) if customer else None, None, []
        item = {
            'ma_sp': product['id'], 'ten_sp': product['ten_sp'], 'hinh_anh': product['hinh_anh'],
            'mau_sac': product['mau_sac'], 'gia_ban': product['gia_ban'], 'so_luong': quantity,
            'size': size, 'size_stock': product['size_stock'],
        }
        cart = {'tong_tien': int(product['gia_ban']) * quantity}
        return dict(customer) if customer else None, cart, [item]
    finally:
        conn.close()


def _reserve_stock(cursor, product_id, size, qty):
    product = cursor.execute(
        "SELECT id, so_luong, ten_sp FROM products WHERE id=? AND trang_thai='Đang bán'",
        (product_id,),
    ).fetchone()
    if not product:
        raise ValueError('Sản phẩm không tồn tại hoặc đã ngừng bán.')
    if qty < 1 or qty > 99:
        raise ValueError('Số lượng mua không hợp lệ.')

    has_size_stock = cursor.execute(
        'SELECT 1 FROM product_stock WHERE product_id=? LIMIT 1', (product_id,)
    ).fetchone()
    size_row = cursor.execute(
        'SELECT id, so_luong FROM product_stock WHERE product_id=? AND size=?', (product_id, size)
    ).fetchone()
    if size_row:
        if int(size_row['so_luong']) < qty:
            raise ValueError(f"'{product['ten_sp']}' size {size} chỉ còn {size_row['so_luong']} sản phẩm.")
        updated = cursor.execute(
            'UPDATE product_stock SET so_luong=so_luong-? WHERE id=? AND so_luong>=?',
            (qty, size_row['id'], qty),
        )
        if updated.rowcount != 1:
            raise ValueError('Tồn kho vừa thay đổi. Vui lòng thử lại.')
        cursor.execute(
            'UPDATE products SET so_luong=(SELECT COALESCE(SUM(so_luong),0) FROM product_stock WHERE product_id=?) WHERE id=?',
            (product_id, product_id),
        )
    elif has_size_stock:
        raise ValueError(f"'{product['ten_sp']}' không có size {size}.")
    else:
        updated = cursor.execute(
            'UPDATE products SET so_luong=so_luong-? WHERE id=? AND so_luong>=?',
            (qty, product_id, qty),
        )
        if updated.rowcount != 1:
            raise ValueError(f"'{product['ten_sp']}' không đủ tồn kho.")


def _restore_inventory(conn, order_id):
    items = conn.execute(
        'SELECT ma_sp,size,so_luong FROM invoice_details WHERE ma_hd=?', (order_id,)
    ).fetchall()
    for item in items:
        conn.execute('''
            INSERT INTO product_stock(product_id,size,so_luong) VALUES(?,?,?)
            ON CONFLICT(product_id,size) DO UPDATE SET so_luong=product_stock.so_luong+excluded.so_luong
        ''', (item['ma_sp'], item['size'], item['so_luong']))
        conn.execute(
            'UPDATE products SET so_luong=(SELECT COALESCE(SUM(so_luong),0) FROM product_stock WHERE product_id=?) WHERE id=?',
            (item['ma_sp'], item['ma_sp']),
        )


def _insert_invoice(cursor, customer_id, cart_id, invoice_code, method, employee_id,
                    subtotal, discount, voucher_id, shipping, deposit_amount=0):
    total = subtotal - discount
    payment_status = 'Chờ cọc' if deposit_amount else 'Chưa thanh toán'
    result = cursor.execute('''
        INSERT INTO invoices(
            ma_hd,ma_kh,ma_gh,tong_tien,subtotal,discount_amount,voucher_id,trang_thai,
            phuong_thuc_tt,loai_hoa_don,ma_nv,payment_status,shipping_name,shipping_phone,
            shipping_address,shipping_region,shipping_eta_min,shipping_eta_max,deposit_amount,deposit_paid_amount,payment_mode
        ) VALUES(?,?,?,?,?,?,?,'Chờ thanh toán',?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (invoice_code, customer_id, cart_id, total, subtotal, discount, voucher_id,
          method, 'Ship COD' if method == 'COD' else 'Bank', employee_id, payment_status,
          shipping['name'], shipping['phone'], shipping['address'], shipping['region'], shipping['eta_min'],
          shipping['eta_max'], deposit_amount, 0, 'simulation'))
    return result.lastrowid


def _allocate_line_discounts(items, subtotal, discount):
    """Allocate every VND of a discount proportionally, with no rounding drift."""
    if not discount or not subtotal:
        return [0 for _ in items]
    gross = [int(item['gia_ban']) * int(item['so_luong']) for item in items]
    allocations = [(discount * amount) // subtotal for amount in gross]
    remaining = discount - sum(allocations)
    order = sorted(range(len(items)), key=lambda index: ((discount * gross[index]) % subtotal, -index), reverse=True)
    for index in order[:remaining]:
        allocations[index] += 1
    return allocations


def process_order(customer_id, phuong_thuc_tt, dia_chi_moi=None, is_buy_now=False,
                  buy_now_data=None, voucher_code='', shipping_info=None):
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        if phuong_thuc_tt not in ('COD', 'Chuyển khoản', 'Bank'):
            raise ValueError('Phương thức thanh toán không hợp lệ.')
        method = 'Chuyển khoản' if phuong_thuc_tt == 'Bank' else phuong_thuc_tt
        shipping = _validate_shipping_info(shipping_info, dia_chi_moi)
        customer = conn.execute('SELECT id,ten_kh,sdt FROM customers WHERE id=?', (customer_id,)).fetchone()
        if not customer:
            raise ValueError('Không tìm thấy tài khoản khách hàng.')
        if not shipping['name']:
            shipping['name'] = customer['ten_kh']
        employee = conn.execute('SELECT id FROM employees ORDER BY id LIMIT 1').fetchone()
        if not employee:
            raise ValueError('Chưa có nhân viên hệ thống trong cơ sở dữ liệu.')

        invoice_code = f"HD{int(time.time())}{int(time.time_ns() % 100000):05d}"
        items = []
        if is_buy_now:
            if not isinstance(buy_now_data, dict):
                raise ValueError('Thông tin mua ngay không hợp lệ.')
            try:
                product_id = int(buy_now_data.get('product_id'))
                qty = int(buy_now_data.get('so_luong', 1))
            except (TypeError, ValueError):
                raise ValueError('Sản phẩm hoặc số lượng mua không hợp lệ.')
            size = str(buy_now_data.get('size') or '').strip()
            if not size:
                raise ValueError('Vui lòng chọn kích thước sản phẩm.')
            product = conn.execute(
                "SELECT id,gia_ban,COALESCE(gia_nhap,0) gia_nhap FROM products WHERE id=? AND trang_thai='Đang bán'",
                (product_id,),
            ).fetchone()
            if not product:
                raise ValueError('Sản phẩm không tồn tại hoặc đã ngừng bán.')
            items = [{'ma_sp': product_id, 'so_luong': qty, 'size': size,
                      'gia_ban': int(product['gia_ban']), 'gia_nhap': int(product['gia_nhap'])}]
            cart_cursor = conn.execute(
                "INSERT INTO carts(ma_kh,tong_tien,trang_thai) VALUES(?,0,'Đã thanh toán')", (customer_id,)
            )
            cart_id = cart_cursor.lastrowid
        else:
            cart = conn.execute(
                "SELECT * FROM carts WHERE ma_kh=? AND trang_thai='Đang xử lý' ORDER BY id DESC LIMIT 1",
                (customer_id,),
            ).fetchone()
            if not cart:
                raise ValueError('Giỏ hàng trống.')
            rows = conn.execute('''
                SELECT cd.id,cd.ma_sp,cd.so_luong,cd.size,p.gia_ban,COALESCE(p.gia_nhap,0) gia_nhap
                FROM cart_details cd JOIN products p ON p.id=cd.ma_sp
                WHERE cd.ma_gh=? AND p.trang_thai='Đang bán' ORDER BY cd.id
            ''', (cart['id'],)).fetchall()
            if not rows:
                raise ValueError('Giỏ hàng trống hoặc sản phẩm đã ngừng bán.')
            items = [dict(row) for row in rows]
            cart_id = cart['id']

        for item in items:
            _reserve_stock(conn, int(item['ma_sp']), str(item['size']), int(item['so_luong']))
        subtotal = sum(int(item['gia_ban']) * int(item['so_luong']) for item in items)
        voucher_id, discount, voucher_error = calculate_voucher_discount(conn, voucher_code, subtotal)
        if voucher_error:
            raise ValueError(voucher_error)
        if voucher_id is not None:
            updated = conn.execute(
                'UPDATE vouchers SET so_luong=so_luong-1 WHERE id=? AND so_luong>0', (voucher_id,)
            )
            if updated.rowcount != 1:
                raise ValueError('Mã giảm giá vừa hết lượt sử dụng. Vui lòng thử lại.')

        total = subtotal - discount
        deposit_amount = COD_DEPOSIT_AMOUNT if method == 'COD' else 0
        if deposit_amount and total <= deposit_amount:
            raise ValueError('Đơn COD cần có giá trị trên 35.000đ để thu khoản cọc 35.000đ. Vui lòng chọn thanh toán toàn bộ bằng QR.')
        invoice_id = _insert_invoice(conn, customer_id, cart_id, invoice_code, method,
                                     employee['id'], subtotal, discount, voucher_id,
                                     shipping, deposit_amount)
        line_discounts = _allocate_line_discounts(items, subtotal, discount)
        for item, line_discount in zip(items, line_discounts):
            line_gross = int(item['gia_ban']) * int(item['so_luong'])
            conn.execute('''
                INSERT INTO invoice_details(ma_hd,ma_sp,so_luong,gia_ban,size,gia_nhap,discount_amount,net_total)
                VALUES(?,?,?,?,?,?,?,?)
            ''', (invoice_id, item['ma_sp'], item['so_luong'], item['gia_ban'], item['size'],
                  item['gia_nhap'], line_discount, line_gross - line_discount))
            if not is_buy_now:
                conn.execute('UPDATE cart_details SET gia_ban=? WHERE id=?', (item['gia_ban'], item['id']))

        conn.execute('UPDATE carts SET trang_thai=\'Đã thanh toán\',tong_tien=? WHERE id=?',
                     (subtotal, cart_id))
        conn.execute('UPDATE customers SET dia_chi=? WHERE id=?', (shipping['address'], customer_id))
        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,
            content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        amount_text = f"{(deposit_amount or total):,}đ"
        conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                     (customer_id, 'Chờ xác nhận thanh toán',
                      f'Đơn {invoice_code} đã được tạo trong chế độ mô phỏng. Bước xác nhận demo là {amount_text}; không có tiền thật được chuyển.'))
        conn.commit()
        return True, 'Đặt hàng thành công!', invoice_id
    except ValueError as exc:
        conn.rollback()
        return False, str(exc), None
    except Exception as exc:
        conn.rollback()
        print('Lỗi thanh toán:', exc)
        return False, 'Không thể tạo đơn hàng. Vui lòng thử lại.', None
    finally:
        conn.close()
