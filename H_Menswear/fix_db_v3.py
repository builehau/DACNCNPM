import sqlite3
import os

def upgrade_database():
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    try:
        # 1. Bảng quản lý kho theo Size
        conn.execute("""
            CREATE TABLE IF NOT EXISTS product_stock (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                size TEXT NOT NULL,
                so_luong INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)
        
        # 2. Bảng quản lý danh sách ảnh phụ
        conn.execute("""
            CREATE TABLE IF NOT EXISTS product_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                hinh_anh TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
        print("Đã nâng cấp bảng Stock và Images thành công!")
    except Exception as e:
        print("Lỗi:", e)
    finally:
        conn.close()

if __name__ == '__main__':
    upgrade_database()