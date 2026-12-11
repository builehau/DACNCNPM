from flask import Blueprint, render_template, request, session, flash, redirect, url_for, jsonify
from models.product_model import get_filtered_products, get_categories_with_count, get_brands, get_product_by_id, get_related_products
from models.recommendation_model import record_product_view, record_search, recommendations, get_outfit_suggestions
from models.favorite_model import get_favorite_ids
import secrets

product_bp = Blueprint('product', __name__)


@product_bp.route('/products')
def products():
    # 1. Lấy các tham số từ URL (request.args)
    search = request.args.get('search', '').strip()[:120]
    category_id = request.args.get('category', type=int)
    brand_id = request.args.get('brand', type=int)
    color = request.args.get('color', '')
    sort_by = request.args.get('sort', 'default')
    page = max(1, request.args.get('page', 1, type=int) or 1)
    
    limit = 9 # 10 sản phẩm mỗi trang

    # 2. Truy vấn dữ liệu từ CSDL
    categories = get_categories_with_count()
    brands = get_brands()
    customer_id = session.get('user_id') or session.get('customer_id')
    if not session.get('_visitor_key'):
        session['_visitor_key'] = secrets.token_urlsafe(16)
    record_search(search, category_id, brand_id, customer_id, session['_visitor_key'])
    products_list, total_pages = get_filtered_products(
        search, category_id, brand_id, color, sort_by, page, limit, customer_id, session['_visitor_key']
    )
    favorite_ids = get_favorite_ids(customer_id)

    # 3. Danh sách màu sắc cứng (Hoặc bạn có thể query `SELECT DISTINCT mau_sac` từ DB)
    colors = ['Trắng', 'Đen', 'Xanh navy', 'Xám', 'Be', 'Nâu', 'Xanh rêu']

    # 4. Render giao diện
    return render_template('user/products.html', 
                           products=products_list, 
                           categories=categories, 
                           brands=brands,
                           colors=colors,
                           total_pages=total_pages,
                           current_page=page,
                           # Trả lại các giá trị bộ lọc để giao diện giữ nguyên trạng thái
                           search=search, category_id=category_id, 
                           brand_id=brand_id, color=color, sort_by=sort_by,
                           favorite_ids=favorite_ids)


@product_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    # 1. Gọi Model lấy chi tiết sản phẩm
    product = get_product_by_id(product_id)
    
    # Nếu truy cập ID không tồn tại
    if not product:
        flash("Sản phẩm không tồn tại hoặc đã ngừng kinh doanh.", "error")
        return redirect(url_for('product.products'))
        
    # Ghi nhận lượt xem; khách đăng nhập được cá nhân hóa theo tài khoản, khách vãng lai theo session.
    customer_id = session.get('user_id') or session.get('customer_id')
    if not session.get('_visitor_key'):
        session['_visitor_key'] = secrets.token_urlsafe(16)
    try:
        record_product_view(product_id, customer_id, session['_visitor_key'])
    except Exception as exc:
        print('Không lưu được hành vi xem sản phẩm:', exc)
    related_products = get_related_products(product['loai_sp'], product_id, limit=4)
    outfit_products = get_outfit_suggestions(product_id, limit=4)
    recommended_products = recommendations(customer_id, product_id, product['loai_sp'], 4, session['_visitor_key'])
    return render_template('user/product_detail.html', product=product, related_products=related_products,
                           outfit_products=outfit_products, recommended_products=recommended_products)
@product_bp.route('/api/behavior/duration', methods=['POST'])
def save_behavior_duration():
    data=request.get_json(silent=True) or {}
    try:
        product_id=int(data.get('product_id')); seconds=int(data.get('seconds',0))
        if not get_product_by_id(product_id):
            return jsonify({'status':'error','message':'Sản phẩm không tồn tại.'}),404
        customer_id=session.get('user_id') or session.get('customer_id')
        if not session.get('_visitor_key'): session['_visitor_key']=secrets.token_urlsafe(16)
        record_product_view(product_id,customer_id,session['_visitor_key'],seconds)
        return jsonify({'status':'success'})
    except (TypeError,ValueError):
        return jsonify({'status':'error'}),400
