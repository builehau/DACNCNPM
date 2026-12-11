import sqlite3
import os

def get_db_connection():
    # 1. Lấy đường dẫn của thư mục gốc project (thư mục chứa app.py)
    # __file__ là đường dẫn của file db.py hiện tại
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 2. Tạo đường dẫn tuyệt đối tới file store.db
    db_path = os.path.join(base_dir, 'database', 'store.db')
    
    # 3. Kết nối database
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row 
    return conn