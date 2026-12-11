import os
import re
import sqlite3
from utils.text import normalize_vietnamese


SIZE_ORDER = {'XS': 0, 'S': 1, 'M': 2, 'L': 3, 'XL': 4, 'XXL': 5, 'XXXL': 6}


def get_db_connection():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.create_function('norm', 1, normalize_vietnamese)
    return conn


def _parse_measurements(message, height_cm=None, weight_kg=None):
    try:
        height = int(height_cm) if height_cm not in (None, '') else None
    except (TypeError, ValueError):
        height = None
    try:
        weight = int(weight_kg) if weight_kg not in (None, '') else None
    except (TypeError, ValueError):
        weight = None
    if not height:
        match = re.search(r'(?<!\d)(1[4-9]\d|20\d)\s*(?:cm)?\b', message)
        height = int(match.group(1)) if match else None
    if not weight:
        match = re.search(r'(?<!\d)(3\d|[4-9]\d|1[0-7]\d)\s*(?:kg|ký|ki-lo)?\b', message)
        weight = int(match.group(1)) if match else None
    if height and not 130 <= height <= 220:
        height = None
    if weight and not 35 <= weight <= 180:
        weight = None
    return height, weight


def estimate_size(height_cm, weight_kg):
    """A starting estimate only; the catalog currently has no garment measurements."""
    if not height_cm or not weight_kg:
        return None
    height, weight = int(height_cm), int(weight_kg)
    if height <= 165:
        return 'S' if weight <= 55 else 'M' if weight <= 66 else 'L' if weight <= 77 else 'XL' if weight <= 88 else 'XXL'
    if height <= 172:
        return 'S' if weight <= 58 else 'M' if weight <= 69 else 'L' if weight <= 80 else 'XL' if weight <= 91 else 'XXL'
    if height <= 180:
        return 'S' if weight <= 62 else 'M' if weight <= 73 else 'L' if weight <= 84 else 'XL' if weight <= 95 else 'XXL'
    return 'M' if weight <= 66 else 'L' if weight <= 77 else 'XL' if weight <= 88 else 'XXL'


def _parse_budget(message):
    text = message.casefold().replace(',', '.')
    pattern = r'(\d+(?:\.\d+)?)\s*(triệu|tr|nghìn|nghin|k)?\b'
    for match in re.finditer(pattern, text):
        value = float(match.group(1))
        unit = (match.group(2) or '').lower()
        if unit in ('triệu', 'tr'):
            value *= 1_000_000
        elif unit in ('nghìn', 'nghin', 'k'):
            value *= 1_000
        elif value < 10_000:
            continue
        amount = int(value)
        if 50_000 <= amount <= 100_000_000:
            return amount
    return None


def _category_for_message(conn, message):
    text = message.casefold()
    rows = conn.execute('SELECT id,ten_loai FROM product_categories').fetchall()
    candidates = sorted(rows, key=lambda row: len(str(row['ten_loai'])), reverse=True)
    for row in candidates:
        name = row['ten_loai'].casefold()
        if name in text:
            return int(row['id'])
    hints = (
        (('sơ mi', 'so mi', 'công sở', 'cong so'), ('sơ mi',)),
        (('phông', 'thun', 'tee', 't-shirt'), ('phông',)),
        (('polo',), ('polo',)),
        (('khoác', 'khoac', 'áo khoác', 'jacket'), ('khoác',)),
        (('short', 'quần ngắn', 'quan ngan'), ('ngắn',)),
        (('quần dài', 'quan dai', 'jean', 'jogger', 'kaki'), ('dài',)),
    )
    for keywords, needles in hints:
        if any(key in text for key in keywords):
            for row in rows:
                if any(needle in row['ten_loai'].casefold() for needle in needles):
                    return int(row['id'])
    return None


