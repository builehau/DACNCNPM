"""Private chat history storage and non identifying demand aggregates."""
import json

from models.stylist_model import get_db_connection


INTENT_LABELS = {
    'best_selling': 'Sản phẩm bán chạy',
    'most_liked': 'Sản phẩm được yêu thích',
    'most_searched': 'Sản phẩm được tìm kiếm',
    'least_popular': 'Sản phẩm ít được quan tâm',
    'newest': 'Sản phẩm mới',
    'restock': 'Nhu cầu nhập hàng',
    'outfit': 'Tư vấn phối đồ',
    'workwear': 'Trang phục đi làm',
    'winter': 'Trang phục mùa lạnh',
    'size': 'Tư vấn kích thước',
    'catalog': 'Tìm sản phẩm',
}


def save_turn(owner_type, owner_key, role, content, products=None):
    content = str(content or '').strip()[:4000]
    if role not in ('user', 'assistant') or not content:
        return
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO stylist_conversations(owner_type,owner_key,role,content,products_json)
            VALUES(?,?,?,?,?)
        ''', (owner_type, str(owner_key), role, content,
              json.dumps(products or [], ensure_ascii=False, separators=(',', ':'))))
        conn.commit()
        # Keep a bounded private history per account/session.
        conn.execute('''
            DELETE FROM stylist_conversations WHERE owner_type=? AND owner_key=? AND id NOT IN (
                SELECT id FROM stylist_conversations WHERE owner_type=? AND owner_key=? ORDER BY id DESC LIMIT 160
            )
        ''', (owner_type, str(owner_key), owner_type, str(owner_key)))
        conn.commit()
    finally:
        conn.close()


def get_history(owner_type, owner_key, limit=100):
    conn = get_db_connection()
    try:
        rows = conn.execute('''
            SELECT role,content,products_json,created_at FROM stylist_conversations
            WHERE owner_type=? AND owner_key=? ORDER BY id DESC LIMIT ?
        ''', (owner_type, str(owner_key), max(1, min(int(limit), 160)))).fetchall()
        result = []
        for row in reversed(rows):
            item = dict(row)
            try: item['products'] = json.loads(item.pop('products_json') or '[]')
            except (TypeError, ValueError): item['products'] = []
            result.append(item)
        return result
    finally:
        conn.close()


def clear_history(owner_type, owner_key):
    conn = get_db_connection()
    try:
        conn.execute('DELETE FROM stylist_conversations WHERE owner_type=? AND owner_key=?',
                     (owner_type, str(owner_key)))
        conn.commit()
    finally:
        conn.close()


def record_demand_signal(message, intent):
    """Store only an intent and a catalog topic, never the customer's full text."""
    conn = get_db_connection()
    try:
        lowered = str(message or '').casefold()
        topic = None
        for row in conn.execute('SELECT ten_nsx FROM manufacturers').fetchall():
            name = str(row['ten_nsx'] or '').strip()
            if name and name.casefold() in lowered:
                topic = name
                break
        if not topic:
            for row in conn.execute('SELECT ten_loai FROM product_categories').fetchall():
                name = str(row['ten_loai'] or '').strip()
                if name and name.casefold() in lowered:
                    topic = name
                    break
        if not topic:
            topic = INTENT_LABELS.get(intent, INTENT_LABELS['catalog'])
        label = f'{topic} · {INTENT_LABELS.get(intent, intent)}' if topic != INTENT_LABELS.get(intent) else topic
        key = f'{intent}:{topic.casefold()}'
        conn.execute('''
            INSERT INTO stylist_demand_signals(signal_key,signal_label,intent,count,updated_at)
            VALUES(?,?,?,1,CURRENT_TIMESTAMP)
            ON CONFLICT(signal_key) DO UPDATE SET count=count+1,updated_at=CURRENT_TIMESTAMP
        ''', (key, label, intent))
        conn.commit()
    finally:
        conn.close()
