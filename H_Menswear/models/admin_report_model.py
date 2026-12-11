import os,sqlite3

def get_db_connection():
    p=os.path.join(os.path.dirname(os.path.dirname(__file__)),'database','store.db'); c=sqlite3.connect(p,timeout=10); c.row_factory=sqlite3.Row; return c

def get_detailed_report_data():
    conn=get_db_connection()
    try:
        statuses=[dict(r) for r in conn.execute('SELECT trang_thai,COUNT(*) count FROM invoices GROUP BY trang_thai').fetchall()]
        employees=[dict(r) for r in conn.execute("SELECT e.ten_nv,COUNT(i.id) count FROM employees e LEFT JOIN invoices i ON e.id=i.ma_nv GROUP BY e.id ORDER BY count DESC").fetchall()]
        pending_feedback_count=conn.execute("SELECT COUNT(*) FROM feedbacks WHERE COALESCE(trang_thai,'Chờ xử lý') NOT IN ('Đã xử lý','Đã phản hồi','Đã trả lời')").fetchone()[0]
        feedbacks=[dict(r) for r in conn.execute("SELECT * FROM feedbacks WHERE COALESCE(trang_thai,'Chờ xử lý') NOT IN ('Đã xử lý','Đã phản hồi','Đã trả lời') ORDER BY ngay_gui DESC LIMIT 10").fetchall()]
        revenue=conn.execute("SELECT COALESCE(SUM(tong_tien),0) FROM invoices WHERE payment_status='Đã thanh toán'").fetchone()[0]
        customers=conn.execute('SELECT COUNT(*) FROM customers').fetchone()[0]
        pending_cancel=conn.execute("SELECT COUNT(*) FROM invoices WHERE trang_thai='Yêu cầu hủy'").fetchone()[0]
        needs=conn.execute("SELECT COUNT(*) FROM invoices WHERE trang_thai IN ('Chờ thanh toán','Đã xác nhận','Đã đóng gói','Đang giao')").fetchone()[0]
        completed=conn.execute("SELECT COUNT(*) FROM invoices WHERE trang_thai IN ('Đã giao','Đã thanh toán')").fetchone()[0]
        total=conn.execute("SELECT COUNT(*) FROM invoices WHERE trang_thai!='Đã hủy'").fetchone()[0]
        completion=round(completed*100/total) if total else 0
        return statuses,employees,feedbacks,revenue,customers,pending_cancel,needs,completion,pending_feedback_count
    finally:conn.close()

def update_feedback_reply(fb_id, reply_content, status='Đã phản hồi'):
    conn=get_db_connection()
    try:
        cur=conn.execute("UPDATE feedbacks SET trang_thai=?,admin_reply=? WHERE id=?",(status,reply_content,fb_id))
        conn.commit(); return cur.rowcount>0
    finally:conn.close()
