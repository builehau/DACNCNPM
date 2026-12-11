import sqlite3
import os

def fix_database():
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys='off';")
    conn.execute("ALTER TABLE invoices RENAME TO old_invoices;")
    conn.execute("""
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_hd TEXT NOT NULL UNIQUE,
            ngay_lap TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            ma_kh INTEGER NOT NULL,
            ma_gh INTEGER NOT NULL,
            tong_tien INTEGER NOT NULL,
            trang_thai TEXT NOT NULL, 
            phuong_thuc_tt TEXT NOT NULL,
            loai_hoa_don TEXT NOT NULL,
            ma_nv INTEGER NOT NULL,
            FOREIGN KEY (ma_kh) REFERENCES customers(id),
            FOREIGN KEY (ma_gh) REFERENCES carts(id),
            FOREIGN KEY (ma_nv) REFERENCES employees(id)
        );
    """)
    conn.execute("INSERT INTO invoices SELECT * FROM old_invoices;")
    conn.execute("DROP TABLE old_invoices;")
    conn.commit()
    conn.close()
    print("Mở khóa trạng thái bảng Invoices thành công!")

if __name__ == '__main__':
    fix_database()