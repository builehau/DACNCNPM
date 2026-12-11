"""Catalog grounded fashion and inventory advice for the in app stylist."""
import re

from models.admin_demand_model import get_brand_demand_insights
from models.stylist_model import (
    get_db_connection, _parse_measurements, estimate_size, _parse_budget, _available_sizes,
    _category_for_message,
)


def _plain(value):
    import unicodedata
    value = unicodedata.normalize('NFD', str(value or '').casefold())
    return ''.join(ch for ch in value if unicodedata.category(ch) != 'Mn').replace('đ', 'd')


def _categories(conn):
    return [dict(row) for row in conn.execute('SELECT id,ten_loai FROM product_categories').fetchall()]


def _category_ids(categories, contains):
    keys = [_plain(part) for part in contains]
    return [int(row['id']) for row in categories if any(key in _plain(row['ten_loai']) for key in keys)]


def _intent(text):
    t = _plain(text)
    groups = [
        ('restock', ('nhap them', 'nhap hang', 'nen nhap', 'can nhap')),
        ('least_popular', ('it duoc quan tam', 'it ua chuong', 'it duoc ua chuong', 'it ban', 'ban cham', 'ton kho cao')),
        ('most_searched', ('tim kiem nhieu', 'duoc tim nhieu', 'tim nhieu nhat', 'hot search')),
        ('best_selling', ('ban chay', 'ban nhieu', 'ban tot', 'best seller', 'tieu thu nhieu')),
        ('most_liked', ('yeu thich nhieu', 'duoc yeu thich', 'duoc ua chuong', 'duoc quan tam nhieu', 'phoi nhieu')),
        ('newest', ('moi nhat', 'mau moi', 'vua ra mat', 'hang moi')),
        ('outfit', ('phoi voi', 'ket hop voi', 'mac cung', 'phoi do')),
        ('workwear', ('di lam', 'cong so', 'van phong', 'gap khach hang')),
        ('winter', ('mua dong', 'troi lanh', 'giu am', 'mua ret', 'mua lanh')),
        ('size', ('size nao', 'chon size', 'kich thuoc', 'vua size')),
    ]
    for key, phrases in groups:
        if any(phrase in t for phrase in phrases):
            return key
    return 'catalog'


def _rank_brands(intent, brand_filter=None):
    rows = get_brand_demand_insights(limit=20)
    if brand_filter:
        rows = [row for row in rows if int(row['id']) == int(brand_filter)]
    if intent == 'most_searched':
        rows = [row for row in rows if int(row['searches']) > 0]
        rows.sort(key=lambda row: (int(row['searches']), int(row['sold'])), reverse=True)
    elif intent == 'most_liked':
        rows = [row for row in rows if int(row['favorites']) > 0]
        rows.sort(key=lambda row: (int(row['favorites']), int(row['sold'])), reverse=True)
    elif intent == 'best_selling':
        rows = [row for row in rows if int(row['sold']) > 0]
        rows.sort(key=lambda row: (int(row['sold']), int(row['favorites'])), reverse=True)
    return rows[:5]


def _detect_brand(conn, text):
    normalized = _plain(text)
    for row in conn.execute('SELECT id,ten_nsx FROM manufacturers ORDER BY length(ten_nsx) DESC').fetchall():
        brand = _plain(row['ten_nsx']).strip()
        if brand and brand in normalized:
            return int(row['id']), str(row['ten_nsx']).strip()
    return None, None


