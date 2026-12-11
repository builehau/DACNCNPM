from urllib.parse import urlencode
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from models.payment_model import (confirm_simulated_payment,
                                  create_simulated_payment_attempt,
                                  expire_stale_payment_orders)
from models.checkout_model import get_db_connection


payment_bp = Blueprint('payment', __name__)


@payment_bp.route('/payment/qr/<int:invoice_id>')
def sepay_qr(invoice_id):
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login', next=request.url))
    conn = get_db_connection()
    try:
        invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',
                               (invoice_id, customer_id)).fetchone()
        if not invoice:
            flash('Không tìm thấy đơn hàng.', 'error')
            return redirect(url_for('profile.profile'))
        purpose = 'deposit' if invoice['phuong_thuc_tt'] == 'COD' else 'full'
        attempt = conn.execute('''
            SELECT * FROM payment_attempts WHERE invoice_id=? AND provider='simulation' AND purpose=?
            ORDER BY id DESC LIMIT 1
        ''', (invoice_id, purpose)).fetchone()
        if not attempt:
            if invoice['payment_mode'] != 'simulation':
                flash('Đơn hàng cũ chưa nằm trong chế độ thanh toán mô phỏng.', 'error')
                return redirect(url_for('profile.profile'))
            create_simulated_payment_attempt(invoice_id, customer_id, purpose)
            attempt = conn.execute('''
                SELECT * FROM payment_attempts WHERE invoice_id=? AND provider='simulation' AND purpose=?
                ORDER BY id DESC LIMIT 1
            ''', (invoice_id, purpose)).fetchone()
        if not attempt:
            flash('Không thể tạo phiên thanh toán mô phỏng cho đơn hàng.', 'error')
            return redirect(url_for('profile.profile'))
        amount = int(attempt['amount'])
        qr_data = f"H-MENSWEAR-DEMO|{invoice['ma_hd']}|{attempt['gateway_ref']}|{amount}|VND"
        qr_url = 'https://api.qrserver.com/v1/create-qr-code/?' + urlencode({'size': '320x320', 'data': qr_data})
        remaining = max(0, int(invoice['tong_tien']) - int(invoice['deposit_paid_amount'] or 0))
        invoice_items = [dict(row) for row in conn.execute('''
            SELECT d.*,p.ten_sp,p.hinh_anh FROM invoice_details d
            JOIN products p ON p.id=d.ma_sp WHERE d.ma_hd=? ORDER BY d.id
        ''', (invoice_id,)).fetchall()]
        confirmed_at = None
        if attempt['status'] == 'paid' and attempt['updated_at']:
            try:
                stored_time = datetime.strptime(attempt['updated_at'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
                confirmed_at = stored_time.astimezone(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%d/%m/%Y %H:%M:%S')
            except (TypeError, ValueError):
                confirmed_at = attempt['updated_at']
        return render_template('user/payment_qr.html', invoice=dict(invoice), attempt=dict(attempt),
                               amount=amount, qr_url=qr_url, purpose=purpose, remaining=remaining,
                               qr_payload=qr_data, invoice_items=invoice_items,
                               is_confirmed=attempt['status'] == 'paid',
                               confirmed_at=confirmed_at)
    finally:
        conn.close()


@payment_bp.route('/api/payment/status/<int:invoice_id>')
def payment_status(invoice_id):
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return jsonify({'status': 'unauthorized'}), 401
    conn = get_db_connection()
    try:
        invoice = conn.execute('''SELECT payment_status,trang_thai,deposit_amount,deposit_paid_amount,
                                 tong_tien,payment_mode,ma_hd FROM invoices WHERE id=? AND ma_kh=?''',
                               (invoice_id, customer_id)).fetchone()
        if not invoice:
            return jsonify({'status': 'not_found'}), 404
        return jsonify({
            'status': 'success', 'payment_status': invoice['payment_status'],
            'order_status': invoice['trang_thai'],
            'deposit_paid': int(invoice['deposit_paid_amount'] or 0),
            'deposit_amount': int(invoice['deposit_amount'] or 0),
            'remaining_cod': max(0, int(invoice['tong_tien']) - int(invoice['deposit_paid_amount'] or 0)),
            'payment_mode': invoice['payment_mode'], 'invoice_code': invoice['ma_hd'],
        })
    finally:
        conn.close()


@payment_bp.route('/api/payment/simulate/<int:invoice_id>', methods=['POST'])
def simulate_payment(invoice_id):
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return jsonify({'success': False, 'message': 'Vui lòng đăng nhập.'}), 401
    result, status_code = confirm_simulated_payment(invoice_id, customer_id)
    return jsonify(result), status_code


@payment_bp.route('/payment/sepay/webhook', methods=['POST'])
def sepay_webhook():
    return jsonify({'success': False, 'message': 'Thanh toán thật đã tắt; đây là website demo.'}), 410


@payment_bp.route('/payment/vnpay/return')
def vnpay_return():
    flash('Thanh toán qua cổng thật đã tắt. Vui lòng mở đơn hàng để dùng luồng mô phỏng.', 'error')
    return redirect(url_for('profile.profile'))


@payment_bp.route('/payment/vnpay/ipn', methods=['GET', 'POST'])
def vnpay_ipn():
    return jsonify({'RspCode': '99', 'Message': 'Real payment is disabled for this demo.'}), 410


@payment_bp.route('/payment/simulation/retry/<int:invoice_id>')
@payment_bp.route('/payment/vnpay/retry/<int:invoice_id>')
def retry_simulated_payment(invoice_id):
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login', next=request.url))
    expire_stale_payment_orders()
    try:
        conn = get_db_connection()
        try:
            invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',
                                   (invoice_id, customer_id)).fetchone()
        finally:
            conn.close()
        if not invoice or invoice['payment_mode'] != 'simulation':
            flash('Không tìm thấy đơn hàng mô phỏng.', 'error')
            return redirect(url_for('profile.profile'))
        purpose = 'deposit' if invoice['phuong_thuc_tt'] == 'COD' else 'full'
        create_simulated_payment_attempt(invoice_id, customer_id, purpose)
        return redirect(url_for('payment.sepay_qr', invoice_id=invoice_id))
    except ValueError as exc:
        flash(str(exc), 'error')
    except Exception as exc:
        print('Không thể tạo lại phiên thanh toán mô phỏng:', exc)
        flash('Không thể mở thanh toán mô phỏng lúc này. Vui lòng thử lại sau.', 'error')
    return redirect(url_for('profile.profile'))
