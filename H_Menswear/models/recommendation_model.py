import os
import sqlite3
from collections import defaultdict
from utils.text import normalize_vietnamese


def get_db_connection():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_tracking(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS product_behavior(
        id INTEGER PRIMARY KEY AUTOINCREMENT,visitor_key TEXT NOT NULL,customer_id INTEGER,
        product_id INTEGER NOT NULL,viewed_seconds INTEGER DEFAULT 0,viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS search_behavior(
        id INTEGER PRIMARY KEY AUTOINCREMENT,visitor_key TEXT NOT NULL,customer_id INTEGER,
        search_term TEXT NOT NULL DEFAULT '',category_id INTEGER,brand_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_behavior_customer_product ON product_behavior(customer_id,product_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_behavior_visitor_product ON product_behavior(visitor_key,product_id)')


def _owner_filter(customer_id=None, visitor_key=None, alias=''):
    prefix = f'{alias}.' if alias else ''
    clauses, params = [], []
    if customer_id is not None and visitor_key:
        clauses.append(f'({prefix}customer_id=? OR {prefix}visitor_key=?)')
        params.extend([customer_id, visitor_key])
    elif customer_id is not None:
        clauses.append(f'{prefix}customer_id=?')
        params.append(customer_id)
    elif visitor_key:
        clauses.append(f'{prefix}visitor_key=?')
        params.append(visitor_key)
    else:
        return '1=0', []
    return ' AND '.join(clauses), params


def record_product_view(product_id, customer_id=None, visitor_key='guest', seconds=0):
    try:
        product_id = int(product_id)
        seconds = max(0, min(int(seconds or 0), 3600))
    except (TypeError, ValueError):
        return
    conn = get_db_connection()
    try:
        ensure_tracking(conn)
        if seconds:
            cur = conn.execute('''
                UPDATE product_behavior SET viewed_seconds=MAX(viewed_seconds,?),customer_id=COALESCE(?,customer_id)
                WHERE id=(SELECT id FROM product_behavior WHERE visitor_key=? AND product_id=? ORDER BY id DESC LIMIT 1)
            ''', (seconds, customer_id, str(visitor_key), product_id))
            if cur.rowcount == 0:
                conn.execute('INSERT INTO product_behavior(visitor_key,customer_id,product_id,viewed_seconds) VALUES(?,?,?,?)',
                             (str(visitor_key), customer_id, product_id, seconds))
        else:
            conn.execute('INSERT INTO product_behavior(visitor_key,customer_id,product_id,viewed_seconds) VALUES(?,?,?,0)',
                         (str(visitor_key), customer_id, product_id))
        conn.commit()
    finally:
        conn.close()


def record_search(search_term='', category_id=None, brand_id=None, customer_id=None, visitor_key='guest'):
    term = ' '.join(str(search_term or '').split())[:120]
    try:
        category_id = int(category_id) if category_id else None
        brand_id = int(brand_id) if brand_id else None
    except (TypeError, ValueError):
        category_id, brand_id = None, None
    if not term and category_id is None and brand_id is None:
        return
    conn = get_db_connection()
    try:
        ensure_tracking(conn)
        conn.execute('''
            INSERT INTO search_behavior(visitor_key,customer_id,search_term,category_id,brand_id)
            VALUES(?,?,?,?,?)
        ''', (str(visitor_key), customer_id, term, category_id, brand_id))
        conn.commit()
    finally:
        conn.close()


def _load_signals(conn, customer_id=None, visitor_key=None):
    owner, owner_params = _owner_filter(customer_id, visitor_key)
    signal = {
        'direct': defaultdict(float), 'category': defaultdict(float), 'brand': defaultdict(float),
        'search_terms': [], 'favorite_ids': set(),
    }
    products = {
        row['id']: dict(row) for row in conn.execute(
            'SELECT id,loai_sp,ma_nsx,ten_sp,mau_sac,mo_ta FROM products'
        ).fetchall()
    }
    if owner != '1=0':
        views = conn.execute(f'''
            SELECT product_id,COUNT(*) AS views,COALESCE(SUM(MIN(viewed_seconds,600)),0) AS seconds
            FROM product_behavior WHERE {owner} AND viewed_at>=datetime('now','-180 days')
            GROUP BY product_id
        ''', owner_params).fetchall()
        for row in views:
            pid = int(row['product_id'])
            p = products.get(pid)
            signal['direct'][pid] += int(row['views']) * 6 + int(row['seconds']) / 120
            if p:
                signal['category'][p['loai_sp']] += min(8, int(row['views'])) * 1.2
                signal['brand'][p['ma_nsx']] += min(8, int(row['views'])) * 0.8

        searches = conn.execute(f'''
            SELECT search_term,category_id,brand_id FROM search_behavior
            WHERE {owner} AND created_at>=datetime('now','-180 days')
            ORDER BY id DESC LIMIT 40
        ''', owner_params).fetchall()
        for row in searches:
            if row['category_id']:
                signal['category'][row['category_id']] += 4
            if row['brand_id']:
                signal['brand'][row['brand_id']] += 3
            term = (row['search_term'] or '').strip().casefold()
            if len(term) >= 2:
                signal['search_terms'].append(term)

    if customer_id is not None:
        favorites = conn.execute('''
            SELECT p.id,p.loai_sp,p.ma_nsx FROM favorites f JOIN products p ON p.id=f.ma_sp
            WHERE f.ma_kh=?
        ''', (customer_id,)).fetchall()
        for row in favorites:
            pid = int(row['id'])
            signal['favorite_ids'].add(pid)
            signal['direct'][pid] += 30
            signal['category'][row['loai_sp']] += 7
            signal['brand'][row['ma_nsx']] += 3

        purchased = conn.execute('''
            SELECT d.ma_sp,COUNT(*) AS orders FROM invoice_details d
            JOIN invoices i ON i.id=d.ma_hd JOIN products p ON p.id=d.ma_sp
            WHERE i.ma_kh=? AND i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy'
            GROUP BY d.ma_sp ORDER BY orders DESC LIMIT 30
        ''', (customer_id,)).fetchall()
        for row in purchased:
            p = products.get(int(row['ma_sp']))
            signal['direct'][int(row['ma_sp'])] += min(12, int(row['orders']) * 4)
            if p:
                signal['category'][p['loai_sp']] += 4
                signal['brand'][p['ma_nsx']] += 2
    return signal


def _candidate_products(conn, current_product_id=None):
    sql = '''
        SELECT p.*,c.ten_loai,m.ten_nsx,
               COALESCE(stock.total_stock,p.so_luong,0) AS total_stock,
               COALESCE(s.sold,0) AS sold,COALESCE(f.likes,0) AS likes
        FROM products p
        LEFT JOIN product_categories c ON c.id=p.loai_sp
        LEFT JOIN manufacturers m ON m.id=p.ma_nsx
        LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) stock ON stock.product_id=p.id
        LEFT JOIN (
            SELECT d.ma_sp,SUM(d.so_luong) sold FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd
            WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy' GROUP BY d.ma_sp
        ) s ON s.ma_sp=p.id
        LEFT JOIN (SELECT ma_sp,COUNT(*) likes FROM favorites GROUP BY ma_sp) f ON f.ma_sp=p.id
        WHERE p.trang_thai='Đang bán' AND COALESCE(stock.total_stock,p.so_luong,0)>0
    '''
    params = []
    if current_product_id is not None:
        sql += ' AND p.id<>?'
        params.append(current_product_id)
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def _score(product, signals, category_id=None):
    pid = int(product['id'])
    category = product.get('loai_sp')
    brand = product.get('ma_nsx')
    score = signals['direct'].get(pid, 0)
    score += signals['category'].get(category, 0) * 1.5
    score += signals['brand'].get(brand, 0)
    if category_id is not None and category == category_id:
        score += 2
    text = normalize_vietnamese(' '.join(str(product.get(key) or '') for key in ('ten_sp', 'mau_sac', 'mo_ta', 'ten_loai', 'ten_nsx')))
    for term in set(signals['search_terms']):
        if normalize_vietnamese(term) in text:
            score += 9
    # Popularity helps new visitors; stock gently breaks ties toward healthy inventory.
    score += min(30, int(product.get('sold') or 0)) * 0.2
    score += min(20, int(product.get('likes') or 0)) * 0.35
    stock = int(product.get('total_stock') or 0)
    score += min(4, stock / 25)
    if stock >= 25 and (signals['category'].get(category, 0) or signals['brand'].get(brand, 0)):
        score += min(2, stock / 100)
    return score


def recommendations(customer_id=None, current_product_id=None, category_id=None, limit=8, visitor_key=None):
    conn = get_db_connection()
    try:
        ensure_tracking(conn)
        signals = _load_signals(conn, customer_id, visitor_key)
        products = _candidate_products(conn, current_product_id)
        products.sort(key=lambda p: (_score(p, signals, category_id), int(p['sold']), int(p['likes']), int(p['id'])), reverse=True)
        return products[:max(1, min(int(limit), 40))]
    finally:
        conn.close()


def get_personalization_scores(conn, customer_id=None, visitor_key=None, category_id=None):
    signals = _load_signals(conn, customer_id, visitor_key)
    products = _candidate_products(conn)
    return {int(p['id']): _score(p, signals, category_id) for p in products}


def get_outfit_suggestions(product_id, limit=4):
    conn = get_db_connection()
    try:
        current = conn.execute('''
            SELECT p.*,c.ten_loai FROM products p
            LEFT JOIN product_categories c ON c.id=p.loai_sp WHERE p.id=?
        ''', (product_id,)).fetchone()
        if not current:
            return []
        title = ((current['ten_loai'] or '') + ' ' + (current['ten_sp'] or '')).casefold()
        is_top = any(word in title for word in ('áo', 'ao', 'shirt', 'polo', 'tee', 'hoodie', 'sweater'))
        target = '%quần%' if is_top else '%áo%'
        rows = conn.execute('''
            SELECT p.*,c.ten_loai,COALESCE(s.total_stock,p.so_luong,0) AS total_stock
            FROM products p LEFT JOIN product_categories c ON c.id=p.loai_sp
            LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) s ON s.product_id=p.id
            WHERE p.id<>? AND p.trang_thai='Đang bán' AND COALESCE(s.total_stock,p.so_luong,0)>0
            ORDER BY CASE WHEN lower(COALESCE(c.ten_loai,'')) LIKE ? THEN 0 ELSE 1 END,
                     CASE WHEN lower(COALESCE(p.mau_sac,'')) LIKE '%đen%' OR lower(COALESCE(p.mau_sac,'')) LIKE '%trắng%' OR lower(COALESCE(p.mau_sac,'')) LIKE '%be%' THEN 0 ELSE 1 END,
                     p.id DESC LIMIT ?
        ''', (product_id, target, max(1, int(limit)))).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
