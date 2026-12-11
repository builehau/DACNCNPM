"""Grounded answers for the admin stylist's sales and operations questions."""
from datetime import date, datetime, timedelta, timezone
import os
import re
import sqlite3

from utils.text import normalize_vietnamese


def _plain(value):
    return normalize_vietnamese(str(value or '')).casefold().strip()


def _money(value):
    return f"{int(value or 0):,}đ"


def _db():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def _paid_clause():
    return "i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy'"


def _summary(conn, start, end):
    return conn.execute(
        f"SELECT COALESCE(SUM(i.tong_tien),0) revenue,COUNT(*) orders "
        f"FROM invoices i WHERE {_paid_clause()} "
        "AND date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours')>=date(?) "
        "AND date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours')<date(?)",
        (start.isoformat(), end.isoformat()),
    ).fetchone()


def _date_range(text, today):
    quarter = re.search(r'(?:quy|q)\s*([1-4])', text)
    if not quarter and any(phrase in text for phrase in ('quy nay', 'quy hien tai')):
        number = (today.month - 1) // 3 + 1
        month = (number - 1) * 3 + 1
        start = date(today.year, month, 1)
        end = date(today.year + (number == 4), 1 if number == 4 else month + 3, 1)
        return start, end, f"quý {number}/{today.year} đến hôm nay"
    year_match = re.search(r'\b(20\d{2})\b', text)
    if quarter:
        number = int(quarter.group(1))
        year = int(year_match.group(1)) if year_match else today.year
        month = (number - 1) * 3 + 1
        start = date(year, month, 1)
        end = date(year + (month > 9), (month + 2) % 12 + 1, 1)
        return start, end, f"quý {number}/{year}"
    if 'nam' in text and year_match:
        year = int(year_match.group(1))
        return date(year, 1, 1), date(year + 1, 1, 1), f"năm {year}"
    if any(word in text for word in ('thang nay', 'hien tai', 'hom nay', 'thang hien tai')) or 'doanh thu' in text:
        start = today.replace(day=1)
        next_month = date(today.year + (today.month == 12), 1 if today.month == 12 else today.month + 1, 1)
        return start, next_month, f"tháng {today.month}/{today.year} đến hôm nay"
    return None


def _product_cards(rows):
    return [{
        'id': row['id'], 'ten_sp': row['ten_sp'], 'hinh_anh': row.get('hinh_anh'),
        'gia_ban': row.get('gia_ban', 0), 'ten_loai': row.get('ten_loai'),
        'ten_nsx': row.get('ten_nsx'), 'available_sizes': [],
    } for row in rows[:4]]


