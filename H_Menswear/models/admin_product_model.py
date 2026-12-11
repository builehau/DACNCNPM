import sqlite3
import os
import math
from utils.smart_helpers import generate_barcode
from utils.smart_helpers import generate_barcode, log_action
def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_products(search='', category_id=None, brand_id=None, status=None, page=1, limit=10):
    conn = get_db_connection()
    try:
        count_query = "SELECT COUNT(*) FROM products p WHERE (p.ten_sp LIKE ? OR p.ma_sp LIKE ? OR p.ma_vach LIKE ?)"
        params_count = [f'%{search}%', f'%{search}%', f'%{search}%']
        
        if category_id:
            count_query += " AND p.loai_sp = ?"
            params_count.append(category_id)
        if brand_id:
            count_query += " AND p.ma_nsx = ?"
            params_count.append(brand_id)
        if status:
            count_query += " AND p.trang_thai = ?"
            params_count.append(status)
            
        total_records = conn.execute(count_query, params_count).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        query = """
            SELECT p.*, c.ten_loai, m.ten_nsx 
            FROM products p
            LEFT JOIN product_categories c ON p.loai_sp = c.id
            LEFT JOIN manufacturers m ON p.ma_nsx = m.id
            WHERE (p.ten_sp LIKE ? OR p.ma_sp LIKE ? OR p.ma_vach LIKE ?)
        """
        params = [f'%{search}%', f'%{search}%', f'%{search}%']
        
        if category_id:
            query += " AND p.loai_sp = ?"
            params.append(category_id)
        if brand_id:
            query += " AND p.ma_nsx = ?"
            params.append(brand_id)
        if status:
            query += " AND p.trang_thai = ?"
            params.append(status)
            
        offset = (page - 1) * limit
        query += " ORDER BY p.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        products = [dict(row) for row in conn.execute(query, params).fetchall()]
        
        for p in products:
            sizes = conn.execute("SELECT size, so_luong FROM product_stock WHERE product_id=?", (p['id'],)).fetchall()
            p['size_list'] = [dict(s) for s in sizes]
            p['so_luong'] = sum([s['so_luong'] for s in p['size_list']])
            
            imgs = conn.execute("SELECT hinh_anh FROM product_images WHERE product_id=?", (p['id'],)).fetchall()
            p['images_list'] = [dict(i) for i in imgs]

        return products, total_pages
    finally:
        conn.close()

def get_stock_alerts():
    conn = get_db_connection()
    try:
        low_query = "SELECT p.ma_sp, p.ten_sp, p.hinh_anh, p.so_luong, c.ten_loai FROM products p LEFT JOIN product_categories c ON p.loai_sp = c.id WHERE p.so_luong < 10 AND p.trang_thai = 'Đang bán'"
        low_stock = [dict(row) for row in conn.execute(low_query).fetchall()]

        high_query = "SELECT p.ma_sp, p.ten_sp, p.hinh_anh, p.so_luong, c.ten_loai FROM products p LEFT JOIN product_categories c ON p.loai_sp = c.id WHERE p.so_luong > 100 AND p.trang_thai = 'Đang bán'"
        high_stock = [dict(row) for row in conn.execute(high_query).fetchall()]
        return low_stock, high_stock
    finally:
        conn.close()

def get_categories_and_brands():
    conn = get_db_connection()
    cates = [dict(r) for r in conn.execute("SELECT * FROM product_categories").fetchall()]
    brands = [dict(r) for r in conn.execute("SELECT * FROM manufacturers").fetchall()]
    conn.close()
    return cates, brands

def toggle_product_status(product_id):
    conn = get_db_connection()
    try:
        sp = conn.execute("SELECT trang_thai FROM products WHERE id = ?", (product_id,)).fetchone()
        new_status = 'Ngừng kinh doanh' if sp['trang_thai'] == 'Đang bán' else 'Đang bán'
        conn.execute("UPDATE products SET trang_thai = ? WHERE id = ?", (new_status, product_id))
        log_action(conn, None, "Đổi trạng thái Sản phẩm", f"ID SP: {product_id} -> {new_status}")
        
        conn.commit()
        return True, "Cập nhật thành công"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

