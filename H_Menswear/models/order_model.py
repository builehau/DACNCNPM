import os, sqlite3

def get_db_connection():
    db_path=os.path.join(os.path.dirname(os.path.dirname(__file__)),'database','store.db')
    conn=sqlite3.connect(db_path,timeout=10); conn.row_factory=sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON'); return conn

def get_user_orders(customer_id):
    conn=get_db_connection()
    try:
        invoices=conn.execute('SELECT * FROM invoices WHERE ma_kh=? ORDER BY ngay_lap DESC',(customer_id,)).fetchall(); orders=[]
        for inv in invoices:
            d=dict(inv)
            d['payment_attempt_exists']=bool(conn.execute("SELECT 1 FROM payment_attempts WHERE invoice_id=? AND provider='simulation' LIMIT 1",(inv['id'],)).fetchone())
            d['items']=[dict(x) for x in conn.execute('SELECT d.*,p.ten_sp,p.hinh_anh,p.mau_sac FROM invoice_details d JOIN products p ON d.ma_sp=p.id WHERE d.ma_hd=?',(inv['id'],)).fetchall()]
            orders.append(d)
        return orders
    finally: conn.close()

def _restore_inventory(conn, order_id):
    # Called only when the order first transitions to cancelled, inside the same transaction.
    items=conn.execute('SELECT ma_sp,size,so_luong FROM invoice_details WHERE ma_hd=?',(order_id,)).fetchall()
    for item in items:
        conn.execute('''
            INSERT INTO product_stock(product_id,size,so_luong) VALUES(?,?,?)
            ON CONFLICT(product_id,size) DO UPDATE SET so_luong=product_stock.so_luong+excluded.so_luong
        ''',(item['ma_sp'],item['size'],item['so_luong']))
        conn.execute('UPDATE products SET so_luong=(SELECT COALESCE(SUM(so_luong),0) FROM product_stock WHERE product_id=?) WHERE id=?',(item['ma_sp'],item['ma_sp']))

def _notify(conn, customer_id, title, content):
    conn.execute('''CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',(customer_id,title,content))

def cancel_order(order_id, customer_id):
    conn=get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        order=conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',(order_id,customer_id)).fetchone()
        if not order: return False,'Không tìm thấy đơn hàng.'
        if order['payment_status'] in ('Đã thanh toán','Đã thanh toán mô phỏng'):
            conn.rollback(); return False,'Đơn hàng đã hoàn tất thanh toán. Vui lòng liên hệ cửa hàng nếu cần hỗ trợ.'
        if order['trang_thai']=='Đã hủy': return False,'Đơn hàng đã được hủy trước đó.'
        if order['trang_thai']=='Yêu cầu hủy': return False,'Đơn hàng đang chờ duyệt yêu cầu hủy.'
        if order['trang_thai'] in ('Đã đóng gói','Đang giao'):
            conn.rollback(); return False,'Đơn hàng đã được đóng gói hoặc đang giao nên không thể gửi yêu cầu hủy.'
        if order['trang_thai'] in ('Đã giao','Đã thanh toán'):
            conn.rollback(); return False,'Đơn hàng đã hoàn tất. Vui lòng liên hệ cửa hàng để được hỗ trợ.'
        if int(order['deposit_paid_amount'] or 0) > 0:
            conn.execute('UPDATE invoices SET trang_thai_truoc_huy=? WHERE id=?',
                         (order['trang_thai'], order_id))
            conn.execute("UPDATE invoices SET trang_thai='Yêu cầu hủy' WHERE id=?", (order_id,))
            _notify(conn,customer_id,'Yêu cầu hủy đơn',
                    f"Đơn {order['ma_hd']} đã có tiền cọc {int(order['deposit_paid_amount']):,}đ. Cửa hàng cần duyệt việc hủy và đối soát/hoàn cọc.")
            conn.commit(); return True,'Đã gửi yêu cầu hủy. Cửa hàng sẽ duyệt đơn và xử lý khoản cọc.'
        status='Đã hủy'; _restore_inventory(conn,order_id)
        if order['voucher_id']:
            conn.execute('UPDATE vouchers SET so_luong=so_luong+1 WHERE id=?',(order['voucher_id'],))
        conn.execute('UPDATE invoices SET trang_thai=? WHERE id=?',(status,order_id))
        _notify(conn,customer_id,'Cập nhật đơn hàng',f'Đơn hàng {order["ma_hd"]}: {status}.')
        conn.commit(); return True,('Đã gửi yêu cầu hủy. Cửa hàng sẽ xác nhận.' if status=='Yêu cầu hủy' else 'Đã hủy đơn và hoàn tồn kho.')
    except Exception as e:
        conn.rollback(); print('Lỗi hủy đơn:',e); return False,'Không thể hủy đơn lúc này.'
    finally: conn.close()