def answer_business_question(message):
    """Return a grounded admin answer, or None when the query is styling/catalog help."""
    text = _plain(message)
    if not text:
        return None

    revenue_question = 'doanh thu' in text or 'bao nhieu tien da thu' in text
    employee_question = ('nhan vien' in text or 'nhan su' in text) and any(
        word in text for word in ('tot', 'hieu qua', 'ban tot', 'doanh thu', 'nhieu don', 'nao')
    )
    customer_question = ('khach hang' in text or 'khach mua' in text) and not any(
        word in text for word in ('tim kiem', 'tim nhieu', 'duoc tim')
    ) and any(
        word in text for word in ('mua nhieu', 'chi tieu', 'than thiet', 'top', 'nao', 'nhieu nhat')
    )
    operations_question = any(word in text for word in ('don hang', 'van hanh', 'don nao', 'dang xu ly')) and any(
        word in text for word in ('cho', 'xu ly', 'tre', 'tinh trang', 'bao nhieu', 'can lam')
    )
    reduce_question = any(word in text for word in ('giam nhap', 'nen giam', 'nhap it lai', 'hang ton', 'day ton', 'ton kho cao'))
    restock_question = any(word in text for word in ('nhap them', 'nen nhap', 'nhap hang', 'bo sung hang'))
    demand_question = any(word in text for word in ('tim kiem', 'duoc tim', 'khach tim', 'nhieu nguoi tim')) and any(
        word in text for word in ('san pham', 'mat hang', 'mau nao', 'nao nhieu', 'nhieu nhat')
    )

    if not any((revenue_question, employee_question, customer_question, operations_question,
                reduce_question, restock_question, demand_question)):
        return None

    # Demand insights also initialize behavior tables for older databases.
    from models.admin_demand_model import get_demand_insights
    demand_rows, top_searches = get_demand_insights()
    conn = _db()
    try:
        if revenue_question:
            today = datetime.now(timezone(timedelta(hours=7))).date()
            quarter_numbers = []
            for first, following in re.findall(r'(?:quy|q)\s*([1-4])|[,;/]\s*([1-4])', text):
                quarter_numbers.append(int(first or following))
            all_quarters = any(phrase in text for phrase in ('cac quy', 'theo tung quy', '4 quy'))
            if len(set(quarter_numbers)) > 1 or all_quarters:
                year_match = re.search(r'\b(20\d{2})\b', text)
                year = int(year_match.group(1)) if year_match else today.year
                selected = sorted(set(quarter_numbers)) if quarter_numbers and not all_quarters else [1, 2, 3, 4]
                results = []
                for number in selected:
                    month = (number - 1) * 3 + 1
                    start = date(year, month, 1)
                    end = date(year + (number == 4), 1 if number == 4 else month + 3, 1)
                    end = min(end, today + timedelta(days=1))
                    row = _summary(conn, start, end)
                    results.append(f"Q{number}: {_money(row['revenue'])} ({row['orders']} đơn)")
                return {'reply': f"Doanh thu theo quý năm {year}, chỉ tính đơn đã thanh toán: " + ' · '.join(results) + '.', 'products': [], 'intent': 'admin_revenue'}
            period = _date_range(text, today)
            if period:
                start, end, label = period
                end = min(end, today + timedelta(days=1))
                row = _summary(conn, start, end)
                return {
                    'reply': f"Doanh thu đã thu trong {label}: {_money(row['revenue'])} từ {row['orders']} đơn đã thanh toán. Mình chỉ tính đơn có payment_status là 'Đã thanh toán'; đơn chưa thu tiền không được cộng vào doanh thu.",
                    'products': [], 'intent': 'admin_revenue',
                }
            month_start = today.replace(day=1)
            next_month = date(today.year + (today.month == 12), 1 if today.month == 12 else today.month + 1, 1)
            month = _summary(conn, month_start, min(next_month, today + timedelta(days=1)))
            all_time = conn.execute(
                f"SELECT COALESCE(SUM(i.tong_tien),0) revenue,COUNT(*) orders FROM invoices i WHERE {_paid_clause()}"
            ).fetchone()
            return {
                'reply': f"Tính đến hôm nay, tháng {today.month}/{today.year} đã thu {_money(month['revenue'])} từ {month['orders']} đơn đã thanh toán. Lũy kế toàn thời gian: {_money(all_time['revenue'])} từ {all_time['orders']} đơn. Đây là doanh thu đơn đã thu tiền, không gồm đơn đang chờ.",
                'products': [], 'intent': 'admin_revenue',
            }

        if employee_question:
            rows = conn.execute(
                f"SELECT e.ten_nv,e.ma_nv,COUNT(i.id) paid_orders,COALESCE(SUM(i.tong_tien),0) revenue "
                f"FROM employees e LEFT JOIN invoices i ON i.ma_nv=e.id AND {_paid_clause()} "
                "GROUP BY e.id ORDER BY revenue DESC,paid_orders DESC,e.ten_nv LIMIT 5"
            ).fetchall()
            active = [row for row in rows if int(row['paid_orders'] or 0) > 0]
            if not active:
                return {'reply': 'Chưa có đơn đã thanh toán được gán cho nhân viên để so sánh. Khi dữ liệu bán hàng được ghi nhận đầy đủ, mình sẽ xếp theo doanh thu và số đơn đã thu tiền.', 'products': [], 'intent': 'admin_employee'}
            ranked = '; '.join(f"{row['ten_nv']} — {_money(row['revenue'])}, {row['paid_orders']} đơn" for row in active[:3])
            return {'reply': 'Xếp hạng tham khảo theo doanh thu đơn đã thanh toán (không đánh giá toàn bộ thái độ/chất lượng công việc): ' + ranked + '.', 'products': [], 'intent': 'admin_employee'}

        if customer_question:
            rows = conn.execute(
                f"SELECT c.ten_kh,COUNT(i.id) paid_orders,COALESCE(SUM(i.tong_tien),0) spend "
                f"FROM customers c JOIN invoices i ON i.ma_kh=c.id WHERE {_paid_clause()} "
                "GROUP BY c.id ORDER BY spend DESC,paid_orders DESC LIMIT 5"
            ).fetchall()
            if not rows:
                return {'reply': 'Chưa có đơn đã thanh toán để xếp hạng khách hàng.', 'products': [], 'intent': 'admin_customer'}
            ranking = '; '.join(f"{row['ten_kh']} — {_money(row['spend'])}, {row['paid_orders']} đơn" for row in rows[:5])
            return {'reply': 'Khách có tổng chi tiêu đã thanh toán cao nhất: ' + ranking + '.', 'products': [], 'intent': 'admin_customer'}

        if operations_question:
            rows = conn.execute(
                "SELECT trang_thai,COUNT(*) count FROM invoices WHERE trang_thai NOT IN ('Đã hủy','Yêu cầu hủy') GROUP BY trang_thai ORDER BY count DESC"
            ).fetchall()
            summary = ' · '.join(f"{row['trang_thai']}: {row['count']}" for row in rows) or 'Chưa có đơn hàng.'
            pending_payment = conn.execute("SELECT COUNT(*) FROM invoices WHERE payment_status NOT IN ('Đã thanh toán','Đã thanh toán mô phỏng') AND trang_thai NOT IN ('Đã hủy','Yêu cầu hủy')").fetchone()[0]
            return {'reply': f"Tình hình đơn hiện tại: {summary}. Có {pending_payment} đơn chưa thanh toán đủ. Trạng thái mô phỏng chỉ phục vụ thao tác demo, không phải xác nhận tiền vào ngân hàng.", 'products': [], 'intent': 'admin_operations'}

        if reduce_question:
            rows = [row for row in demand_rows if row.get('recommendation') == 'Giảm nhập, ưu tiên đẩy tồn']
            rows.sort(key=lambda row: (int(row.get('stock') or 0), -int(row.get('demand_score') or 0)), reverse=True)
            if not rows:
                return {'reply': 'Hiện chưa có sản phẩm thỏa ngưỡng “tồn từ 30 và điểm nhu cầu thấp” trong dữ liệu 30 ngày. Có thể lọc bảng Nhu cầu & tồn kho để xem từng mặt hàng.', 'products': [], 'intent': 'admin_reduce'}
            lines = '; '.join(f"{r['ten_sp']} (tồn {r['stock']}, tìm {r['searches']}, xem {r['views']}, thích {r['favorites']}, bán {r['sold']})" for r in rows[:5])
            return {'reply': 'Các mẫu nên tạm giảm/hoãn nhập và ưu tiên chương trình đẩy tồn: ' + lines + '. Đây là tín hiệu 30 ngày, nên kiểm tra mùa vụ và biên lợi nhuận trước khi chốt.', 'products': _product_cards(rows), 'intent': 'admin_reduce'}

        if restock_question:
            rows = [row for row in demand_rows if row.get('recommendation') == 'Cân nhắc nhập thêm']
            rows.sort(key=lambda row: (int(row.get('demand_score') or 0), -int(row.get('stock') or 0)), reverse=True)
            if not rows:
                return {'reply': 'Chưa có mẫu nào vượt ngưỡng nhu cầu cao so với tồn kho để đề xuất nhập thêm. Bạn có thể xem nhóm “Theo dõi” và cập nhật số tồn theo size trước khi quyết định.', 'products': [], 'intent': 'admin_restock'}
            lines = '; '.join(f"{r['ten_sp']} (tồn {r['stock']}, tìm {r['searches']}, thích {r['favorites']}, bán {r['sold']})" for r in rows[:5])
            return {'reply': 'Các mẫu nên cân nhắc bổ sung trước theo nhu cầu ghi nhận 30 ngày: ' + lines + '. Hãy đối chiếu tồn theo size và thời gian nhập hàng trước khi đặt nhà cung cấp.', 'products': _product_cards(rows), 'intent': 'admin_restock'}

        if demand_question:
            rows = [row for row in demand_rows if int(row.get('searches') or 0) > 0]
            rows.sort(key=lambda row: (int(row.get('searches') or 0), int(row.get('views') or 0)), reverse=True)
            if rows:
                answer = '; '.join(f"{r['ten_sp']} — {r['searches']} lượt tìm liên quan" for r in rows[:5])
                return {'reply': 'Sản phẩm có nhiều tín hiệu tìm kiếm liên quan nhất trong 30 ngày: ' + answer + '. Các tìm kiếm theo danh mục/thương hiệu có thể gắn tín hiệu cho nhiều mẫu cùng nhóm; xem từ khóa bên cạnh để xác định chính xác ý định nhập hàng.', 'products': _product_cards(rows), 'intent': 'admin_search_demand'}
            terms = '; '.join(f"{row['search_term']} ({row['count']})" for row in top_searches[:5])
            return {'reply': 'Chưa có lượt tìm kiếm khớp trực tiếp với sản phẩm. Từ khóa tìm kiếm phổ biến gần đây: ' + (terms or 'chưa ghi nhận') + '.', 'products': [], 'intent': 'admin_search_demand'}
    finally:
        conn.close()