def _data_query(conn, category_ids, brand_id, budget, intent, message, exclude_product_id=None):
    query = '''
        SELECT p.id,p.ma_sp,p.ten_sp,p.hinh_anh,p.gia_ban,p.mau_sac,p.mo_ta,p.loai_sp,p.ma_nsx,
               COALESCE(c.ten_loai,'') AS ten_loai,TRIM(COALESCE(m.ten_nsx,'')) AS ten_nsx,
               COALESCE(stock.total_stock,p.so_luong,0) AS stock,
               COALESCE(v.views,0) AS views,COALESCE(f.likes,0) AS likes,
               COALESCE(s.sold,0) AS sold,COALESCE(q.searches,0) AS searches
        FROM products p LEFT JOIN product_categories c ON c.id=p.loai_sp
        LEFT JOIN manufacturers m ON m.id=p.ma_nsx
        LEFT JOIN (SELECT product_id,SUM(so_luong) total_stock FROM product_stock GROUP BY product_id) stock ON stock.product_id=p.id
        LEFT JOIN (SELECT product_id,COUNT(*) views FROM product_behavior WHERE viewed_at>=datetime('now','-30 days') GROUP BY product_id) v ON v.product_id=p.id
        LEFT JOIN (SELECT ma_sp,COUNT(*) likes FROM favorites WHERE ngay_them>=datetime('now','-30 days') GROUP BY ma_sp) f ON f.ma_sp=p.id
        LEFT JOIN (SELECT d.ma_sp,SUM(d.so_luong) sold FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd
                   WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy'
                   AND date(COALESCE(i.paid_at,i.ngay_lap))>=date('now','-30 days') GROUP BY d.ma_sp) s ON s.ma_sp=p.id
        LEFT JOIN (
            SELECT p2.id product_id,COUNT(DISTINCT sb.id) searches FROM products p2
            LEFT JOIN product_categories c2 ON c2.id=p2.loai_sp LEFT JOIN manufacturers m2 ON m2.id=p2.ma_nsx
            JOIN search_behavior sb ON sb.created_at>=datetime('now','-30 days') AND (
                sb.category_id=p2.loai_sp OR sb.brand_id=p2.ma_nsx OR
                (length(trim(sb.search_term))>=2 AND (
                    norm(p2.ten_sp) LIKE '%'||norm(sb.search_term)||'%' OR
                    norm(COALESCE(c2.ten_loai,'')) LIKE '%'||norm(sb.search_term)||'%' OR
                    norm(COALESCE(m2.ten_nsx,'')) LIKE '%'||norm(sb.search_term)||'%'
                ))
            ) GROUP BY p2.id
        ) q ON q.product_id=p.id
        WHERE p.trang_thai='Đang bán' AND COALESCE(stock.total_stock,p.so_luong,0)>0
    '''
    params = []
    if category_ids:
        query += ' AND p.loai_sp IN (' + ','.join('?' for _ in category_ids) + ')'
        params.extend(category_ids)
    if brand_id:
        query += ' AND p.ma_nsx=?'; params.append(brand_id)
    if budget:
        query += ' AND p.gia_ban<=?'; params.append(budget)
    if exclude_product_id:
        query += ' AND p.id<>?'; params.append(exclude_product_id)
    order = {
        'best_selling': 'sold DESC,likes DESC,searches DESC',
        'most_liked': 'likes DESC,sold DESC,views DESC',
        'most_searched': 'searches DESC,views DESC,sold DESC',
        'least_popular': '(views+likes+sold+searches) ASC,stock DESC',
        'newest': 'p.id DESC',
        'restock': '((views+searches*3+likes*5+sold*7)*1.0)/(1+COALESCE(stock.total_stock,p.so_luong,0)) DESC,sold DESC',
    }.get(intent, '(views+likes*3+sold*2+searches*3) DESC,MIN(5,COALESCE(stock.total_stock,p.so_luong,0)/20.0) DESC,sold DESC,likes DESC')
    query += ' ORDER BY ' + order + ',p.id DESC LIMIT 16'
    return [dict(row) for row in conn.execute(query, params).fetchall()]


