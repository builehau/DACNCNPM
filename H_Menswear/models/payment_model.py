import os
import json
import re
import secrets
import sqlite3

from models.checkout_model import _restore_inventory, get_db_connection
from models.loyalty_model import award_purchase_points
from services.sepay_service import bank_account, make_qr_url, webhook_api_key, webhook_is_enabled
from services.vnpay_service import create_payment_url, verify_return


def create_vnpay_attempt(invoice_id, customer_id, ip_addr='127.0.0.1'):
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        invoice = conn.execute(
            'SELECT * FROM invoices WHERE id=? AND ma_kh=?', (invoice_id, customer_id)
        ).fetchone()
        if not invoice:
            raise ValueError('Không tìm thấy đơn hàng.')
        if invoice['phuong_thuc_tt'] != 'Chuyển khoản':
            raise ValueError('Đơn hàng này không dùng thanh toán trực tuyến.')
        if invoice['payment_status'] == 'Đã thanh toán':
            raise ValueError('Đơn hàng đã được thanh toán.')
        if invoice['trang_thai'] == 'Đã hủy':
            raise ValueError('Đơn hàng đã hủy. Vui lòng liên hệ cửa hàng để được hỗ trợ.')

        gateway_ref = f"{invoice_id}-{secrets.token_hex(8)}"
        amount = int(invoice['tong_tien'])
        url = create_payment_url(gateway_ref, amount, invoice['ma_hd'], ip_addr)
        conn.execute('''
            INSERT INTO payment_attempts(invoice_id,gateway_ref,amount,status)
            VALUES(?,?,?,'pending')
        ''', (invoice_id, gateway_ref, amount))
        conn.execute("UPDATE invoices SET payment_status='Đang xử lý' WHERE id=?", (invoice_id,))
        conn.commit()
        return url
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_sepay_attempt(invoice_id, customer_id, purpose):
    """Create or reuse a pending direct-transfer QR for a customer order."""
    if purpose not in ('deposit', 'full'):
        raise ValueError('Mục đích thanh toán không hợp lệ.')
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',
                               (invoice_id, customer_id)).fetchone()
        if not invoice:
            raise ValueError('Không tìm thấy đơn hàng.')
        if invoice['trang_thai'] == 'Đã hủy':
            raise ValueError('Đơn hàng đã hủy. Vui lòng liên hệ cửa hàng để được hỗ trợ.')
        if purpose == 'deposit':
            if invoice['phuong_thuc_tt'] != 'COD' or int(invoice['deposit_amount'] or 0) <= 0:
                raise ValueError('Đơn hàng này không có khoản cọc COD.')
            if int(invoice['deposit_paid_amount'] or 0) >= int(invoice['deposit_amount']):
                raise ValueError('Khoản cọc của đơn này đã được xác nhận.')
            amount = int(invoice['deposit_amount'])
        else:
            if invoice['phuong_thuc_tt'] != 'Chuyển khoản':
                raise ValueError('Đơn hàng này không dùng thanh toán toàn bộ qua QR.')
            if invoice['payment_status'] == 'Đã thanh toán':
                raise ValueError('Đơn hàng đã được thanh toán.')
            amount = int(invoice['tong_tien'])

        existing = conn.execute('''
            SELECT * FROM payment_attempts
            WHERE invoice_id=? AND provider='sepay' AND purpose=? AND status='pending'
            ORDER BY id DESC LIMIT 1
        ''', (invoice_id, purpose)).fetchone()
        if existing:
            gateway_ref, attempt_id = existing['gateway_ref'], existing['id']
        else:
            gateway_ref = f"HM{int(invoice_id)}{secrets.token_hex(4).upper()}"
            cursor = conn.execute('''
                INSERT INTO payment_attempts(invoice_id,gateway_ref,amount,status,provider,purpose)
                VALUES(?,?,?,'pending','sepay',?)
            ''', (invoice_id, gateway_ref, amount, purpose))
            attempt_id = cursor.lastrowid
        if purpose == 'full':
            conn.execute("UPDATE invoices SET payment_status='Đang xử lý' WHERE id=?", (invoice_id,))
        conn.commit()
        return {
            'attempt_id': attempt_id, 'invoice_id': invoice_id,
            'payment_code': gateway_ref, 'amount': amount, 'purpose': purpose,
            'qr_url': make_qr_url(amount, gateway_ref), 'bank_account': bank_account(),
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_simulated_payment_attempt(invoice_id, customer_id, purpose):
    """Create the local demo QR attempt; it never initiates a bank transfer."""
    if purpose not in ('deposit', 'full'):
        raise ValueError('Mục đích thanh toán mô phỏng không hợp lệ.')
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',
                               (invoice_id, customer_id)).fetchone()
        if not invoice or invoice['payment_mode'] != 'simulation':
            raise ValueError('Không tìm thấy đơn thanh toán mô phỏng.')
        if invoice['trang_thai'] == 'Đã hủy':
            raise ValueError('Đơn hàng đã hủy.')
        if purpose == 'deposit':
            if invoice['phuong_thuc_tt'] != 'COD' or int(invoice['deposit_amount'] or 0) <= 0:
                raise ValueError('Đơn hàng không có khoản cọc COD.')
            if int(invoice['deposit_paid_amount'] or 0) >= int(invoice['deposit_amount']):
                raise ValueError('Khoản cọc mô phỏng đã được xác nhận.')
            amount = int(invoice['deposit_amount'])
        else:
            if invoice['phuong_thuc_tt'] == 'COD':
                raise ValueError('Đơn COD dùng khoản cọc mô phỏng.')
            if invoice['payment_status'] == 'Đã thanh toán mô phỏng':
                raise ValueError('Đơn hàng đã được xác nhận thanh toán mô phỏng.')
            amount = int(invoice['tong_tien'])

        existing = conn.execute('''
            SELECT * FROM payment_attempts WHERE invoice_id=? AND provider='simulation'
              AND purpose=? AND status='pending' ORDER BY id DESC LIMIT 1
        ''', (invoice_id, purpose)).fetchone()
        if existing:
            attempt_id, gateway_ref = existing['id'], existing['gateway_ref']
        else:
            gateway_ref = f"HMSIM{int(invoice_id)}{secrets.token_hex(4).upper()}"
            cursor = conn.execute('''
                INSERT INTO payment_attempts(invoice_id,gateway_ref,amount,status,provider,purpose)
                VALUES(?,?,?,'pending','simulation',?)
            ''', (invoice_id, gateway_ref, amount, purpose))
            attempt_id = cursor.lastrowid
        if purpose == 'full':
            conn.execute("UPDATE invoices SET payment_status='Đang chờ mô phỏng' WHERE id=?", (invoice_id,))
        conn.commit()
        return {'attempt_id': attempt_id, 'invoice_id': invoice_id,
                'gateway_ref': gateway_ref, 'amount': amount, 'purpose': purpose}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def confirm_simulated_payment(invoice_id, customer_id):
    """Record the customer's explicit demo confirmation without claiming real funds."""
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND ma_kh=?',
                               (invoice_id, customer_id)).fetchone()
        if not invoice or invoice['payment_mode'] != 'simulation':
            return {'success': False, 'message': 'Không tìm thấy đơn mô phỏng.'}, 404
        if invoice['trang_thai'] == 'Đã hủy':
            return {'success': False, 'message': 'Đơn hàng đã hủy.'}, 409
        purpose = 'deposit' if invoice['phuong_thuc_tt'] == 'COD' else 'full'
        attempt = conn.execute('''
            SELECT * FROM payment_attempts WHERE invoice_id=? AND provider='simulation' AND purpose=?
            ORDER BY id DESC LIMIT 1
        ''', (invoice_id, purpose)).fetchone()
        if not attempt:
            return {'success': False, 'message': 'Không tìm thấy phiên thanh toán mô phỏng.'}, 404
        if attempt['status'] == 'paid':
            conn.commit()
            return {'success': True, 'already_confirmed': True,
                    'payment_status': invoice['payment_status'], 'amount': int(attempt['amount']),
                    'confirmed_at': attempt['updated_at']}, 200
        if attempt['status'] != 'pending':
            conn.rollback()
            return {'success': False, 'message': 'Phiên thanh toán demo đã hết hạn hoặc không còn hiệu lực.'}, 409

        expected_amount = int(invoice['deposit_amount'] or 0) if purpose == 'deposit' else int(invoice['tong_tien'])
        if int(attempt['amount']) != expected_amount:
            conn.rollback()
            return {'success': False, 'message': 'Số tiền demo không khớp với hóa đơn.'}, 409

        txn_id = 'SIM-' + str(attempt['gateway_ref'])
        conn.execute('''UPDATE payment_attempts SET status='paid',provider_txn_id=?,transaction_no=?,received_amount=?,
                        response_code='00',transaction_status='00',response_message='Demo confirmation',
                        updated_at=CURRENT_TIMESTAMP WHERE id=?''',
                     (txn_id, txn_id, int(attempt['amount']), attempt['id']))
        if purpose == 'deposit':
            conn.execute('''UPDATE invoices SET deposit_paid_amount=?,payment_status='Đã cọc mô phỏng',
                            trang_thai=CASE WHEN trang_thai='Chờ thanh toán' THEN 'Đã xác nhận' ELSE trang_thai END
                            WHERE id=?''', (int(attempt['amount']), invoice_id))
            title = 'Đã xác nhận cọc mô phỏng'
            message = (f"Đơn {invoice['ma_hd']} đã hoàn tất khoản cọc demo "
                       f"{int(attempt['amount']):,}đ. Đây không phải giao dịch chuyển tiền thật.")
        else:
            conn.execute('''UPDATE invoices SET payment_status='Đã thanh toán mô phỏng',
                            paid_at=COALESCE(paid_at,CURRENT_TIMESTAMP),
                            trang_thai=CASE WHEN trang_thai='Chờ thanh toán' THEN 'Đã xác nhận' ELSE trang_thai END
                            WHERE id=?''', (invoice_id,))
            title = 'Thanh toán mô phỏng hoàn tất'
            message = (f"Đơn {invoice['ma_hd']} đã được xác nhận trong chế độ mô phỏng với số tiền "
                       f"{int(attempt['amount']):,}đ. Không có tiền được chuyển.")
        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,
            content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                     (invoice['ma_kh'], title, message))
        confirmed_at = conn.execute('SELECT updated_at FROM payment_attempts WHERE id=?',
                                    (attempt['id'],)).fetchone()['updated_at']
        conn.commit()
        return {'success': True, 'already_confirmed': False,
                'payment_status': 'Đã cọc mô phỏng' if purpose == 'deposit' else 'Đã thanh toán mô phỏng',
                'amount': int(attempt['amount']), 'invoice_code': invoice['ma_hd'],
                'confirmed_at': confirmed_at}, 200
    except Exception as exc:
        conn.rollback()
        print('Lỗi xác nhận thanh toán mô phỏng:', exc)
        return {'success': False, 'message': 'Chưa xác nhận được thanh toán demo. Vui lòng thử lại.'}, 500
    finally:
        conn.close()


