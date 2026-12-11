import sqlite3
import os
import secrets
from flask import Blueprint, render_template, session, request, jsonify
from models.product_model import get_featured_products
from models.recommendation_model import recommendations
from models.admin_demand_model import get_brand_demand_insights
from utils.text import normalize_vietnamese

home_bp = Blueprint('home', __name__)

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.create_function('norm', 1, normalize_vietnamese)
    return conn

@home_bp.route('/home')
@home_bp.route('/')
def index():
    if not session.get('_visitor_key'):
        session['_visitor_key'] = secrets.token_urlsafe(16)
    customer_id = session.get('user_id') or session.get('customer_id')
    conn = get_db_connection()
    try:
        # 1. Sản phẩm Nổi bật (4 món mới nhất)
        featured_products = get_featured_products(limit=4)
        
        # 2. Sản phẩm YÊU THÍCH NHẤT (Dữ liệu thực từ bảng favorites)
        most_liked = conn.execute("""
            SELECT p.*, COUNT(f.id) as like_count 
            FROM products p 
            LEFT JOIN favorites f ON p.id = f.ma_sp 
            WHERE p.trang_thai='Đang bán' AND p.so_luong>0
            GROUP BY p.id 
            ORDER BY like_count DESC 
            LIMIT 4
        """).fetchall()

        # 3. Sản phẩm BÁN CHẠY NHẤT (Dữ liệu thực từ invoice_details)
        best_sellers = conn.execute("""
            SELECT p.*, SUM(d.so_luong) as total_sold FROM products p
            JOIN invoice_details d ON p.id=d.ma_sp JOIN invoices i ON i.id=d.ma_hd
            WHERE i.payment_status='Đã thanh toán' AND i.trang_thai!='Đã hủy' AND p.trang_thai='Đang bán' AND p.so_luong>0
            GROUP BY p.id ORDER BY total_sold DESC LIMIT 4
        """).fetchall()
        most_searched = conn.execute("""
            SELECT p.*,m.ten_nsx,COUNT(DISTINCT sb.id) AS search_count FROM products p
            LEFT JOIN manufacturers m ON m.id=p.ma_nsx
            LEFT JOIN product_categories c ON c.id=p.loai_sp
            LEFT JOIN search_behavior sb ON sb.created_at>=datetime('now','-30 days') AND (
                sb.category_id=p.loai_sp OR sb.brand_id=p.ma_nsx OR
                (length(trim(sb.search_term))>=2 AND (
                    norm(p.ten_sp) LIKE '%'||norm(sb.search_term)||'%' OR
                    norm(COALESCE(c.ten_loai,'')) LIKE '%'||norm(sb.search_term)||'%' OR
                    norm(COALESCE(m.ten_nsx,'')) LIKE '%'||norm(sb.search_term)||'%'
                ))
            )
            WHERE p.trang_thai='Đang bán' AND p.so_luong>0
            GROUP BY p.id HAVING COUNT(DISTINCT sb.id)>0
            ORDER BY search_count DESC,p.id DESC LIMIT 4
        """).fetchall()
        suggested_products = recommendations(customer_id, limit=8, visitor_key=session['_visitor_key'])
        
        # 4. Danh mục và Thương hiệu cho Menu
        categories = conn.execute("SELECT id, ten_loai FROM product_categories").fetchall()
        brands = conn.execute("SELECT id, ten_nsx FROM manufacturers").fetchall()
        
    finally:
        conn.close()

    return render_template('user/home.html', 
                           products=featured_products,
                           most_liked=most_liked,
                           best_sellers=best_sellers,
                           most_searched=most_searched,
                           top_brands=get_brand_demand_insights(limit=1000),
                           suggested_products=suggested_products,
                           categories=categories,
                           brands=brands)