# TÍNH NĂNG MỚI: XÓA SẢN PHẨM AN TOÀN
def delete_product(product_id):
    conn = get_db_connection()
    try:
        # Kiểm tra xem sản phẩm đã có trong hóa đơn nào chưa
        check_invoice = conn.execute("SELECT id FROM invoice_details WHERE ma_sp = ?", (product_id,)).fetchone()
        if check_invoice:
            return False, "Thất bại: Sản phẩm này đã phát sinh giao dịch (có trong hóa đơn). Bạn chỉ có thể chuyển sang trạng thái 'Ngừng kinh doanh' để không làm sai lệch báo cáo doanh thu."
            
        # Nếu chưa bán được cái nào, cho phép xóa cứng
        conn.execute("DELETE FROM product_stock WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM product_images WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        
        # GHI NHẬT KÝ: XÓA CỨNG SP
        log_action(conn, None, "Xóa Cứng Sản phẩm", f"Đã xóa hoàn toàn ID SP: {product_id}")
        
        conn.commit()
        return True, "Xóa sản phẩm thành công!"
    except Exception as e:
        return False, f"Lỗi hệ thống: {str(e)}"
    finally:
        conn.close()

def save_product(data, product_id=None):
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        code = str(data.get('ma_sp') or '').strip()
        name = str(data.get('ten_sp') or '').strip()
        barcode_value = str(data.get('ma_vach') or '').strip() or code
        if not code or len(code) > 40 or len(name) < 2 or len(name) > 200:
            raise ValueError('Mã sản phẩm hoặc tên sản phẩm không hợp lệ.')
        try:
            price = int(data.get('gia_ban'))
            cost = int(data.get('gia_nhap', 0) or 0)
            category_id = int(data.get('loai_sp'))
            brand_id = int(data.get('ma_nsx'))
        except (TypeError, ValueError):
            raise ValueError('Giá bán, giá vốn, danh mục hoặc nhà sản xuất không hợp lệ.')
        if price <= 0 or cost < 0 or len(barcode_value) > 80:
            raise ValueError('Giá bán phải lớn hơn 0, giá vốn không được âm và mã vạch tối đa 80 ký tự.')
        if not conn.execute('SELECT 1 FROM product_categories WHERE id=?', (category_id,)).fetchone():
            raise ValueError('Danh mục sản phẩm không tồn tại.')
        if not conn.execute('SELECT 1 FROM manufacturers WHERE id=?', (brand_id,)).fetchone():
            raise ValueError('Nhà sản xuất không tồn tại.')

        sizes = data.get('sizes', [])
        if not isinstance(sizes, list) or not sizes:
            raise ValueError('Hãy thêm ít nhất một size và số lượng tồn kho.')
        cleaned_sizes = {}
        for size in sizes:
            size_name = str(size.get('name') or '').strip().upper()
            try:
                qty = int(size.get('qty'))
            except (TypeError, ValueError):
                raise ValueError('Số lượng tồn theo size phải là số nguyên.')
            if not size_name or len(size_name) > 20 or qty < 0:
                raise ValueError('Size hoặc số lượng tồn kho không hợp lệ.')
            if size_name in cleaned_sizes:
                raise ValueError(f'Size {size_name} bị lặp.')
            cleaned_sizes[size_name] = qty
        total_qty = sum(cleaned_sizes.values())
        images = data.get('sub_images', [])
        if not isinstance(images, list):
            raise ValueError('Danh sách ảnh phụ không hợp lệ.')

        try:
            real_product_id = int(product_id) if product_id else None
        except (TypeError, ValueError):
            raise ValueError('Mã sản phẩm cần sửa không hợp lệ.')
        if real_product_id:
            dup = conn.execute('''
                SELECT ma_sp,ten_sp,ma_vach FROM products
                WHERE (ma_sp=? OR ten_sp=? OR ma_vach=?) AND id!=?
            ''', (code, name, barcode_value, real_product_id)).fetchone()
        else:
            dup = conn.execute(
                'SELECT ma_sp,ten_sp,ma_vach FROM products WHERE ma_sp=? OR ten_sp=? OR ma_vach=?',
                (code, name, barcode_value),
            ).fetchone()
        if dup:
            raise ValueError('Mã sản phẩm, tên sản phẩm hoặc mã vạch đã được sử dụng.')

        generate_barcode(barcode_value)
        if real_product_id:
            old = conn.execute('SELECT gia_ban FROM products WHERE id=?', (real_product_id,)).fetchone()
            if not old:
                raise ValueError('Không tìm thấy sản phẩm cần cập nhật.')
            existing_sizes = {row['size']: int(row['so_luong']) for row in conn.execute(
                'SELECT size,so_luong FROM product_stock WHERE product_id=?', (real_product_id,)
            ).fetchall()}
            removed_with_stock = [size for size, qty in existing_sizes.items() if size not in cleaned_sizes and qty > 0]
            if removed_with_stock:
                raise ValueError('Không thể xóa size còn hàng: ' + ', '.join(removed_with_stock) + '. Hãy kiểm kê và điều chỉnh tồn trước.')
            conn.execute('''
                UPDATE products SET ma_sp=?,ten_sp=?,hinh_anh=?,loai_sp=?,mau_sac=?,size=?,gia_ban=?,gia_nhap=?,
                    so_luong=?,ma_nsx=?,ma_vach=?,mo_ta=? WHERE id=?
            ''', (code, name, data.get('hinh_anh', ''), category_id, data.get('mau_sac', ''),
                  next(iter(cleaned_sizes)) if len(cleaned_sizes) == 1 else '', price,
                  cost, total_qty, brand_id, barcode_value, data.get('mo_ta', ''), real_product_id))
            real_id = real_product_id
            if int(old['gia_ban']) != price:
                conn.execute('INSERT INTO price_history(ma_sp,gia_ban,ngay_cap_nhat) VALUES(?,?,CURRENT_TIMESTAMP)',
                             (real_id, price))
        else:
            cur = conn.execute('''
                INSERT INTO products(ma_sp,ten_sp,hinh_anh,loai_sp,mau_sac,size,gia_ban,gia_nhap,so_luong,ma_nsx,ma_vach,mo_ta,trang_thai)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'Đang bán')
            ''', (code, name, data.get('hinh_anh', ''), category_id, data.get('mau_sac', ''),
                  next(iter(cleaned_sizes)) if len(cleaned_sizes) == 1 else '', price,
                  cost, total_qty, brand_id, barcode_value, data.get('mo_ta', '')))
            real_id = cur.lastrowid
            conn.execute('INSERT INTO price_history(ma_sp,gia_ban,ngay_cap_nhat) VALUES(?,?,CURRENT_TIMESTAMP)',
                         (real_id, price))

        for size_name, qty in cleaned_sizes.items():
            conn.execute('''
                INSERT INTO product_stock(product_id,size,so_luong) VALUES(?,?,?)
                ON CONFLICT(product_id,size) DO UPDATE SET so_luong=excluded.so_luong
            ''', (real_id, size_name, qty))
        conn.execute('DELETE FROM product_stock WHERE product_id=? AND so_luong=0 AND size NOT IN ({})'.format(
            ','.join('?' for _ in cleaned_sizes)), (real_id, *cleaned_sizes.keys()))
        conn.execute('UPDATE products SET so_luong=? WHERE id=?', (total_qty, real_id))
        conn.execute('DELETE FROM product_images WHERE product_id=?', (real_id,))
        for image in images:
            image = str(image or '').strip()
            if image and len(image) <= 1000:
                conn.execute('INSERT INTO product_images(product_id,hinh_anh) VALUES(?,?)', (real_id, image))
        action = 'Sửa Sản Phẩm' if real_product_id else 'Thêm Sản Phẩm Mới'
        log_action(conn, None, action, f'Mã SP: {code} | Tên: {name}')
        conn.commit()
        return True, 'Lưu sản phẩm thành công!'
    except ValueError as exc:
        conn.rollback()
        return False, str(exc)
    except Exception as e:
        conn.rollback()
        print('Lỗi lưu sản phẩm:', e)
        return False, str(e)
    finally:
        conn.close()
