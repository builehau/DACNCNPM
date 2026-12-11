import os, sqlite3, threading
from models.loyalty_model import award_purchase_points
from utils.smart_helpers import log_action, send_order_email

def get_db_connection():
    db_path=os.path.join(os.path.dirname(os.path.dirname(__file__)),'database','store.db')
    conn=sqlite3.connect(db_path,timeout=10); conn.row_factory=sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON'); return conn

def get_filtered_orders(search='',status='',start_date='',end_date='',month='',year=''):
    conn=get_db_connection()
    try:
        q='SELECT i.*,c.ten_kh,c.sdt FROM invoices i JOIN customers c ON i.ma_kh=c.id WHERE 1=1'; p=[]
        if search: q+=' AND (i.ma_hd LIKE ? OR c.ten_kh LIKE ? OR c.sdt LIKE ?)'; p += [f'%{search}%']*3
        if status: q+=' AND i.trang_thai=?'; p.append(status)
        if start_date: q+=" AND date(i.ngay_lap,'+7 hours')>=date(?)"; p.append(start_date)
        if end_date: q+=" AND date(i.ngay_lap,'+7 hours')<=date(?)"; p.append(end_date)
        if month: q+=" AND strftime('%m',i.ngay_lap,'+7 hours')=?"; p.append(f'{int(month):02d}')
        if year: q+=" AND strftime('%Y',i.ngay_lap,'+7 hours')=?"; p.append(str(year))
        orders=[dict(r) for r in conn.execute(q+' ORDER BY i.ngay_lap DESC,i.id DESC',p).fetchall()]
        years=[r['y'] for r in conn.execute("SELECT DISTINCT strftime('%Y',ngay_lap,'+7 hours') y FROM invoices WHERE ngay_lap IS NOT NULL ORDER BY y DESC") if r['y']]
        return orders,years
    finally: conn.close()

def get_order_by_id(order_id):
    conn=get_db_connection()
    try:
        r=conn.execute('SELECT i.*,c.ten_kh,c.sdt,c.dia_chi dia_chi_kh,c.email FROM invoices i JOIN customers c ON i.ma_kh=c.id WHERE i.id=?',(order_id,)).fetchone()
        if not r:return None
        order=dict(r); order['cancel_history_count']=conn.execute("SELECT COUNT(*) FROM invoices WHERE ma_kh=? AND trang_thai='Đã hủy'",(order['ma_kh'],)).fetchone()[0]; order['is_fraud_warning']=order['cancel_history_count']>=2
        order['items']=[dict(x) for x in conn.execute('SELECT d.*,p.ten_sp,p.hinh_anh,p.ma_sp FROM invoice_details d JOIN products p ON d.ma_sp=p.id WHERE d.ma_hd=?',(order_id,)).fetchall()]
        return order
    finally: conn.close()

def _restore_inventory(conn, order_id):
    for item in conn.execute('SELECT ma_sp,size,so_luong FROM invoice_details WHERE ma_hd=?',(order_id,)).fetchall():
        conn.execute('''
            INSERT INTO product_stock(product_id,size,so_luong) VALUES(?,?,?)
            ON CONFLICT(product_id,size) DO UPDATE SET so_luong=product_stock.so_luong+excluded.so_luong
        ''',(item['ma_sp'],item['size'],item['so_luong']))
        conn.execute('UPDATE products SET so_luong=(SELECT COALESCE(SUM(so_luong),0) FROM product_stock WHERE product_id=?) WHERE id=?',(item['ma_sp'],item['ma_sp']))

