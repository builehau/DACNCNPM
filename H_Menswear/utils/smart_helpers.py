import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import barcode
from barcode.writer import ImageWriter
from flask import session

# 1. TẠO MÃ VẠCH (BARCODE) TỰ ĐỘNG
def generate_barcode(ma_sp):
    """Sinh mã vạch chuẩn Code128 từ Mã SP và lưu thành ảnh"""
    try:
        save_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images', 'barcodes')
        os.makedirs(save_path, exist_ok=True)
        
        code128 = barcode.get('code128', ma_sp, writer=ImageWriter())
        filename = code128.save(os.path.join(save_path, ma_sp))
        return f"/static/images/barcodes/{ma_sp}.png"
    except Exception as e:
        print("Lỗi tạo Barcode:", e)
        return None

# 2. GHI NHẬT KÝ HỆ THỐNG (AUDIT LOG)
def log_action(conn, ma_nv, hanh_dong, chi_tiet=""):
    """Lưu lại mọi thao tác và Tự động quét tìm đúng ID Nhân viên đang đăng nhập"""
    try:
        # Tự động dò tìm ID thật của nhân viên nếu ma_nv bị truyền sai hoặc mặc định
        if session.get('employee_id'):
            ma_nv = session.get('employee_id')
        elif session.get('admin_id'):
            ma_nv = session.get('admin_id')
        elif not ma_nv:
            ma_nv = 1 # Chỉ gán mặc định nếu không có ai đăng nhập (Tránh lỗi)
            
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ma_nv INTEGER NOT NULL, 
                hanh_dong TEXT NOT NULL,
                chi_tiet TEXT, 
                thoi_gian TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("INSERT INTO audit_logs (ma_nv, hanh_dong, chi_tiet) VALUES (?, ?, ?)", (ma_nv, hanh_dong, chi_tiet))
    except Exception as e:
        print("Lỗi Audit Log:", e)

# 3. GỬI EMAIL TỰ ĐỘNG
def send_order_email(to_email, ten_kh, ma_hd, trang_thai, custom_message=None):
    """Gửi email thông báo đơn hàng cho khách"""
    sender_email = os.environ.get("SMTP_EMAIL", "")
    sender_pass = os.environ.get("SMTP_APP_PASSWORD", "")
    if not sender_email or not sender_pass:
        # Email is optional; in-app notifications still work without SMTP credentials.
        return
    
    subject = f"Cập nhật đơn hàng #{ma_hd} - H-Menswear"
    order_message = custom_message or 'Đơn hàng #{} của bạn đã được cập nhật sang trạng thái: {}.'.format(ma_hd, trang_thai)
    body = f"Xin chào {ten_kh},\n{order_message}\nCảm ơn bạn đã mua sắm tại H-Menswear!"
    
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP(os.environ.get('SMTP_HOST', 'smtp.gmail.com'), int(os.environ.get('SMTP_PORT', '587')), timeout=10) as server:
            server.starttls()
            server.login(sender_email, sender_pass)
            server.send_message(msg)
    except Exception as e:
        print("Lỗi gửi Email:", e)
