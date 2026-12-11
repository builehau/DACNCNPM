from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from models.checkout_model import get_buy_now_info, get_checkout_info, process_order
from models.order_model import cancel_order
from models.payment_model import create_simulated_payment_attempt, expire_stale_payment_orders
from models.voucher_model import apply_smart_voucher
from models.checkout_model import DELIVERY_WINDOWS


checkout_bp = Blueprint('checkout', __name__)


@checkout_bp.route('/checkout')
def checkout():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login', next=request.url))
    expire_stale_payment_orders()

    if request.args.get('buy_now') == 'true':
        customer, cart, items = get_buy_now_info(
            customer_id,
            request.args.get('product_id'),
            request.args.get('qty'),
            request.args.get('size'),
        )
        if not cart or not items:
            flash('Sản phẩm, số lượng hoặc kích thước không hợp lệ.', 'error')
            return redirect(url_for('product.products'))
    else:
        customer, cart, items = get_checkout_info(customer_id)
        if not cart or not items:
            flash('Giỏ hàng đang trống hoặc không có sản phẩm còn bán.', 'error')
            return redirect(url_for('cart.cart'))
    if not customer:
        session.clear()
        return redirect(url_for('auth.login'))

    return render_template(
        'user/checkout.html', customer=customer, cart=cart, items=items,
        delivery_regions=tuple(DELIVERY_WINDOWS.keys()),
    )


@checkout_bp.route('/api/checkout/process', methods=['POST'])
def api_process_checkout():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập.'}), 401
    data = request.get_json(silent=True) or {}
    payment_method = str(data.get('payment_method') or '').strip()
    shipping = data.get('shipping') if isinstance(data.get('shipping'), dict) else {}
    is_buy_now = data.get('is_buy_now') is True
    buy_now_data = data.get('buy_now_data') if is_buy_now else None
    voucher_code = str(data.get('applied_voucher') or '').strip().upper()
    if len(voucher_code) > 40:
        return jsonify({'status': 'error', 'message': 'Mã giảm giá không hợp lệ.'}), 400

    if payment_method not in ('COD', 'Chuyển khoản', 'Bank'):
        return jsonify({'status': 'error', 'message': 'Phương thức thanh toán không hợp lệ.'}), 400
    expire_stale_payment_orders()
    success, message, invoice_id = process_order(
        customer_id, payment_method, shipping.get('address'), is_buy_now, buy_now_data,
        voucher_code, shipping_info=shipping
    )
    if not success:
        return jsonify({'status': 'error', 'message': message}), 400

    try:
        purpose = 'deposit' if payment_method == 'COD' else 'full'
        create_simulated_payment_attempt(invoice_id, customer_id, purpose)
        return jsonify({
            'status': 'success',
            'message': 'Đơn hàng đã tạo. Đây là luồng thanh toán mô phỏng, không chuyển tiền thật.',
            'payment_url': url_for('payment.sepay_qr', invoice_id=invoice_id),
        })
    except Exception as exc:
        print('Lỗi tạo QR mô phỏng:', exc)
        cancel_order(invoice_id, customer_id)
        return jsonify({
            'status': 'error',
            'message': 'Không tạo được QR; đơn hàng đã được hủy và tồn kho hoàn lại. Vui lòng thử lại sau.',
        }), 500


@checkout_bp.route('/api/checkout/apply-voucher', methods=['POST'])
def api_apply_voucher():
    data = request.get_json(silent=True) or {}
    code = str(data.get('code') or '').strip().upper()
    try:
        total = int(data.get('total', 0))
    except (TypeError, ValueError):
        return jsonify({'status': 'error', 'message': 'Tổng tiền đơn hàng không hợp lệ.'}), 400
    success, discount_amount, message = apply_smart_voucher(code, total)
    if success:
        return jsonify({'status': 'success', 'discount': discount_amount, 'message': message})
    return jsonify({'status': 'error', 'message': message}), 400
