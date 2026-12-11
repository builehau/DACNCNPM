"""Lookup helpers for short lived, page scoped employee access."""
import os
import sqlite3


PAGE_PATHS = {
    'dashboard': ('/admin/dashboard', '/admin'),
    'orders': ('/admin/orders', '/admin/order'),
    'products': ('/admin/products', '/admin/api/product'),
    'customers': ('/admin/customers', '/admin/api/customer'),
    'manufacturers': ('/admin/manufacturers', '/admin/api/manufacturer'),
    'demand': ('/admin/demand', '/admin/api/stylist'),
    'reports': ('/admin/reports', '/admin/api/feedback'),
    'revenue': ('/admin/revenue',),
    'vouchers': ('/admin/vouchers', '/admin/api/voucher'),
    'audit': ('/admin/audit-logs',),
}


def page_key_for_path(path):
    for key, prefixes in PAGE_PATHS.items():
        if any(path == prefix or path.startswith(prefix + '/') for prefix in prefixes):
            return key
    return None


def has_active_page_grant(employee_id, page_key):
    if not employee_id or page_key not in PAGE_PATHS:
        return False
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=5)
    try:
        row = conn.execute('''
            SELECT 1 FROM employee_page_permissions
            WHERE employee_id=? AND page_key=? AND revoked_at IS NULL
              AND starts_at<=CURRENT_TIMESTAMP AND expires_at>CURRENT_TIMESTAMP
            LIMIT 1
        ''', (employee_id, page_key)).fetchone()
        return bool(row)
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def active_page_grants(employee_id):
    if not employee_id:
        return []
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database', 'store.db')
    conn = sqlite3.connect(db_path, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute('''
            SELECT page_key,starts_at,expires_at FROM employee_page_permissions
            WHERE employee_id=? AND revoked_at IS NULL AND starts_at<=CURRENT_TIMESTAMP AND expires_at>CURRENT_TIMESTAMP
            ORDER BY expires_at
        ''', (employee_id,)).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error:
        return []
    finally:
        conn.close()
