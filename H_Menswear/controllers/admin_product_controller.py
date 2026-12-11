import os
import json
from flask import Blueprint, render_template, request, jsonify, session, current_app
from werkzeug.utils import secure_filename
from models.admin_product_model import get_all_products, get_categories_and_brands, toggle_product_status, save_product, delete_product, get_stock_alerts
from utils.decorators import role_required
admin_product_bp = Blueprint('admin_product', __name__, url_prefix='/admin')

@admin_product_bp.route('/products')
@role_required('Quản lý', 'NV Kho')
def manage_products():
    search = request.args.get('search', '')
    cat_id = request.args.get('category', type=int)
    brand_id = request.args.get('brand', type=int)
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)

    products, total_pages = get_all_products(search=search, category_id=cat_id, brand_id=brand_id, status=status, page=page, limit=10)
    cates, brands = get_categories_and_brands()
    
    # Lấy thông báo tồn kho của toàn bộ hệ thống
    low_stock, high_stock = get_stock_alerts()
    
    return render_template('admin/products.html', 
                           products=products, 
                           categories=cates, 
                           brands=brands,
                           curr_cat=cat_id,
                           curr_brand=brand_id,
                           curr_status=status,
                           search=search,
                           current_page=page,
                           total_pages=total_pages,
                           low_stock=low_stock,
                           high_stock=high_stock)

@admin_product_bp.route('/api/product/toggle', methods=['POST'])
@role_required('Quản lý', 'NV Kho')
def api_toggle_product():
    data = request.get_json(silent=True) or {}
    success, msg = toggle_product_status(data.get('product_id'))
    return jsonify({'status': 'success' if success else 'error', 'message': msg})

@admin_product_bp.route('/api/product/save', methods=['POST'])
@role_required('Quản lý', 'NV Kho')
def api_save_product():
    data = request.form.to_dict()
    product_id = data.pop('id', None)
    try:
        data['sizes'] = json.loads(data.get('sizes', '[]'))
        data['sub_images'] = json.loads(data.get('sub_images', '[]'))
    except (TypeError, ValueError):
        return jsonify({'status':'error','message':'Dữ liệu size hoặc ảnh không hợp lệ.'}),400

    img_type = data.get('img_type')
    hinh_anh_path = data.get('hinh_anh_current', '')

    if img_type == 'url':
        if data.get('hinh_anh_url'):
            hinh_anh_path = data.get('hinh_anh_url')
    else:
        if 'hinh_anh_file' in request.files:
            file = request.files['hinh_anh_file']
            if file and file.filename != '':
                if not file.mimetype or not file.mimetype.startswith('image/'):
                    return jsonify({'status':'error','message':'Tệp tải lên phải là hình ảnh.'}),400
                filename = secure_filename(file.filename)
                if not filename:
                    return jsonify({'status':'error','message':'Tên tệp hình ảnh không hợp lệ.'}),400
                upload_folder = os.path.join(current_app.root_path, 'static', 'img_products')
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                hinh_anh_path = f'/static/img_products/{filename}'

    data['hinh_anh'] = hinh_anh_path
    
    success, msg = save_product(data, product_id)
    return jsonify({'status': 'success' if success else 'error', 'message': msg})# Nhớ thêm delete_product vào dòng import nhé:
# from models.admin_product_model import get_all_products, ..., save_product, toggle_product_status, delete_product

@admin_product_bp.route('/api/product/delete', methods=['POST'])
@role_required('Quản lý')
def api_delete_product():
    data = request.get_json(silent=True) or {}
    product_id = data.get('product_id')
    
    success, msg = delete_product(product_id)
    if success:
        return jsonify({'status': 'success', 'message': msg})
    return jsonify({'status': 'error', 'message': msg}), 400