def handle_sepay_webhook(payload, authorization):
    """Confirm a transfer only from an authenticated, matched incoming bank event."""
    api_key = webhook_api_key()
    if not webhook_is_enabled():
        return {'success': False, 'message': 'Webhook is not enabled'}, 503
    if not api_key or not secrets.compare_digest(str(authorization or ''), f'Apikey {api_key}'):
        return {'success': False, 'message': 'Unauthorized'}, 401
    if not isinstance(payload, dict):
        return {'success': False, 'message': 'Invalid payload'}, 400

    transaction_id = str(payload.get('id') or payload.get('transactionId') or '').strip()
    transfer_type = str(payload.get('transferType') or payload.get('transfer_type') or '').strip().lower()
    account = str(payload.get('accountNumber') or payload.get('account_number') or '').strip()
    try:
        amount = int(float(payload.get('transferAmount') or payload.get('amount') or 0))
    except (TypeError, ValueError, OverflowError):
        amount = 0
    content = ' '.join(str(payload.get(key) or '') for key in ('code', 'content', 'description'))
    code_match = re.search(r'\b(HM\d{1,10}[A-Z0-9]{8})\b', content.upper())
    payment_code = (code_match.group(1) if code_match else str(payload.get('code') or '').strip().upper())
    if not transaction_id or transfer_type not in ('in', 'credit') or amount <= 0:
        return {'success': False, 'message': 'Invalid transfer'}, 400
    if not account or account != bank_account():
        return {'success': False, 'message': 'Wrong receiving account'}, 400
    if not payment_code:
        return {'success': False, 'message': 'Payment code not found'}, 400

    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM sepay_webhook_events WHERE transaction_id=?',
                        (transaction_id,)).fetchone():
            conn.rollback()
            return {'success': True, 'message': 'Already processed'}, 200
        attempt = conn.execute('''
            SELECT p.*,i.ma_kh,i.ma_hd,i.tong_tien,i.trang_thai,i.phuong_thuc_tt,
                   i.payment_status,i.deposit_amount,i.deposit_paid_amount
            FROM payment_attempts p JOIN invoices i ON i.id=p.invoice_id
            WHERE p.provider='sepay' AND p.gateway_ref=? ORDER BY p.id DESC LIMIT 1
        ''', (payment_code,)).fetchone()
        if not attempt:
            return {'success': False, 'message': 'Payment code not found'}, 404

        conn.execute('''INSERT INTO sepay_webhook_events(transaction_id,payment_code,amount,payload)
                        VALUES(?,?,?,?)''',
                     (transaction_id, payment_code, amount,
                      json.dumps(payload, ensure_ascii=False, default=str)))
        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,
            content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        if amount != int(attempt['amount']):
            conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                         (attempt['ma_kh'], 'Cần kiểm tra khoản chuyển khoản',
                          f"Giao dịch {transaction_id} cho đơn {attempt['ma_hd']} có số tiền {amount:,}đ, khác số tiền yêu cầu {int(attempt['amount']):,}đ. Đơn chưa được xác nhận tự động."))
            conn.commit()
            return {'success': True, 'message': 'Amount mismatch; order not confirmed'}, 200

        if attempt['trang_thai'] == 'Đã hủy':
            conn.execute('''UPDATE payment_attempts SET status='received_late',provider_txn_id=?,
                            received_amount=?,response_message='Tiền đến sau khi đơn bị hủy',updated_at=CURRENT_TIMESTAMP
                            WHERE id=?''', (transaction_id, amount, attempt['id']))
            conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                         (attempt['ma_kh'], 'Cần đối soát giao dịch',
                          f"Ngân hàng nhận {amount:,}đ cho đơn {attempt['ma_hd']} sau khi đơn đã hủy. Cửa hàng cần kiểm tra và xử lý giao dịch."))
            conn.commit()
            return {'success': True, 'message': 'Late transfer recorded for review'}, 200

        if attempt['status'] == 'paid' or (attempt['purpose'] == 'full' and attempt['payment_status'] == 'Đã thanh toán'):
            conn.execute('''UPDATE payment_attempts SET status='duplicate_received',provider_txn_id=?,
                            received_amount=?,response_message='Giao dịch bổ sung cần đối soát',updated_at=CURRENT_TIMESTAMP
                            WHERE id=?''', (transaction_id, amount, attempt['id']))
            conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                         (attempt['ma_kh'], 'Cần đối soát giao dịch trùng',
                          f"Có thêm giao dịch {amount:,}đ cho đơn {attempt['ma_hd']} đã thanh toán. Cửa hàng cần đối soát để tránh thu tiền hai lần."))
            conn.commit()
            return {'success': True, 'message': 'Duplicate transfer recorded for review'}, 200

        conn.execute('''UPDATE payment_attempts SET status='paid',provider_txn_id=?,received_amount=?,
                        transaction_no=?,response_code='00',transaction_status='00',
                        response_message='SePay xác nhận tiền vào tài khoản',updated_at=CURRENT_TIMESTAMP
                        WHERE id=?''', (transaction_id, amount, transaction_id, attempt['id']))
        if attempt['purpose'] == 'deposit':
            conn.execute('''UPDATE invoices SET deposit_paid_amount=?,payment_status='Đã cọc',
                            trang_thai=CASE WHEN trang_thai='Chờ thanh toán' THEN 'Đã xác nhận' ELSE trang_thai END
                            WHERE id=?''', (amount, attempt['invoice_id']))
            title = 'Đã xác nhận tiền cọc'
            message = (f"Đã nhận cọc {amount:,}đ cho đơn {attempt['ma_hd']}. "
                       f"Còn thu {max(0, int(attempt['tong_tien']) - amount):,}đ khi giao hàng.")
        else:
            conn.execute('''UPDATE invoices SET payment_status='Đã thanh toán',
                            paid_at=COALESCE(paid_at,CURRENT_TIMESTAMP),
                            trang_thai=CASE WHEN trang_thai='Chờ thanh toán' THEN 'Đã xác nhận' ELSE trang_thai END
                            WHERE id=?''', (attempt['invoice_id'],))
            award_purchase_points(conn, attempt['invoice_id'])
            title = 'Thanh toán thành công'
            message = f"Đơn {attempt['ma_hd']} đã được xác nhận thanh toán {amount:,}đ qua ngân hàng."
        conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                     (attempt['ma_kh'], title, message))
        conn.commit()
        return {'success': True, 'message': 'Transfer confirmed', 'invoice_id': attempt['invoice_id']}, 200
    except sqlite3.IntegrityError:
        conn.rollback()
        return {'success': True, 'message': 'Already processed'}, 200
    except Exception as exc:
        conn.rollback()
        print('Lỗi xử lý SePay webhook:', exc)
        return {'success': False, 'message': 'Temporary processing error'}, 500
    finally:
        conn.close()


