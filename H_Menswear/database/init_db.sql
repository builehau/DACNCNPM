PRAGMA foreign_keys = ON;

-- 1. Bảng Loại sản phẩm
CREATE TABLE product_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_loai TEXT NOT NULL,
    ten_loai TEXT NOT NULL
);

-- 2. Bảng Nhà sản xuất
CREATE TABLE manufacturers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_nsx TEXT NOT NULL,
    ten_nsx TEXT NOT NULL,
    quoc_gia TEXT,
    lien_he TEXT
);

-- 3. Bảng Khách hàng
CREATE TABLE customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_kh TEXT NOT NULL,
    ten_kh TEXT NOT NULL,
    sdt TEXT,
    email TEXT,
    password TEXT NOT NULL,
    dia_chi TEXT,
    loai_kh TEXT CHECK(loai_kh IN ('VIP', 'Thường')) NOT NULL,
    diem_tich_luy INTEGER DEFAULT 0
);

CREATE TABLE customer_sequence (
    current_number INTEGER NOT NULL
);

INSERT INTO customer_sequence (current_number) VALUES (0);

-- 4. Phân quyền
CREATE TABLE permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chuc_vu TEXT CHECK(chuc_vu IN ('Quản lý', 'NV xác nhận đơn', 'NV Kho')) NOT NULL,
    quyen TEXT NOT NULL
);

CREATE INDEX idx_permissions_chucvu ON permissions(chuc_vu);

-- 5. Nhân viên
CREATE TABLE employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_nv TEXT NOT NULL,
    ten_nv TEXT NOT NULL,
    ma_chuc_vu INTEGER NOT NULL,
    sdt TEXT,
    email TEXT,
    FOREIGN KEY (ma_chuc_vu) REFERENCES permissions(id)
);

CREATE INDEX idx_employees_manv ON employees(ma_nv);

-- 6. Sản phẩm
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sp TEXT NOT NULL,
    hinh_anh TEXT,
    ten_sp TEXT NOT NULL,
    loai_sp INTEGER NOT NULL,
    mau_sac TEXT,
    size TEXT,
    gia_ban INTEGER NOT NULL,
    so_luong INTEGER NOT NULL,
    ma_vach TEXT,
    mo_ta TEXT,
    ma_nsx INTEGER NOT NULL,
    FOREIGN KEY (loai_sp) REFERENCES product_categories(id),
    FOREIGN KEY (ma_nsx) REFERENCES manufacturers(id)
);

-- 7. Kho
CREATE TABLE IF NOT EXISTS product_stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    size TEXT NOT NULL,
    so_luong INTEGER NOT NULL DEFAULT 0,
    UNIQUE(product_id, size),
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS product_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    hinh_anh TEXT NOT NULL,
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_kho TEXT NOT NULL,
    vi_tri_kho TEXT,
    ma_sp INTEGER NOT NULL,
    so_luong_ton INTEGER NOT NULL,
    FOREIGN KEY (ma_sp) REFERENCES products(id)
);

-- 8. Lịch sử giá
CREATE TABLE price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sp INTEGER NOT NULL,
    gia_ban INTEGER NOT NULL,
    ngay_cap_nhat DATETIME NOT NULL,
    FOREIGN KEY (ma_sp) REFERENCES products(id) ON DELETE CASCADE
);

-- 9. Giỏ hàng
CREATE TABLE carts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_kh INTEGER NOT NULL,
    tong_tien INTEGER NOT NULL,
    trang_thai TEXT CHECK(trang_thai IN ('Đang xử lý', 'Đã thanh toán')) NOT NULL,
    FOREIGN KEY (ma_kh) REFERENCES customers(id)
);

-- 10. Chi tiết giỏ hàng
CREATE TABLE cart_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_gh INTEGER NOT NULL,
    ma_sp INTEGER NOT NULL,
    so_luong INTEGER NOT NULL,
    gia_ban INTEGER NOT NULL,
    size TEXT NOT NULL,
    FOREIGN KEY (ma_gh) REFERENCES carts(id),
    FOREIGN KEY (ma_sp) REFERENCES products(id) ON DELETE CASCADE
);

-- 11. Hóa đơn
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_hd TEXT NOT NULL UNIQUE,
    ngay_lap TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    ma_kh INTEGER NOT NULL,
    ma_gh INTEGER NOT NULL,
    tong_tien INTEGER NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'Chờ thanh toán',
    payment_status TEXT NOT NULL DEFAULT 'Chưa thanh toán',
    paid_at TIMESTAMP,
    trang_thai_truoc_huy TEXT,
    phuong_thuc_tt TEXT CHECK(phuong_thuc_tt IN ('COD', 'Chuyển khoản')) NOT NULL,
    loai_hoa_don TEXT CHECK(loai_hoa_don IN ('Ship COD', 'Bank')) NOT NULL,
    ma_nv INTEGER NOT NULL,
    FOREIGN KEY (ma_kh) REFERENCES customers(id),
    FOREIGN KEY (ma_gh) REFERENCES carts(id),
    FOREIGN KEY (ma_nv) REFERENCES employees(id)
);

CREATE TABLE invoice_sequence (
    current_number INTEGER NOT NULL
);

INSERT INTO invoice_sequence (current_number) VALUES (0);

-- 12. Chi tiết hóa đơn
CREATE TABLE invoice_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_hd INTEGER NOT NULL,
    ma_sp INTEGER NOT NULL,
    so_luong INTEGER NOT NULL,
    gia_ban INTEGER NOT NULL,
    size TEXT NOT NULL,
    gia_nhap INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (ma_hd) REFERENCES invoices(id),
    FOREIGN KEY (ma_sp) REFERENCES products(id)
);

-- 13. Login nhân viên
CREATE TABLE employee_login (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_nv INTEGER NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    FOREIGN KEY (id_nv) REFERENCES employees(id) ON DELETE CASCADE
);

-- 14. Yêu thích
CREATE TABLE favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_kh INTEGER NOT NULL,
    ma_sp INTEGER NOT NULL,
    ngay_them TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(ma_kh, ma_sp),
    FOREIGN KEY (ma_kh) REFERENCES customers(id) ON DELETE CASCADE,
    FOREIGN KEY (ma_sp) REFERENCES products(id) ON DELETE CASCADE
);


-- 1. Thêm cột Giá Nhập vào Sản phẩm để tính Lợi Nhuận Gộp
ALTER TABLE products ADD COLUMN gia_nhap INTEGER DEFAULT 0;

-- 2. Bảng Nhật ký Giám sát (Audit Logs)
CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_nv INTEGER NOT NULL,
    hanh_dong TEXT NOT NULL,
    chi_tiet TEXT,
    thoi_gian TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ma_nv) REFERENCES employees(id)
);

-- 3. Bảng Voucher tự động (Smart Coupons)
CREATE TABLE vouchers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_voucher TEXT NOT NULL UNIQUE,
    loai_giam TEXT CHECK(loai_giam IN ('Phần trăm', 'Tiền mặt')),
    gia_tri INTEGER NOT NULL,
    don_toi_thieu INTEGER DEFAULT 0,
    so_luong INTEGER DEFAULT 100,
    ngay_het_han DATETIME
);

-- Bảng lưu Thông báo từ Admin gửi cho Khách
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Bảng lưu Kho Voucher của Khách (Tránh 1 khách lưu 1 mã nhiều lần)
CREATE TABLE IF NOT EXISTS customer_vouchers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    voucher_id INTEGER NOT NULL,
    is_used INTEGER DEFAULT 0,
    saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(customer_id, voucher_id)
);