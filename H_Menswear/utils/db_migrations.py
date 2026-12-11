"""Small idempotent SQLite migrations for existing H-Menswear databases."""
import os, sqlite3

def migrate_database():
    path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'database','store.db')
    os.makedirs(os.path.dirname(path),exist_ok=True)
    conn=sqlite3.connect(path,timeout=10)
    try:
        core=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='invoices'").fetchone()
        products=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='products'").fetchone()
        if not core and not products:
            schema=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'database','init_db.sql')
            with open(schema,encoding='utf-8') as f: conn.executescript(f.read())
            seed=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'database','seed_data.sql')
            if os.path.exists(seed):
                with open(seed,encoding='utf-8') as f: conn.executescript(f.read())
        conn.execute('PRAGMA foreign_keys=OFF')
        # Repair a legacy schema bug: invoice_details referenced a non-existent old_invoices table.
        detail_fks={r[2] for r in conn.execute('PRAGMA foreign_key_list(invoice_details)')}
        if 'old_invoices' in detail_fks:
            conn.execute('DROP TABLE IF EXISTS invoice_details_migration')
            conn.execute('CREATE TABLE invoice_details_migration(id INTEGER PRIMARY KEY AUTOINCREMENT,ma_hd INTEGER NOT NULL,ma_sp INTEGER NOT NULL,so_luong INTEGER NOT NULL,gia_ban INTEGER NOT NULL,size TEXT NOT NULL,FOREIGN KEY(ma_hd) REFERENCES invoices(id),FOREIGN KEY(ma_sp) REFERENCES products(id))')
            conn.execute('INSERT INTO invoice_details_migration(id,ma_hd,ma_sp,so_luong,gia_ban,size) SELECT id,ma_hd,ma_sp,so_luong,gia_ban,size FROM invoice_details')
            conn.execute('DROP TABLE invoice_details')
            conn.execute('ALTER TABLE invoice_details_migration RENAME TO invoice_details')
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('''CREATE TABLE IF NOT EXISTS product_stock(id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER NOT NULL,size TEXT NOT NULL,so_luong INTEGER NOT NULL DEFAULT 0,UNIQUE(product_id,size),FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS product_images(id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER NOT NULL,hinh_anh TEXT NOT NULL,FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS product_behavior(id INTEGER PRIMARY KEY AUTOINCREMENT,visitor_key TEXT NOT NULL,customer_id INTEGER,product_id INTEGER NOT NULL,viewed_seconds INTEGER DEFAULT 0,viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_behavior_customer_product ON product_behavior(customer_id,product_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_behavior_visitor_product ON product_behavior(visitor_key,product_id)')
        conn.execute('''CREATE TABLE IF NOT EXISTS search_behavior(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visitor_key TEXT NOT NULL,
            customer_id INTEGER,
            search_term TEXT NOT NULL DEFAULT '',
            category_id INTEGER,
            brand_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_search_customer_created ON search_behavior(customer_id,created_at)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_search_visitor_created ON search_behavior(visitor_key,created_at)')
        # Older catalog records often have a single size on products.size but no size-level stock row.
        conn.execute("INSERT INTO product_stock(product_id,size,so_luong) SELECT p.id,COALESCE(NULLIF(TRIM(p.size),''),'Free Size'),MAX(COALESCE(p.so_luong,0)) FROM products p WHERE NOT EXISTS(SELECT 1 FROM product_stock ps WHERE ps.product_id=p.id) GROUP BY p.id")
        detail_cols={r[1] for r in conn.execute('PRAGMA table_info(invoice_details)')}
        if 'gia_nhap' not in detail_cols:
            conn.execute('ALTER TABLE invoice_details ADD COLUMN gia_nhap INTEGER NOT NULL DEFAULT 0')
            # Historical purchase cost is unknown. Keep it at zero so profit
            # reports mark legacy periods as incomplete instead of inventing a cost.
        if 'discount_amount' not in detail_cols: conn.execute('ALTER TABLE invoice_details ADD COLUMN discount_amount INTEGER NOT NULL DEFAULT 0')
        if 'net_total' not in detail_cols: conn.execute('ALTER TABLE invoice_details ADD COLUMN net_total INTEGER NOT NULL DEFAULT 0')
        conn.execute('UPDATE invoice_details SET net_total=MAX(0,so_luong*gia_ban-discount_amount) WHERE net_total=0')
        # Merge any duplicate size-stock rows before enforcing one row per product/size.
        duplicates=conn.execute('SELECT product_id,size,SUM(so_luong) qty,MIN(id) keep_id FROM product_stock GROUP BY product_id,size HAVING COUNT(*)>1').fetchall()
        for d in duplicates:
            conn.execute('UPDATE product_stock SET so_luong=? WHERE id=?',(d[2],d[3]))
            conn.execute('DELETE FROM product_stock WHERE product_id=? AND size=? AND id<>?',(d[0],d[1],d[3]))
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS ux_product_stock_size ON product_stock(product_id,size)')
        # Older releases seeded a placeholder size in product_stock for some
        # single-size products. The legacy products.size value is the only
        # authoritative size in that case. Leave genuine multi-size stock intact.
        conn.execute('''
            UPDATE product_stock
            SET size=(SELECT UPPER(TRIM(p.size)) FROM products p WHERE p.id=product_stock.product_id)
            WHERE (SELECT COUNT(*) FROM product_stock ps WHERE ps.product_id=product_stock.product_id)=1
              AND EXISTS(
                  SELECT 1 FROM products p
                  WHERE p.id=product_stock.product_id AND TRIM(COALESCE(p.size,''))!=''
                    AND UPPER(TRIM(p.size))!=product_stock.size
              )
        ''')
        conn.execute('''
            UPDATE products
            SET so_luong=(SELECT COALESCE(SUM(ps.so_luong),0) FROM product_stock ps WHERE ps.product_id=products.id)
        ''')
        invoice_cols={r[1] for r in conn.execute('PRAGMA table_info(invoices)')}
        if 'payment_status' not in invoice_cols: conn.execute("ALTER TABLE invoices ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'Chưa thanh toán'")
        if 'payment_mode' not in invoice_cols: conn.execute("ALTER TABLE invoices ADD COLUMN payment_mode TEXT NOT NULL DEFAULT 'real'")
        if 'trang_thai_truoc_huy' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN trang_thai_truoc_huy TEXT')
        if 'paid_at' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN paid_at TIMESTAMP')
        if 'subtotal' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN subtotal INTEGER NOT NULL DEFAULT 0')
        if 'discount_amount' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN discount_amount INTEGER NOT NULL DEFAULT 0')
        if 'voucher_id' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN voucher_id INTEGER')
        if 'shipping_name' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_name TEXT')
        if 'shipping_phone' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_phone TEXT')
        if 'shipping_address' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_address TEXT')
        if 'shipping_region' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_region TEXT')
        if 'shipping_eta_min' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_eta_min INTEGER')
        if 'shipping_eta_max' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN shipping_eta_max INTEGER')
        if 'deposit_amount' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN deposit_amount INTEGER NOT NULL DEFAULT 0')
        if 'deposit_paid_amount' not in invoice_cols: conn.execute('ALTER TABLE invoices ADD COLUMN deposit_paid_amount INTEGER NOT NULL DEFAULT 0')
        conn.execute('UPDATE invoices SET subtotal=tong_tien WHERE subtotal=0 AND COALESCE(discount_amount,0)=0')
        conn.execute("UPDATE invoices SET paid_at=ngay_lap WHERE paid_at IS NULL AND (payment_status='Đã thanh toán' OR trang_thai IN ('Đã thanh toán','Đã giao'))")
        conn.execute("UPDATE invoices SET payment_status='Đã thanh toán' WHERE trang_thai='Đã thanh toán' AND payment_status='Chưa thanh toán'")
        conn.execute("UPDATE invoices SET payment_status='Đã thanh toán' WHERE trang_thai='Đã giao' AND payment_status='Chưa thanh toán'")
        cols={r[1] for r in conn.execute('PRAGMA table_info(products)')}
        if 'trang_thai' not in cols: conn.execute("ALTER TABLE products ADD COLUMN trang_thai TEXT DEFAULT 'Đang bán'")
        if 'gia_nhap' not in cols: conn.execute('ALTER TABLE products ADD COLUMN gia_nhap INTEGER DEFAULT 0')
        conn.execute('''CREATE TABLE IF NOT EXISTS payment_attempts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            gateway_ref TEXT NOT NULL UNIQUE,
            amount INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            transaction_no TEXT,
            response_code TEXT,
            transaction_status TEXT,
            response_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(invoice_id) REFERENCES invoices(id)
        )''')
        attempt_cols={r[1] for r in conn.execute('PRAGMA table_info(payment_attempts)')}
        if 'provider' not in attempt_cols: conn.execute("ALTER TABLE payment_attempts ADD COLUMN provider TEXT NOT NULL DEFAULT 'vnpay'")
        if 'purpose' not in attempt_cols: conn.execute("ALTER TABLE payment_attempts ADD COLUMN purpose TEXT NOT NULL DEFAULT 'full'")
        if 'provider_txn_id' not in attempt_cols: conn.execute('ALTER TABLE payment_attempts ADD COLUMN provider_txn_id TEXT')
        if 'received_amount' not in attempt_cols: conn.execute('ALTER TABLE payment_attempts ADD COLUMN received_amount INTEGER')
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS ux_payment_provider_txn ON payment_attempts(provider,provider_txn_id) WHERE provider_txn_id IS NOT NULL')
        conn.execute('''CREATE TABLE IF NOT EXISTS loyalty_transactions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            invoice_id INTEGER NOT NULL,
            points INTEGER NOT NULL,
            paid_amount INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(invoice_id,reason),
            FOREIGN KEY(customer_id) REFERENCES customers(id),
            FOREIGN KEY(invoice_id) REFERENCES invoices(id)
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS sepay_webhook_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL UNIQUE,
            payment_code TEXT,
            amount INTEGER NOT NULL DEFAULT 0,
            payload TEXT NOT NULL,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS stylist_conversations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_type TEXT NOT NULL,
            owner_key TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            products_json TEXT NOT NULL DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_stylist_conversation_owner ON stylist_conversations(owner_type,owner_key,created_at)')
        conn.execute('''CREATE TABLE IF NOT EXISTS stylist_demand_signals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            signal_key TEXT NOT NULL UNIQUE,
            signal_label TEXT NOT NULL,
            intent TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS employee_page_permissions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            page_key TEXT NOT NULL,
            granted_by INTEGER NOT NULL,
            starts_at TIMESTAMP NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            revoked_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            FOREIGN KEY(granted_by) REFERENCES employees(id)
        )''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_employee_page_permissions_active ON employee_page_permissions(employee_id,page_key,expires_at,revoked_at)')
        conn.execute('''CREATE TABLE IF NOT EXISTS feedbacks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            ten_kh TEXT NOT NULL,
            email TEXT NOT NULL,
            chu_de TEXT NOT NULL,
            noi_dung TEXT NOT NULL,
            ngay_gui TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            trang_thai TEXT DEFAULT 'Chờ xử lý'
        )''')
        feedback_cols={r[1] for r in conn.execute('PRAGMA table_info(feedbacks)')}
        if 'customer_id' not in feedback_cols: conn.execute('ALTER TABLE feedbacks ADD COLUMN customer_id INTEGER')
        if 'admin_reply' not in feedback_cols: conn.execute('ALTER TABLE feedbacks ADD COLUMN admin_reply TEXT')
        customer_cols={r[1] for r in conn.execute('PRAGMA table_info(customers)')}
        if 'diem_tich_luy' not in customer_cols: conn.execute('ALTER TABLE customers ADD COLUMN diem_tich_luy INTEGER NOT NULL DEFAULT 0')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_payment_attempt_invoice ON payment_attempts(invoice_id,created_at)')
        conn.commit()
    finally: conn.close()
