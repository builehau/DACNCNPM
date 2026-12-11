import os
import sqlite3
from utils.text import normalize_vietnamese


def get_db_connection():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.create_function('norm', 1, normalize_vietnamese)
    return conn


def get_demand_insights():
    conn = get_db_connection()
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS product_behavior(
            id INTEGER PRIMARY KEY AUTOINCREMENT,visitor_key TEXT NOT NULL,customer_id INTEGER,
            product_id INTEGER NOT NULL,viewed_seconds INTEGER DEFAULT 0,viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS search_behavior(
            id INTEGER PRIMARY KEY AUTOINCREMENT,visitor_key TEXT NOT NULL,customer_id INTEGER,
            search_term TEXT NOT NULL DEFAULT '',category_id INTEGER,brand_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        rows = conn.execute('''
            SELECT p.id,p.ma_sp,p.ten_sp,p.hinh_anh,c.ten_loai,m.ten_nsx,
                   COALESCE(stock.total_stock,p.so_luong,0) AS stock,
                   COALESCE(v.views,0) AS views,COALESCE(v.visitors,0) AS visitors,
                   COALESCE(f.favorites,0) AS favorites,COALESCE(s.sold,0) AS sold,
                   COALESCE(q.searches,0) AS searches
            FROM products p
            LEFT JOIN product_categories c ON c.id=p.loai_sp
            LEFT JOIN manufacturers m ON m.id=p.ma_nsx
            LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) stock ON stock.product_id=p.id
            LEFT JOIN (
                SELECT product_id,COUNT(*) views,COUNT(DISTINCT visitor_key) visitors
                FROM product_behavior WHERE viewed_at>=datetime('now','-30 days') GROUP BY product_id
            ) v ON v.product_id=p.id
            LEFT JOIN (
                SELECT ma_sp,COUNT(*) favorites FROM favorites WHERE ngay_them>=datetime('now','-30 days') GROUP BY ma_sp
            ) f ON f.ma_sp=p.id
            LEFT JOIN (
                SELECT d.ma_sp,SUM(d.so_luong) sold FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd
                WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy'
                  AND date(COALESCE(i.paid_at,i.ngay_lap))>=date('now','-30 days')
                GROUP BY d.ma_sp
            ) s ON s.ma_sp=p.id
            LEFT JOIN (
                SELECT p2.id product_id,COUNT(sb.id) searches
                FROM products p2
                LEFT JOIN product_categories c2 ON c2.id=p2.loai_sp
                LEFT JOIN manufacturers m2 ON m2.id=p2.ma_nsx
                JOIN search_behavior sb ON sb.created_at>=datetime('now','-30 days')
                  AND (sb.category_id=p2.loai_sp OR sb.brand_id=p2.ma_nsx OR
                       (length(trim(sb.search_term))>=2 AND (
                           norm(p2.ten_sp) LIKE '%'||norm(sb.search_term)||'%' OR
                           norm(COALESCE(p2.mau_sac,'')) LIKE '%'||norm(sb.search_term)||'%' OR
                           norm(COALESCE(c2.ten_loai,'')) LIKE '%'||norm(sb.search_term)||'%' OR
                           norm(COALESCE(m2.ten_nsx,'')) LIKE '%'||norm(sb.search_term)||'%'
                       )))
                GROUP BY p2.id
            ) q ON q.product_id=p.id
            WHERE p.trang_thai='Đang bán'
        ''').fetchall()

        insights = []
        for raw in rows:
            item = dict(raw)
            item['demand_score'] = item['views'] + item['searches'] * 3 + item['favorites'] * 5 + item['sold'] * 7
            signals = item['views'] + item['searches'] + item['favorites'] + item['sold']
            if signals == 0:
                item['recommendation'] = 'Chưa đủ dữ liệu'
                item['reason'] = 'Chưa ghi nhận lượt quan tâm hoặc đơn thanh toán trong 30 ngày.'
                item['priority'] = 0
            elif item['demand_score'] >= 30 and item['stock'] <= max(10, item['sold'] * 2 + 5):
                item['recommendation'] = 'Cân nhắc nhập thêm'
                item['reason'] = 'Lượt quan tâm và bán ra cao so với tồn kho hiện tại.'
                item['priority'] = 2
            elif item['stock'] >= 30 and item['demand_score'] < 10:
                item['recommendation'] = 'Giảm nhập, ưu tiên đẩy tồn'
                item['reason'] = 'Tồn kho cao nhưng nhu cầu ghi nhận còn thấp.'
                item['priority'] = 1
            else:
                item['recommendation'] = 'Theo dõi'
                item['reason'] = 'Nhu cầu và tồn kho đang ở mức cân bằng hoặc cần thêm dữ liệu.'
                item['priority'] = 0
            insights.append(item)
        insights.sort(key=lambda item: (item['priority'], item['demand_score'], item['stock']), reverse=True)

        top_searches = [dict(row) for row in conn.execute('''
            SELECT search_term,COUNT(*) AS count FROM search_behavior
            WHERE created_at>=datetime('now','-30 days') AND trim(search_term)!=''
            GROUP BY lower(search_term) ORDER BY count DESC LIMIT 10
        ''').fetchall()]
        return insights, top_searches
    finally:
        conn.close()


def get_brand_demand_insights(limit=10):
    conn = get_db_connection()
    try:
        rows = conn.execute('''
            SELECT m.id,TRIM(m.ten_nsx) AS ten_nsx,
                COUNT(DISTINCT p.id) AS products,
                COALESCE(v.views,0) AS views,COALESCE(f.favorites,0) AS favorites,
                COALESCE(s.sold,0) AS sold,COALESCE(q.searches,0) AS searches
            FROM manufacturers m
            LEFT JOIN products p ON p.ma_nsx=m.id AND p.trang_thai='Đang bán'
            LEFT JOIN (
                SELECT p.ma_nsx,COUNT(*) views FROM product_behavior b JOIN products p ON p.id=b.product_id
                WHERE b.viewed_at>=datetime('now','-30 days') GROUP BY p.ma_nsx
            ) v ON v.ma_nsx=m.id
            LEFT JOIN (
                SELECT p.ma_nsx,COUNT(*) favorites FROM favorites f JOIN products p ON p.id=f.ma_sp
                WHERE f.ngay_them>=datetime('now','-30 days') GROUP BY p.ma_nsx
            ) f ON f.ma_nsx=m.id
            LEFT JOIN (
                SELECT p.ma_nsx,SUM(d.so_luong) sold FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd
                JOIN products p ON p.id=d.ma_sp WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy'
                  AND date(COALESCE(i.paid_at,i.ngay_lap))>=date('now','-30 days') GROUP BY p.ma_nsx
            ) s ON s.ma_nsx=m.id
            LEFT JOIN (
                SELECT m2.id brand_id,COUNT(sb.id) searches FROM manufacturers m2
                JOIN search_behavior sb ON sb.created_at>=datetime('now','-30 days') AND (
                    sb.brand_id=m2.id OR (length(trim(sb.search_term))>=2 AND norm(sb.search_term) LIKE '%'||norm(trim(m2.ten_nsx))||'%')
                ) GROUP BY m2.id
            ) q ON q.brand_id=m.id
            GROUP BY m.id
        ''').fetchall()
        result = [dict(row) for row in rows]
        for item in result:
            item['demand_score'] = item['searches']*3 + item['favorites']*5 + item['sold']*7 + item['views']
        result.sort(key=lambda item: (item['demand_score'],item['searches'],item['sold']), reverse=True)
        return result[:max(1,min(int(limit),1000))]
    finally:
        conn.close()


def get_stylist_demand_signals(limit=10):
    conn = get_db_connection()
    try:
        rows = conn.execute('''
            SELECT signal_label,intent,count,updated_at FROM stylist_demand_signals
            WHERE updated_at>=datetime('now','-30 days')
            ORDER BY count DESC,updated_at DESC LIMIT ?
        ''', (max(1,min(int(limit),30)),)).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error:
        return []
    finally:
        conn.close()
