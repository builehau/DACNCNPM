"""SePay/VietQR settings for direct bank-transfer checkout.

Transfers are considered paid only after the authenticated SePay webhook is
received; returning to the QR page or pressing a button never confirms payment.
"""
import os
from urllib.parse import urlencode


# SHOP OWNER CONFIG: change SEPAY_BANK_ACCOUNT and SEPAY_BANK_CODE in the
# hosting provider's environment settings when the linked receiving account changes.
# Never paste a webhook secret/API key into this source file or a template.
DEFAULT_BANK_ACCOUNT = '04102005000'
DEFAULT_BANK_CODE = 'MB'


def bank_account():
    return os.environ.get('SEPAY_BANK_ACCOUNT', DEFAULT_BANK_ACCOUNT).strip()


def bank_code():
    return os.environ.get('SEPAY_BANK_CODE', DEFAULT_BANK_CODE).strip()


def bank_display_name():
    return {'MB': 'MB Bank', 'MBBANK': 'MB Bank', 'TCB': 'Techcombank', 'VCB': 'Vietcombank'}.get(bank_code().upper(), bank_code())


def sepay_is_configured():
    return bool(bank_account() and webhook_api_key() and webhook_is_enabled())


def webhook_is_enabled():
    return os.environ.get('SEPAY_WEBHOOK_ENABLED', '').strip().lower() in ('1', 'true', 'yes')


def webhook_api_key():
    # Copy the SePay API Key into SEPAY_WEBHOOK_API_KEY in server environment.
    return os.environ.get('SEPAY_WEBHOOK_API_KEY', '').strip()


def make_qr_url(amount, payment_code):
    # The amount and transfer description are generated per order. Customers scan
    # this VietQR-compatible bank transfer code; the verified SePay webhook, not
    # the QR image or the return page, confirms that money reached the account.
    params = {
        'acc': bank_account(),
        'bank': bank_code(),
        'amount': str(int(amount)),
        'des': str(payment_code)[:25],
    }
    account_name = os.environ.get('SEPAY_ACCOUNT_NAME', '').strip()
    if account_name:
        params['name'] = account_name
    return 'https://vietqr.app/img?' + urlencode(params)
