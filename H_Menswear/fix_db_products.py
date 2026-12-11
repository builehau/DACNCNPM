import sqlite3
import os

def fix_products_table():
    # Đảm bảo trỏ đúng vào thư mục database
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("ALTER TABLE products ADD COLUMN trang_thai TEXT DEFAULT 'Đang bán';")
        conn.commit()
        print("Đã thêm cột 'trang_thai' vào bảng products thành công!")
    except sqlite3.OperationalError as e:
        print("Cột đã tồn tại hoặc có lỗi:", e)
    finally:
        conn.close()

if __name__ == '__main__':
    fix_products_table()