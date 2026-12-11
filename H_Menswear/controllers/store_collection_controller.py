import secrets

from flask import Blueprint, render_template, request, session
from models.store_collection_model import get_shop_data
from models.recommendation_model import record_search, recommendations

store_collection_bp = Blueprint('store_collection', __name__)

@store_collection_bp.route('/collections')
def collections():
    category_id = request.args.get('category', type=int)
    brand_id = request.args.get('brand', type=int)
    sort_by = request.args.get('sort', 'personalized')
    
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
    page = max(1, page)
    if not session.get('_visitor_key'):
        session['_visitor_key'] = secrets.token_urlsafe(16)
    customer_id = session.get('user_id') or session.get('customer_id')
    record_search('', category_id, brand_id, customer_id, session['_visitor_key'])

    products, categories, brands, total_pages = get_shop_data(
        category_id, brand_id, sort_by, page, customer_id=customer_id, visitor_key=session['_visitor_key']
    )
    suggested_products = recommendations(customer_id, limit=6, visitor_key=session['_visitor_key'])

    return render_template('user/collections.html', 
                           products=products, 
                           suggested_products=suggested_products,
                           categories=categories, 
                           brands=brands,
                           current_page=page, 
                           total_pages=total_pages,
                           curr_cat=category_id,
                           curr_brand=brand_id,
                           curr_sort=sort_by)