def get_style_advice(message, product_id=None, height_cm=None, weight_kg=None, admin_mode=False):
    message = ' '.join(str(message or '').split())[:500]
    if not message and not (height_cm and weight_kg):
        return {'reply': 'Bạn cho mình biết dịp mặc, món đồ muốn tìm, ngân sách và chiều cao/cân nặng nếu cần tư vấn size nhé.', 'products': []}
    if admin_mode and message:
        from models.admin_business_advisor import answer_business_question
        business_answer = answer_business_question(message)
        if business_answer:
            return business_answer
    height, weight = _parse_measurements(message, height_cm, weight_kg)
    size, budget = estimate_size(height, weight), _parse_budget(message)
    intent = _intent(message)
    conn = get_db_connection()
    try:
        categories = _categories(conn)
        brand_id, brand_name = _detect_brand(conn, message)
        current = None
        if product_id:
            try:
                current = conn.execute("SELECT p.id,p.loai_sp,c.ten_loai FROM products p LEFT JOIN product_categories c ON c.id=p.loai_sp WHERE p.id=? AND p.trang_thai='Đang bán'", (int(product_id),)).fetchone()
            except (TypeError, ValueError):
                pass
        category_ids = []
        outfit_source_name = ''
        text_plain = _plain(message)
        if intent == 'outfit':
            source = str(current['ten_loai'] or '') if current else ''
            if not source:
                source_text = message
                for phrase in ('phối với','kết hợp với','mặc cùng','phoi voi','ket hop voi','mac cung'):
                    if _plain(phrase) in text_plain:
                        source_text = text_plain.split(_plain(phrase),1)[1]
                        break
                source_id = _category_for_message(conn, source_text)
                source = next((row['ten_loai'] for row in categories if int(row['id']) == source_id), '')
            outfit_source_name = source or 'món đồ bạn đang chọn'
            if 'ao' in _plain(source):
                category_ids = _category_ids(categories, ('quần ngắn','quần dài'))
            else:
                category_ids = _category_ids(categories, ('áo phông','áo polo','áo sơ mi'))
        elif intent == 'workwear':
            explicit = _category_for_message(conn, message)
            if explicit:
                category_ids = [explicit]
            elif ' ao ' in f' {text_plain} ':
                category_ids = _category_ids(categories, ('áo phông','áo sơ mi','áo polo'))
            elif ' quan ' in f' {text_plain} ':
                category_ids = _category_ids(categories, ('quần dài','quần ngắn'))
            else:
                category_ids = _category_ids(categories, ('áo sơ mi','áo polo','quần dài'))
        elif intent == 'winter':
            explicit = _category_for_message(conn, message)
            category_ids = [explicit] if explicit else _category_ids(categories, ('áo khoác','áo polo','áo phông'))
        else:
            category_id = None
            # Prefer the full category label, then common short forms.
            for row in sorted(categories,key=lambda item:len(item['ten_loai']),reverse=True):
                if _plain(row['ten_loai']) in text_plain:
                    category_id = int(row['id']); break
            if not category_id:
                hints = (('so mi','sơ mi'),('phong','phông'),('thun','phông'),('polo','polo'),('khoac','khoác'),('short','ngắn'),('quan dai','dài'),('jean','dài'),('kaki','dài'))
                for needle, category_word in hints:
                    if needle in text_plain:
                        category_ids = _category_ids(categories,(category_word,)); break
            if not category_ids and ' ao ' in f' {text_plain} ':
                category_ids = _category_ids(categories, ('áo phông','áo sơ mi','áo polo','áo khoác'))
            elif not category_ids and ' quan ' in f' {text_plain} ':
                category_ids = _category_ids(categories, ('quần ngắn','quần dài'))
            if category_id:
                category_ids = [category_id]
        if current and intent == 'catalog' and not category_ids:
            category_ids = [int(current['loai_sp'])]

        asks_brand = 'thuong hieu' in text_plain or (brand_id is None and any(phrase in text_plain for phrase in ('hang nao','hang duoc','cac hang','nhan hang nao')))
        if asks_brand and intent in ('most_liked','most_searched','best_selling'):
            metric = _rank_brands(intent, brand_id)
            if metric:
                names = ', '.join(f"{row['ten_nsx']} ({row['searches']} lượt tìm, {row['sold']} sản phẩm bán)" for row in metric[:3])
                reply = 'Theo dữ liệu 30 ngày gần nhất, thương hiệu nổi bật là ' + names + '.'
                if brand_name and metric:
                    reply = f"Dữ liệu hiện có của {brand_name}: {metric[0]['searches']} lượt tìm kiếm, {metric[0]['favorites']} lượt yêu thích và {metric[0]['sold']} sản phẩm đã bán trong 30 ngày."
                return {'reply': reply, 'products': [], 'brands': metric}
            metric_name = {'most_searched':'lượt tìm kiếm','most_liked':'lượt yêu thích','best_selling':'đơn đã thanh toán'}[intent]
            return {'reply': f"Mình chưa có đủ dữ liệu {metric_name} theo thương hiệu trong 30 ngày gần đây để xếp hạng chính xác.", 'products': [], 'brands': []}

        candidates = _data_query(conn, category_ids, brand_id, budget, intent, message,
                                 int(current['id']) if current and intent == 'outfit' else None)
        metric_note = ''
        metric_field = {'best_selling':'sold','most_liked':'likes','most_searched':'searches'}.get(intent)
        if metric_field and candidates and max(int(item.get(metric_field) or 0) for item in candidates) == 0:
            backup_intent = 'newest' if intent == 'best_selling' else 'most_liked'
            candidates = _data_query(conn, category_ids, brand_id, budget, backup_intent, message,
                                     int(current['id']) if current and intent == 'outfit' else None)
            metric_note = {
                'best_selling':'Chưa ghi nhận đơn đã thanh toán trong 30 ngày cho bộ lọc này.',
                'most_liked':'Chưa có lượt yêu thích trong 30 ngày cho bộ lọc này.',
                'most_searched':'Chưa có lượt tìm kiếm khớp trong 30 ngày.',
            }[intent]
        products = []
        for product in candidates[:4]:
            item = {key: product[key] for key in ('id','ten_sp','hinh_anh','gia_ban','mau_sac','ten_loai','ten_nsx','stock','views','likes','sold','searches')}
            sizes = _available_sizes(conn, product['id'])
            item['available_sizes'] = sizes
            item['size_hint'] = size if size and any(str(row['size']).upper() == size for row in sizes) else None
            products.append(item)

        leads = {
            'best_selling': 'Mẫu bán chạy nhất theo số lượng đơn đã thanh toán trong 30 ngày',
            'most_liked': 'Mẫu được yêu thích nhiều nhất trong 30 ngày',
            'most_searched': 'Mẫu có tín hiệu tìm kiếm cao nhất trong 30 ngày',
            'least_popular': 'Một số mẫu hiện có tín hiệu quan tâm và bán ra thấp hơn',
            'newest': 'Các mẫu mới nhất đang còn hàng',
            'restock': 'Các mẫu có nhu cầu cao so với lượng tồn hiện tại',
            'outfit': 'Để phối cùng món bạn nêu, mình chọn nhóm trang phục bổ trợ',
            'workwear': 'Các lựa chọn gọn gàng phù hợp đi làm/công sở',
            'winter': 'Các lớp trang phục phù hợp thời tiết lạnh, ưu tiên áo khoác và món dễ phối lớp',
            'size': 'Mình sẽ lọc mẫu theo nhu cầu và số đo bạn cung cấp',
        }
        reply = (metric_note + ' Mình hiển thị các mẫu còn hàng theo độ mới và độ phù hợp để bạn tham khảo.' if metric_note else leads.get(intent, 'Mình đã lọc các mẫu đang bán và còn hàng theo nhu cầu của bạn'))
        if brand_name:
            reply += f' từ thương hiệu {brand_name}'
        if intent == 'outfit':
            reply += f' để phối với {outfit_source_name}.'
        else:
            reply += '.'
        details = []
        if budget: details.append(f'ngân sách tối đa {budget:,}đ')
        if size: details.append(f'size tham khảo {size} ({height}cm, {weight}kg)')
        if details: reply += ' Bộ lọc gồm ' + ' và '.join(details) + '.'
        if size:
            reply += ' Đây là ước lượng ban đầu; hãy so sánh bảng size hoặc gửi số đo vòng ngực/vòng eo để được tư vấn sát hơn.'
        if not products:
            reply = 'Mình chưa tìm được sản phẩm còn hàng khớp điều kiện hiện có. Bạn thử bỏ bớt thương hiệu/ngân sách hoặc xem toàn bộ danh mục nhé.'
        elif intent in ('least_popular','restock'):
            reply += ' Số liệu là tín hiệu tham khảo theo 30 ngày, không thay thế quyết định nhập hàng.'
        return {'reply': reply, 'products': products, 'size': size, 'budget': budget, 'intent': intent}
    finally:
        conn.close()