def expire_stale_payment_orders():
    """Release stock for abandoned VNPay orders after the gateway window.

    The callback still records any late successful transfer for admin review.
    """
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        stale = conn.execute('''
            SELECT i.id,i.ma_kh,i.ma_hd,i.voucher_id
            FROM invoices i
            WHERE (i.phuong_thuc_tt='Chuyển khoản' OR
                   (i.phuong_thuc_tt='COD' AND COALESCE(i.deposit_amount,0)>0
                    AND COALESCE(i.deposit_paid_amount,0)<i.deposit_amount))
              AND i.trang_thai='Chờ thanh toán'
              AND i.payment_status!='Đã thanh toán'
              AND julianday(i.ngay_lap) <= julianday('now','-30 minutes')
              AND NOT EXISTS(
                  SELECT 1 FROM payment_attempts p
                  WHERE p.invoice_id=i.id AND p.status='pending'
                    AND julianday(p.created_at) > julianday('now','-30 minutes')
              )
        ''').fetchall()
        for invoice in stale:
            _restore_inventory(conn, invoice['id'])
            if invoice['voucher_id']:
                conn.execute('UPDATE vouchers SET so_luong=so_luong+1 WHERE id=?',(invoice['voucher_id'],))
            conn.execute(
                "UPDATE invoices SET trang_thai='Đã hủy',payment_status='Hết hạn' WHERE id=?",
                (invoice['id'],),
            )
            conn.execute(
                "UPDATE payment_attempts SET status='expired',updated_at=CURRENT_TIMESTAMP WHERE invoice_id=? AND status='pending'",
                (invoice['id'],),
            )
            conn.execute('''
                INSERT INTO notifications(customer_id,title,content)
                VALUES(?,?,?)
            ''', (invoice['ma_kh'], 'Đơn thanh toán đã hết hạn',
                  f"Đơn {invoice['ma_hd']} đã hết thời gian thanh toán và được hủy; tồn kho đã hoàn lại."))
        conn.commit()
        return len(stale)
    except Exception as exc:
        conn.rollback()
        print('Lỗi giải phóng đơn VNPay quá hạn:', exc)
        return 0
    finally:
        conn.close()


