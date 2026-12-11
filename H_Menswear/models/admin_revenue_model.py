import os,sqlite3

def get_db_connection():
    p=os.path.join(os.path.dirname(os.path.dirname(__file__)),'database','store.db'); c=sqlite3.connect(p,timeout=10); c.row_factory=sqlite3.Row; return c

def get_revenue_report(start_date=None,end_date=None,year=None):
    conn=get_db_connection()
    try:
        cols={r['name'] for r in conn.execute('PRAGMA table_info(products)').fetchall()}
        if 'gia_nhap' not in cols: conn.execute('ALTER TABLE products ADD COLUMN gia_nhap INTEGER DEFAULT 0'); conn.commit()
        paid_clauses=[]; order_clauses=[]; params=[]; order_params=[]
        if year:
            paid_clauses.append("strftime('%Y',COALESCE(i.paid_at,i.ngay_lap),'+7 hours')=?"); params.append(str(year))
            order_clauses.append("strftime('%Y',i.ngay_lap,'+7 hours')=?"); order_params.append(str(year))
        else:
            if start_date:
                paid_clauses.append("date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours')>=date(?)"); params.append(start_date)
                order_clauses.append("date(i.ngay_lap,'+7 hours')>=date(?)"); order_params.append(start_date)
            if end_date:
                paid_clauses.append("date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours')<=date(?)"); params.append(end_date)
                order_clauses.append("date(i.ngay_lap,'+7 hours')<=date(?)"); order_params.append(end_date)
        paid_filter=(' AND '+' AND '.join(paid_clauses)) if paid_clauses else ''
        order_filter=(' AND '+' AND '.join(order_clauses)) if order_clauses else ''
        # Revenue only counts a confirmed payment; shipping/order state alone is not proof of receipt.
        paid_pred="i.payment_status='Đã thanh toán'"
        shipped=conn.execute('SELECT COALESCE(SUM(i.tong_tien),0) FROM invoices i WHERE '+paid_pred+paid_filter,params).fetchone()[0]
        pending=conn.execute("SELECT COALESCE(SUM(i.tong_tien),0) FROM invoices i WHERE i.payment_mode!='simulation' AND i.trang_thai NOT IN ('Đã hủy','Yêu cầu hủy','Đã giao','Đã thanh toán') AND COALESCE(i.payment_status,'Chưa thanh toán')!='Đã thanh toán'"+order_filter,order_params).fetchone()[0]
        total=shipped+pending
        profit=conn.execute('SELECT COALESCE(SUM(d.net_total-d.so_luong*COALESCE(d.gia_nhap,p.gia_nhap,0)),0) FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd JOIN products p ON p.id=d.ma_sp WHERE '+paid_pred+paid_filter,params).fetchone()[0]
        unknown_cost=conn.execute('SELECT COUNT(*) FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd JOIN products p ON p.id=d.ma_sp WHERE '+paid_pred+paid_filter+' AND COALESCE(d.gia_nhap,p.gia_nhap,0)<=0',params).fetchone()[0]
        profit_complete=(unknown_cost==0)
        if year:
            daily=[dict(r) for r in conn.execute("SELECT strftime('%m/%Y',COALESCE(i.paid_at,i.ngay_lap),'+7 hours') label,COALESCE(SUM(i.tong_tien),0) val FROM invoices i WHERE "+paid_pred+paid_filter+" GROUP BY strftime('%Y-%m',COALESCE(i.paid_at,i.ngay_lap),'+7 hours') ORDER BY strftime('%Y-%m',COALESCE(i.paid_at,i.ngay_lap),'+7 hours')",params).fetchall()]
        else:
            daily=[dict(r) for r in conn.execute("SELECT date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours') label,COALESCE(SUM(i.tong_tien),0) val FROM invoices i WHERE "+paid_pred+paid_filter+" GROUP BY date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours') ORDER BY date(COALESCE(i.paid_at,i.ngay_lap),'+7 hours')",params).fetchall()]
        cat=[dict(r) for r in conn.execute("SELECT COALESCE(c.ten_loai,'Chưa phân loại') label,SUM(d.net_total) val FROM invoice_details d JOIN invoices i ON i.id=d.ma_hd JOIN products p ON p.id=d.ma_sp LEFT JOIN product_categories c ON c.id=p.loai_sp WHERE "+paid_pred+paid_filter+" GROUP BY c.id ORDER BY val DESC",params).fetchall()]
        monthly=[dict(r) for r in conn.execute("SELECT strftime('%m/%Y',COALESCE(paid_at,ngay_lap),'+7 hours') label,SUM(tong_tien) val FROM invoices WHERE payment_status='Đã thanh toán' GROUP BY strftime('%Y-%m',COALESCE(paid_at,ngay_lap),'+7 hours') ORDER BY strftime('%Y-%m',COALESCE(paid_at,ngay_lap),'+7 hours') DESC LIMIT 12").fetchall()][::-1]
        years=[r['y'] for r in conn.execute("SELECT DISTINCT strftime('%Y',COALESCE(paid_at,ngay_lap),'+7 hours') y FROM invoices WHERE payment_status='Đã thanh toán' ORDER BY y DESC") if r['y']]
        return total,shipped,pending,profit,profit_complete,daily,monthly,cat,years
    finally: conn.close()