def update_order_status(order_id,new_status,emp_id=1):
    allowed={'Chờ thanh toán','Đã xác nhận','Đã đóng gói','Đang giao','Đã giao','Đã hủy','Yêu cầu hủy'}
    if new_status not in allowed:return False
    conn=get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        old=conn.execute('SELECT i.*,c.ten_kh,c.email FROM invoices i JOIN customers c ON c.id=i.ma_kh WHERE i.id=?',(order_id,)).fetchone()
        if not old:return False
        old_status=old['trang_thai']
        if old_status=='Yêu cầu hủy' and new_status=='Đã xác nhận':
            previous=old['trang_thai_truoc_huy'] if 'trang_thai_truoc_huy' in old.keys() else None
            new_status=previous or 'Đã xác nhận'
        if old_status==new_status: conn.rollback(); return False
        if old_status=='Đã hủy' or old_status in ('Đã giao','Đã thanh toán'):
            conn.rollback(); return False
        fully_paid = (old['payment_status']=='Đã thanh toán' or
                      (old['payment_mode']=='simulation' and old['payment_status']=='Đã thanh toán mô phỏng'))
        if old['phuong_thuc_tt']=='Chuyển khoản' and not fully_paid and new_status not in ('Đã hủy','Yêu cầu hủy'):
            conn.rollback(); return False
        if (old['phuong_thuc_tt']=='COD' and int(old['deposit_amount'] or 0)>0
                and int(old['deposit_paid_amount'] or 0)<int(old['deposit_amount'])
                and new_status not in ('Đã hủy','Yêu cầu hủy')):
            conn.rollback(); return False
        if new_status=='Đã giao' and old['phuong_thuc_tt']=='Chuyển khoản' and not fully_paid:
            conn.rollback(); return False
        allowed_next={
            'Chờ thanh toán':{'Đã xác nhận','Đã hủy','Yêu cầu hủy'},
            'Đã xác nhận':{'Đã đóng gói','Đã hủy','Yêu cầu hủy'},
            'Đang xử lý':{'Đã xác nhận','Đã đóng gói','Đã hủy','Yêu cầu hủy'},
            'Đã đóng gói':{'Đang giao','Đã hủy','Yêu cầu hủy'},
            'Đang giao':{'Đã giao','Đã hủy','Yêu cầu hủy'},
            'Yêu cầu hủy':{'Đã hủy','Đã xác nhận','Đã đóng gói','Đang giao'},
        }
        if new_status not in allowed_next.get(old_status,set()):
            conn.rollback(); return False
        if new_status=='Đã hủy':
            _restore_inventory(conn,order_id)
            if old['voucher_id']:
                conn.execute('UPDATE vouchers SET so_luong=so_luong+1 WHERE id=?',(old['voucher_id'],))
            if fully_paid or int(old['deposit_paid_amount'] or 0) > 0:
                refund_status = 'Đã hủy mô phỏng' if old['payment_mode']=='simulation' else 'Chờ hoàn tiền'
                conn.execute('UPDATE invoices SET payment_status=? WHERE id=?',(refund_status,order_id))
        if new_status=='Đã giao' and old['phuong_thuc_tt']=='COD':
            final_payment_status = 'Đã thanh toán mô phỏng' if old['payment_mode']=='simulation' else 'Đã thanh toán'
            conn.execute('UPDATE invoices SET trang_thai=?,payment_status=?,paid_at=COALESCE(paid_at,CURRENT_TIMESTAMP) WHERE id=?',
                         (new_status,final_payment_status,order_id))
            if old['payment_mode'] != 'simulation':
                award_purchase_points(conn, order_id)
        else:
            conn.execute('UPDATE invoices SET trang_thai=? WHERE id=?',(new_status,order_id))
        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        customer_message = ('Shop xin lỗi, vì lý do bất khả kháng nên shop buộc phải hủy đơn của bạn, vui lòng liên hệ với admin để được hoàn tiền và nhận ưu đãi bù đắp cho đơn sau nhé.'
                            if new_status=='Đã hủy' else
                            f'Đơn hàng {old["ma_hd"]} đã chuyển từ "{old_status}" sang "{new_status}".')
        notification_title = 'Shop xin lỗi, đơn hàng đã bị hủy' if new_status=='Đã hủy' else 'Tiến trình đơn hàng'
        conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                     (old['ma_kh'],notification_title,customer_message))
        log_details=f'Đơn {old["ma_hd"]}: {old_status} → {new_status}'
        if new_status=='Đã hủy' and (fully_paid or int(old['deposit_paid_amount'] or 0)>0) and old['payment_mode']!='simulation':
            log_details += ' · cần đối soát và hoàn tiền'
        log_action(conn,emp_id,'Cập nhật Đơn hàng',log_details)
        conn.commit()
        if old['email']:
            threading.Thread(target=send_order_email,args=(old['email'],old['ten_kh'],old['ma_hd'],new_status,customer_message),daemon=True).start()
        return True
    except Exception as e:
        conn.rollback(); print('Lỗi update order:',e); return False
    finally: conn.close()