def handle_vnpay_callback(params):
    """Verify and persist one VNPay browser return or IPN notification."""
    if not verify_return(params):
        return {'code': '97', 'message': 'Invalid signature', 'success': False}
    if params.get('vnp_TmnCode') != os.environ.get('VNPAY_TMN_CODE', '').strip():
        return {'code': '97', 'message': 'Invalid merchant', 'success': False}
    if params.get('vnp_Command') != 'pay' or params.get('vnp_CurrCode') != 'VND':
        return {'code': '04', 'message': 'Invalid payment data', 'success': False}

    gateway_ref = str(params.get('vnp_TxnRef', '')).strip()
    try:
        supplied_amount = int(params.get('vnp_Amount', ''))
    except (TypeError, ValueError):
        return {'code': '04', 'message': 'Invalid amount', 'success': False}
    response_code = str(params.get('vnp_ResponseCode', '')).strip()
    transaction_status = str(params.get('vnp_TransactionStatus', '')).strip()
    transaction_no = str(params.get('vnp_TransactionNo', '')).strip()
    is_success = response_code == '00' and transaction_status == '00'

    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        attempt = conn.execute(
            'SELECT * FROM payment_attempts WHERE gateway_ref=?', (gateway_ref,)
        ).fetchone()
        if not attempt:
            conn.rollback()
            return {'code': '01', 'message': 'Order not found', 'success': False}
        if supplied_amount != int(attempt['amount']) * 100:
            conn.rollback()
            return {'code': '04', 'message': 'Invalid amount', 'success': False}
        invoice = conn.execute('SELECT * FROM invoices WHERE id=?', (attempt['invoice_id'],)).fetchone()
        if not invoice or int(invoice['tong_tien']) != int(attempt['amount']):
            conn.rollback()
            return {'code': '04', 'message': 'Order amount mismatch', 'success': False}

        if attempt['status'] == 'paid':
            conn.rollback()
            return {'code': '00', 'message': 'Already confirmed', 'success': True}

        new_attempt_status = 'paid' if is_success else 'failed'
        gateway_message = 'Thanh toán thành công' if is_success else f'VNPay response {response_code}/{transaction_status}'
        conn.execute('''
            UPDATE payment_attempts
            SET status=?,transaction_no=?,response_code=?,transaction_status=?,response_message=?,updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        ''', (new_attempt_status, transaction_no or None, response_code, transaction_status,
              gateway_message, attempt['id']))

        conn.execute('''CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,title TEXT NOT NULL,
            content TEXT NOT NULL,is_read INTEGER DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        if is_success:
            already_paid = invoice['payment_status'] == 'Đã thanh toán'
            if not already_paid:
                conn.execute('''
                    UPDATE invoices
                    SET payment_status='Đã thanh toán',paid_at=COALESCE(paid_at,CURRENT_TIMESTAMP),
                        trang_thai=CASE WHEN trang_thai='Chờ thanh toán' THEN 'Đã xác nhận' ELSE trang_thai END
                    WHERE id=?
                ''', (invoice['id'],))
                if invoice['trang_thai'] == 'Đã hủy':
                    title = 'Cần đối soát thanh toán'
                    content = f"VNPay đã nhận tiền cho đơn {invoice['ma_hd']} sau khi đơn bị hủy. Cửa hàng cần kiểm tra giao dịch và xử lý đơn/hoàn tiền."
                else:
                    title = 'Thanh toán thành công'
                    content = f"Đơn hàng {invoice['ma_hd']} đã được VNPay xác nhận thanh toán {int(invoice['tong_tien']):,}đ."
                conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                             (invoice['ma_kh'], title, content))
                if invoice['trang_thai'] != 'Đã hủy':
                    award_purchase_points(conn, invoice['id'])
            else:
                conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                             (invoice['ma_kh'], 'Giao dịch VNPay cần kiểm tra',
                              f"Có thêm một giao dịch thành công cho đơn {invoice['ma_hd']}. Vui lòng đối soát để tránh thu tiền hai lần."))
        else:
            still_pending = conn.execute(
                "SELECT 1 FROM payment_attempts WHERE invoice_id=? AND status='pending' LIMIT 1",
                (invoice['id'],),
            ).fetchone()
            if invoice['payment_status'] != 'Đã thanh toán' and not still_pending:
                conn.execute("UPDATE invoices SET payment_status='Thất bại' WHERE id=?", (invoice['id'],))
                conn.execute('INSERT INTO notifications(customer_id,title,content) VALUES(?,?,?)',
                             (invoice['ma_kh'], 'Thanh toán chưa thành công',
                              f"Giao dịch VNPay cho đơn {invoice['ma_hd']} chưa thành công. Bạn có thể thử thanh toán lại trong hồ sơ đơn hàng."))

        conn.commit()
        return {
            'code': '00',
            'message': 'Confirm Success' if is_success else 'Confirm received',
            'success': is_success,
            'invoice_id': invoice['id'],
        }
    except Exception as exc:
        conn.rollback()
        print('Lỗi xử lý VNPay callback:', exc)
        return {'code': '99', 'message': 'Unknown error', 'success': False}
    finally:
        conn.close()
