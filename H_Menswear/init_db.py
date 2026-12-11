"""Initialize the full schema only when needed; never delete store data."""
import os, sqlite3
from utils.db_migrations import migrate_database

def init_database():
    base_dir=os.path.abspath(os.path.dirname(__file__))
    db_path=os.path.join(base_dir,'database','store.db')
    os.makedirs(os.path.dirname(db_path),exist_ok=True)
    conn=sqlite3.connect(db_path)
    try:
        has_core=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='invoices'").fetchone()
        if not has_core:
            schema=os.path.join(base_dir,'database','init_db.sql')
            with open(schema,encoding='utf-8') as f: conn.executescript(f.read())
            seed=os.path.join(base_dir,'database','seed_data.sql')
            if os.path.exists(seed):
                with open(seed,encoding='utf-8') as f: conn.executescript(f.read())
            conn.commit()
    finally: conn.close()
    migrate_database()
    print('Đã kiểm tra/cập nhật cấu trúc CSDL. Dữ liệu hiện có được giữ nguyên.')

if __name__=='__main__': init_database()
