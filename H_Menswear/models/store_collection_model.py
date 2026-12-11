import math
import os
import sqlite3

from models.recommendation_model import get_personalization_scores


def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def get_shop_data(category_id=None, brand_id=None, sort_by='default', page=1, limit=12,
                  customer_id=None, visitor_key=None):
    conn = get_db_connection()
    try:
        filters = ["p.trang_thai='Đang bán'"]
        params = []
        if category_id:
            filters.append('p.loai_sp=?')
            params.append(category_id)
        if brand_id:
            filters.append('p.ma_nsx=?')
            params.append(brand_id)
        where = ' AND '.join(filters)
        total_records = conn.execute(f'SELECT COUNT(*) FROM products p WHERE {where}', params).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records else 1
        products = [dict(row) for row in conn.execute(f'''
            SELECT p.*,c.ten_loai,b.ten_nsx,
                   COALESCE(s.total_stock,p.so_luong,0) AS available_stock
            FROM products p
            LEFT JOIN product_categories c ON c.id=p.loai_sp
            LEFT JOIN manufacturers b ON b.id=p.ma_nsx
            LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) s ON s.product_id=p.id
            WHERE {where}
        ''', params).fetchall()]
        if sort_by == 'price_asc':
            products.sort(key=lambda p: (int(p['gia_ban']), int(p['id'])))
        elif sort_by == 'price_desc':
            products.sort(key=lambda p: (int(p['gia_ban']), int(p['id'])), reverse=True)
        elif sort_by == 'newest':
            products.sort(key=lambda p: int(p['id']), reverse=True)
        else:
            scores = get_personalization_scores(conn, customer_id, visitor_key, category_id)
            products.sort(key=lambda p: (scores.get(int(p['id']), 0), int(p['id'])), reverse=True)
        page = max(1, int(page or 1))
        offset = (page - 1) * limit
        products = products[offset:offset + limit]
        categories = [dict(row) for row in conn.execute('SELECT * FROM product_categories').fetchall()]
        brands = [dict(row) for row in conn.execute('SELECT * FROM manufacturers').fetchall()]
        return products, categories, brands, total_pages
    finally:
        conn.close()
