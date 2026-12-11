import sqlite3
import os

def upgrade_database():
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    try:
        # Bảng quản lý kho theo từng Size
        conn.execute("""
            CREATE TABLE IF NOT EXISTS product_stock (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                size TEXT NOT NULL,
                so_luong INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)
        # Bảng quản lý 4 ảnh phụ
        conn.execute("""
            CREATE TABLE IF NOT EXISTS product_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                hinh_anh TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
        print("Cập nhật Database thành công! Đã thêm bảng Stock và Images.")
    except Exception as e:
        print("Lỗi:", e)
    finally:
        conn.close()

if __name__ == '__main__':
    upgrade_database()