def _available_sizes(conn, product_id):
    rows = conn.execute(
        'SELECT size,so_luong FROM product_stock WHERE product_id=? AND so_luong>0 ORDER BY size',
        (product_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_style_advice(message, product_id=None, height_cm=None, weight_kg=None):
    message = ' '.join(str(message or '').split())[:500]
    if not message and not (height_cm and weight_kg):
        return {'reply': 'Bạn cho mình biết dịp mặc, món đồ muốn tìm, ngân sách và chiều cao/cân nặng nếu cần tư vấn size nhé.', 'products': []}
    height, weight = _parse_measurements(message, height_cm, weight_kg)
    size = estimate_size(height, weight)
    budget = _parse_budget(message)
    conn = get_db_connection()
    try:
        category_id = _category_for_message(conn, message)
        current = None
        if product_id:
            try:
                current = conn.execute(
                    "SELECT id,loai_sp FROM products WHERE id=? AND trang_thai='Đang bán'", (int(product_id),)
                ).fetchone()
            except (TypeError, ValueError):
                current = None
        if category_id is None and current:
            category_id = int(current['loai_sp'])

        query = '''
            SELECT p.id,p.ten_sp,p.hinh_anh,p.gia_ban,p.mau_sac,p.mo_ta,p.loai_sp,
                   COALESCE(c.ten_loai,'') AS ten_loai,
                   COALESCE(stock.total_stock,p.so_luong,0) AS stock,
                   COALESCE(v.views,0) AS views,COALESCE(f.likes,0) AS likes,
                   COALESCE(s.sold,0) AS sold
            FROM products p LEFT JOIN product_categories c ON c.id=p.loai_sp
            LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) stock ON stock.product_id=p.id
            LEFT JOIN (SELECT product_id,COUNT(*) views FROM product_behavior WHERE viewed_at>=datetime('now','-30 days') GROUP BY product_id) v ON v.product_id=p.id
            LEFT JOIN (SELECT ma_sp,COUNT(*) likes FROM favorites GROUP BY ma_sp) f ON f.ma_sp=p.id
            LEFT JOIN (SELECT d.ma_sp,SUM(d.so_luong) sold FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd
                       WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy' GROUP BY d.ma_sp) s ON s.ma_sp=p.id
            WHERE p.trang_thai='Đang bán' AND COALESCE(stock.total_stock,p.so_luong,0)>0
        '''
        params = []
        if category_id:
            query += ' AND p.loai_sp=?'
            params.append(category_id)
        if budget:
            query += ' AND p.gia_ban<=?'
            params.append(budget)
        text = message.casefold()
        style_terms = [term for term in ('basic', 'oversize', 'thể thao', 'the thao', 'công sở', 'cong so', 'casual', 'slimfit') if term in text]
        for term in style_terms:
            query += " AND lower(p.ten_sp || ' ' || COALESCE(p.mo_ta,'')) LIKE ?"
            params.append(f'%{term}%')
        # Relevance stays primary; healthy on-hand stock only breaks close ties
        # so the assistant can help move inventory without ignoring the request.
        query += ''' ORDER BY (
            COALESCE(v.views,0)*1.0 + COALESCE(f.likes,0)*3.0 + COALESCE(s.sold,0)*2.0
            + MIN(5,COALESCE(stock.total_stock,p.so_luong,0)/20.0)
        ) DESC,stock DESC,p.id DESC LIMIT 12'''
        # The query only uses bound values, including the customer's search/style terms.
        candidates = [dict(row) for row in conn.execute(query, params).fetchall()]
        if current and not any(int(row['id']) == int(current['id']) for row in candidates):
            current_product = conn.execute('''
                SELECT p.id,p.ten_sp,p.hinh_anh,p.gia_ban,p.mau_sac,p.mo_ta,p.loai_sp,
                       COALESCE(c.ten_loai,'') ten_loai,COALESCE(s.total_stock,p.so_luong,0) stock,
                       0 views,0 likes,0 sold
                FROM products p LEFT JOIN product_categories c ON c.id=p.loai_sp
                LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) s ON s.product_id=p.id
                WHERE p.id=? AND p.trang_thai='Đang bán' AND COALESCE(s.total_stock,p.so_luong,0)>0
            ''', (current['id'],)).fetchone()
            if current_product:
                candidates.insert(0, dict(current_product))
        products = []
        for product in candidates[:4]:
            item = {key: product[key] for key in ('id', 'ten_sp', 'hinh_anh', 'gia_ban', 'mau_sac', 'ten_loai')}
            sizes = _available_sizes(conn, product['id'])
            item['available_sizes'] = sizes
            item['size_hint'] = size if size and any(row['size'].upper() == size for row in sizes) else None
            products.append(item)

        lead = 'Mình lọc các mẫu đúng nhóm bạn đang tìm' if category_id else 'Mình chọn một số mẫu dễ phối và còn hàng'
        details = []
        if budget:
            details.append(f'ngân sách tối đa {budget:,}đ')
        if size:
            details.append(f'size ước lượng {size} với số đo {height}cm, {weight}kg')
        reply = lead + (', ' + ' và '.join(details) if details else '') + '.'
        if size:
            reply += ' Size chỉ là ước lượng ban đầu vì sản phẩm chưa có số đo áo/quần chi tiết; hãy so sánh với bảng size của cửa hàng trước khi đặt.'
            if products and not any(item['size_hint'] for item in products):
                available = sorted({row['size'] for item in products for row in item['available_sizes']})
                reply += ' Hiện các mẫu gợi ý không còn đúng size tham khảo; size còn hàng: ' + (', '.join(available) or 'chưa cập nhật') + '.'
        if not products:
            reply = 'Mình chưa tìm được mẫu còn hàng khớp toàn bộ điều kiện. Bạn thử nới ngân sách hoặc chọn nhóm sản phẩm khác nhé.'
        elif len(products) < 4:
            reply += ' Danh sách hiện có ít mẫu đúng điều kiện, mình không thêm sản phẩm ngoài yêu cầu.'
        return {'reply': reply, 'products': products, 'size': size, 'budget': budget}
    finally:
        conn.close()
