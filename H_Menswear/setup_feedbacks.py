import sqlite3
import os

def setup_feedbacks():
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedbacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ten_kh TEXT NOT NULL,
                email TEXT NOT NULL,
                chu_de TEXT NOT NULL,
                noi_dung TEXT NOT NULL,
                ngay_gui TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                trang_thai TEXT DEFAULT 'Chờ xử lý'
            )
        """)
        conn.commit()
        print("Tạo bảng feedbacks thành công!")
    except Exception as e:
        print("Lỗi:", e)
    finally:
        conn.close()

if __name__ == '__main__':
    setup_feedbacks()