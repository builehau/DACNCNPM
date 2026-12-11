"""VNPay URL signing and response signature checks.

Production payments require a merchant account and credentials issued by VNPay.
The default gateway remains the VNPay sandbox.
"""
import hashlib
import hmac
import os
from datetime import datetime
from urllib.parse import quote_plus, urlencode, urlparse
from zoneinfo import ZoneInfo


VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')
DEFAULT_SANDBOX_URL = 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html'


def vnpay_is_configured():
    return all(os.environ.get(name, '').strip() for name in (
        'VNPAY_TMN_CODE', 'VNPAY_HASH_SECRET', 'VNPAY_RETURN_URL'
    ))


def _sign(params, secret):
    payload = urlencode(sorted(params.items()), quote_via=quote_plus)
    return hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), hashlib.sha512).hexdigest()


def _gateway_url():
    base = os.environ.get('VNPAY_PAYMENT_URL', DEFAULT_SANDBOX_URL).strip()
    parsed = urlparse(base)
    allowed_hosts = {'sandbox.vnpayment.vn', 'pay.vnpay.vn'}
    if parsed.scheme != 'https' or parsed.hostname not in allowed_hosts or parsed.query or parsed.fragment:
        raise ValueError('VNPAY_PAYMENT_URL phải là URL HTTPS chính thức của VNPay.')
    return base


def create_payment_url(txn_ref, amount, invoice_code, ip_addr='127.0.0.1'):
    if not vnpay_is_configured():
        raise RuntimeError('Chưa cấu hình tài khoản VNPay.')
    amount = int(amount)
    if amount <= 0:
        raise ValueError('Số tiền thanh toán phải lớn hơn 0.')
    params = {
        'vnp_Version': '2.1.0',
        'vnp_Command': 'pay',
        'vnp_TmnCode': os.environ['VNPAY_TMN_CODE'].strip(),
        'vnp_Amount': str(amount * 100),
        'vnp_CurrCode': 'VND',
        'vnp_TxnRef': str(txn_ref),
        'vnp_OrderInfo': f'Thanh toan don hang {invoice_code}',
        'vnp_OrderType': 'other',
        'vnp_Locale': 'vn',
        'vnp_ReturnUrl': os.environ['VNPAY_RETURN_URL'].strip(),
        'vnp_IpAddr': str(ip_addr or '127.0.0.1')[:45],
        'vnp_CreateDate': datetime.now(VN_TZ).strftime('%Y%m%d%H%M%S'),
    }
    params['vnp_SecureHash'] = _sign(params, os.environ['VNPAY_HASH_SECRET'].strip())
    return _gateway_url() + '?' + urlencode(params, quote_via=quote_plus)


def verify_return(params):
    secret = os.environ.get('VNPAY_HASH_SECRET', '').strip()
    supplied = str(params.get('vnp_SecureHash', '')).strip()
    values = {key: value for key, value in params.items()
              if key not in ('vnp_SecureHash', 'vnp_SecureHashType')}
    return bool(secret and supplied and hmac.compare_digest(_sign(values, secret), supplied))
