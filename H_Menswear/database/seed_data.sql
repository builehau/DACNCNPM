
-- 1. Bảng Loại sản phẩm
INSERT INTO product_categories (ma_loai, ten_loai) VALUES
('SP001', 'Áo phông'),
('SP002', 'Áo sơ mi'),
('SP003', 'Áo polo'),
('SP004', 'Áo khoác'),
('SP005', 'Quần ngắn'),
('SP006', 'Quần dài');
-- 2. Bảng Nhà sản xuất
INSERT INTO manufacturers (ma_nsx, ten_nsx, quoc_gia, lien_he) VALUES

('NSX001', 'Canifa', 'USA', 'nike_contact@gmail.com'),
('NSX002', 'Yody', 'Germany', 'adidas_contact@gmail.com'),
('NSX003', 'Aristino', 'Germany', 'puma_contact@gmail.com'),
('NSX004', ' Biluxury', 'USA', 'vans_contact@gmail.com'),
('NSX005', ' Zara', 'South Korea', 'mlb_contact@gmail.com'),
('NSX006', 'Uniqlo', 'Italy', 'gucci_contact@gmail.com'),
('NSX007', 'Owen', 'France', 'lv_contact@gmail.com'),
('NSX008', 'Routine', 'Spain', 'balenciaga_contact@gmail.com'),
('NSX009', 'Coolmate', 'Vietnam', 'ananas_contact@gmail.com'),
('NSX010', '4MEN', 'Vietnam', '4men_contact@gmail.com');

-- 3. Bảng Khách hàng
INSERT INTO customers (ma_kh, ten_kh, sdt, email,password, dia_chi, loai_kh, diem_tich_luy) VALUES
('KH001', 'Nguyễn Văn Minh', '0912345678', 'minhnguyen@gmail.com','minh123', 'Hà Nội', 'VIP', 1000), 
('KH002', 'Trần Thị Huyền', '0987654321', 'huyentran@gmail.com','huyen123', 'TP. Hồ Chí Minh', 'Thường', 200), 
('KH003', 'Lê Văn Hùng', '0934567890', 'hunglv@gmail.com','hung123', 'Đà Nẵng', 'VIP', 1500), 
('KH004', 'Phạm Hoàng Lan', '0976543210', 'lanph@gmail.com','lan123','Hải Phòng', 'Thường', 300), 
('KH005', 'Đặng Thị Hoa', '0901234567', 'hoadt@gmail.com','hoa123', 'Huế', 'VIP', 2000), 
('KH006', 'Ngô Văn Kiên', '0962345678', 'kienngo@gmail.com','kien123', 'Cần Thơ', 'Thường', 100),
('KH007', 'Bùi Quốc Anh', '0911111111', 'quocanh@gmail.com','anh123', 'Hà Nội', 'Thường', 150),
('KH008', 'Phan Thị Mai', '0922222222', 'maiphan@gmail.com','mai123', 'TP. Hồ Chí Minh', 'VIP', 2500),
('KH009', 'Võ Minh Tâm', '0933333333', 'tamvo@gmail.com','tam123', 'Đà Nẵng', 'Thường', 400),
('KH010', 'Đỗ Thanh Tùng', '0944444444', 'tungdo@gmail.com','tung123', 'Nha Trang', 'VIP', 1800),
('KH011', 'Trịnh Gia Bảo', '0955555555', 'baotg@gmail.com','bao123', 'Hải Dương', 'Thường', 120),
('KH012', 'Lý Khánh Linh', '0966666666', 'linhly@gmail.com','linh123', 'Bình Dương', 'VIP', 3000),
('KH013', 'Huỳnh Công Đức', '0977777777', 'duchuynh@gmail.com','duc123', 'Quảng Nam', 'Thường', 250),
('KH014', 'Nguyễn Thảo Vy', '0988888888', 'thaovy@gmail.com','vy123', 'Vũng Tàu', 'VIP', 2200),
('KH015', 'Phạm Quốc Cường', '0999999999', 'cuongpham@gmail.com','cuong123', 'Bắc Ninh', 'Thường', 350),
('KH016', 'Trần Nhật Nam', '0901111222', 'namtran@gmail.com','nam123', 'Cần Thơ', 'VIP', 2700),
('KH017', 'Lê Phương Anh', '0912222333', 'phuonganh@gmail.com','anh456', 'Hà Nội', 'Thường', 180),
('KH018', 'Đinh Tuấn Kiệt', '0923333444', 'kietdinh@gmail.com','kiet123', 'TP. Hồ Chí Minh', 'VIP', 3200),
('KH019', 'Nguyễn Minh Khoa', '0934444555', 'khoamn@gmail.com','khoa123', 'Đồng Nai', 'Thường', 210),
('KH020', 'Vũ Hải Yến', '0945555666', 'yenvu@gmail.com','yen123', 'Huế', 'VIP', 2600);
-- Bảng Phân quyền
INSERT INTO permissions (chuc_vu, quyen) VALUES
('Quản lý', 'Toàn quyền'),
('NV xác nhận đơn', 'Chỉ xem, Xác nhận hoá đơn'),
('NV Kho', 'Chỉ xem, Chỉ xem sản phẩm và nhà sản xuất');

-- 4. Bảng Nhân sự
INSERT INTO employees (ma_nv, ten_nv, ma_chuc_vu, sdt, email) VALUES
('NV001', 'Nguyễn Thị Mai', 2, '0901234567', 'mai@gmail.com'),
('NV002', 'Bùi Lê Hậu', 1, '0902345678', 'hau@gmail.com'),
('NV003', 'Trần Minh Phong', 3, '0903456789', 'phong@gmail.com'),
('NV004', 'Đặng Quốc Hùng', 2, '0904567890', 'quochung@gmail.com'),
('NV005', 'Lê Thị Nhàn', 2, '0905678901', 'nhan@gmail.com');

-- 5. Bảng Sản phẩm
INSERT INTO products (ma_sp, ten_sp, loai_sp, mau_sac, size, gia_ban, so_luong, ma_vach, mo_ta, ma_nsx) VALUES
-- áo phông
('SP001', 'Áo phông basic trắng', 1, 'Trắng', 'M', 199000, 100, '1000000000001',
 'Áo phông cotton basic, mềm mại, thoáng mát.', 10),

('SP002', 'Áo phông basic đen', 1, 'Đen', 'L', 199000, 95, '1000000000002',
 'Áo phông màu đen dễ phối đồ, phù hợp mọi hoàn cảnh.', 10),

('SP003', 'Áo phông in hình', 1, 'Trắng', 'M', 229000, 80, '1000000000003',
 'Áo phông in graphic trẻ trung, phong cách năng động.', 9),

('SP004', 'Áo phông oversize', 1, 'Xám', 'XL', 249000, 70, '1000000000004',
 'Áo phông form rộng, phong cách streetwear.', 5),

('SP005', 'Áo phông thể thao', 1, 'Xanh', 'M', 219000, 85, '1000000000005',
 'Áo phông thể thao co giãn, thấm hút mồ hôi tốt.', 9),

('SP006', 'Áo phông cổ tròn', 1, 'Be', 'L', 189000, 110, '1000000000006',
 'Áo phông cổ tròn basic, phù hợp mặc hàng ngày.', 2),

('SP007', 'Áo phông cao cấp', 1, 'Đen', 'M', 299000, 60, '1000000000007',
 'Áo phông chất liệu cao cấp, form chuẩn, bền đẹp.', 3),

('SP008', 'Áo phông unisex', 1, 'Trắng', 'L', 209000, 90, '1000000000008',
 'Áo phông unisex phù hợp cả nam và nữ.', 10),

('SP009', 'Áo phông form rộng', 1, 'Nâu', 'XL', 239000, 75, '1000000000009',
 'Áo phông form rộng thoải mái, phong cách Hàn Quốc.', 6),

('SP010', 'Áo phông phối màu', 1, 'Xanh navy', 'M', 259000, 65, '1000000000010',
 'Áo phông phối màu nổi bật, phong cách hiện đại.', 8),
 -- áo sơ mi
 ('SP011', 'Áo sơ mi trắng công sở', 2, 'Trắng', 'M', 299000, 80, '1000000000011',
 'Áo sơ mi trắng lịch sự, phù hợp môi trường công sở.', 2),

('SP012', 'Áo sơ mi xanh nhạt', 2, 'Xanh nhạt', 'L', 319000, 75, '1000000000012',
 'Áo sơ mi màu xanh nhạt trẻ trung, dễ phối đồ.', 2),

('SP013', 'Áo sơ mi kẻ sọc', 2, 'Xanh sọc', 'M', 339000, 70, '1000000000013',
 'Áo sơ mi kẻ sọc phong cách Hàn Quốc.', 5),

('SP014', 'Áo sơ mi ngắn tay', 2, 'Trắng', 'M', 279000, 85, '1000000000014',
 'Áo sơ mi ngắn tay thoáng mát, phù hợp mùa hè.', 10),

('SP015', 'Áo sơ mi slimfit', 2, 'Đen', 'L', 359000, 60, '1000000000015',
 'Áo sơ mi form slimfit tôn dáng, lịch lãm.', 7),

('SP016', 'Áo sơ mi caro', 2, 'Đỏ caro', 'XL', 329000, 65, '1000000000016',
 'Áo sơ mi caro trẻ trung, phong cách casual.', 3),

('SP017', 'Áo sơ mi cao cấp', 2, 'Trắng', 'L', 399000, 50, '1000000000017',
 'Áo sơ mi chất liệu cao cấp, mềm mại, thoải mái.', 6),

('SP018', 'Áo sơ mi denim', 2, 'Xanh đậm', 'M', 379000, 55, '1000000000018',
 'Áo sơ mi denim cá tính, phù hợp đi chơi.', 5),

('SP019', 'Áo sơ mi họa tiết', 2, 'Họa tiết', 'M', 349000, 70, '1000000000019',
 'Áo sơ mi họa tiết nổi bật, phong cách thời trang.', 8),

('SP020', 'Áo sơ mi form rộng', 2, 'Be', 'XL', 289000, 90, '1000000000020',
 'Áo sơ mi form rộng thoải mái, phong cách hiện đại.', 10),
 -- áo polo
 ('SP021', 'Áo polo basic trắng', 3, 'Trắng', 'M', 259000, 90, '1000000000021',
 'Áo polo basic, thiết kế đơn giản, lịch sự.', 10),

('SP022', 'Áo polo đen', 3, 'Đen', 'L', 269000, 85, '1000000000022',
 'Áo polo màu đen dễ phối đồ, phù hợp nhiều hoàn cảnh.', 3),

('SP023', 'Áo polo thể thao', 3, 'Xanh', 'M', 279000, 80, '1000000000023',
 'Áo polo thể thao co giãn, thấm hút mồ hôi tốt.', 9),

('SP024', 'Áo polo kẻ sọc', 3, 'Xanh sọc', 'L', 299000, 70, '1000000000024',
 'Áo polo kẻ sọc trẻ trung, phong cách năng động.', 2),

('SP025', 'Áo polo cao cấp', 3, 'Trắng', 'XL', 349000, 60, '1000000000025',
 'Áo polo chất liệu cao cấp, mềm mại, thoáng khí.', 6),

('SP026', 'Áo polo form slimfit', 3, 'Đen', 'M', 319000, 75, '1000000000026',
 'Áo polo slimfit tôn dáng, phong cách hiện đại.', 7),

('SP027', 'Áo polo phối màu', 3, 'Xanh navy', 'L', 329000, 65, '1000000000027',
 'Áo polo phối màu nổi bật, thời trang.', 5),

('SP028', 'Áo polo cổ bẻ', 3, 'Be', 'M', 289000, 85, '1000000000028',
 'Áo polo cổ bẻ cổ điển, phù hợp đi làm và đi chơi.', 2),

('SP029', 'Áo polo họa tiết', 3, 'Họa tiết', 'XL', 339000, 70, '1000000000029',
 'Áo polo họa tiết độc đáo, phong cách trẻ trung.', 8),

('SP030', 'Áo polo unisex', 3, 'Xám', 'L', 299000, 90, '1000000000030',
 'Áo polo unisex phù hợp cả nam và nữ.', 10),  -- ✅ thêm dấu phẩy

-- áo khoác
('SP031', 'Áo khoác gió basic', 4, 'Đen', 'L', 499000, 70, '1000000000031',
 'Áo khoác gió nhẹ, chống nước, phù hợp thời tiết se lạnh.', 10),

('SP032', 'Áo khoác bomber', 4, 'Xanh rêu', 'M', 599000, 60, '1000000000032',
 'Áo khoác bomber phong cách trẻ trung, năng động.', 5),

('SP033', 'Áo khoác denim', 4, 'Xanh đậm', 'L', 650000, 55, '1000000000033',
 'Áo khoác denim cá tính, phù hợp phong cách streetwear.', 5),

('SP034', 'Áo khoác hoodie', 4, 'Xám', 'XL', 450000, 80, '1000000000034',
 'Áo khoác hoodie giữ ấm tốt, thoải mái khi mặc.', 10),

('SP035', 'Áo khoác dù thể thao', 4, 'Đen', 'M', 520000, 75, '1000000000035',
 'Áo khoác thể thao chống gió, nhẹ và bền.', 9),

('SP036', 'Áo khoác dạ', 4, 'Nâu', 'XL', 750000, 40, '1000000000036',
 'Áo khoác dạ cao cấp, giữ ấm tốt mùa đông.', 6),

('SP037', 'Áo khoác kaki', 4, 'Be', 'L', 580000, 65, '1000000000037',
 'Áo khoác kaki form đứng, lịch lãm.', 7),

('SP038', 'Áo khoác phao', 4, 'Đen', 'XL', 820000, 50, '1000000000038',
 'Áo khoác phao siêu nhẹ, giữ nhiệt tốt.', 1),

('SP039', 'Áo khoác cardigan', 4, 'Xám', 'M', 430000, 70, '1000000000039',
 'Áo khoác cardigan nhẹ nhàng, phong cách Hàn Quốc.', 8),

('SP040', 'Áo khoác blazer', 4, 'Đen', 'L', 690000, 55, '1000000000040',
 'Áo khoác blazer lịch sự, phù hợp công sở.', 3),
 -- quần ngắn
 ('SP041', 'Quần short thể thao', 5, 'Đen', 'M', 199000, 120, '1000000000041',
 'Quần short thể thao co giãn, thoáng mát, phù hợp vận động.', 9),

('SP042', 'Quần short kaki', 5, 'Be', 'L', 249000, 95, '1000000000042',
 'Quần short kaki thoải mái, phù hợp đi chơi.', 2),

('SP043', 'Quần short jean', 5, 'Xanh', 'M', 279000, 85, '1000000000043',
 'Quần short jean trẻ trung, phong cách năng động.', 5),

('SP044', 'Quần short basic', 5, 'Xám', 'L', 189000, 110, '1000000000044',
 'Quần short basic dễ mặc, phù hợp hàng ngày.', 10),

('SP045', 'Quần short thể thao cao cấp', 5, 'Đen', 'XL', 299000, 70, '1000000000045',
 'Quần short thể thao cao cấp, thấm hút mồ hôi tốt.', 9),

('SP046', 'Quần short lưng thun', 5, 'Xanh navy', 'M', 219000, 100, '1000000000046',
 'Quần short lưng thun co giãn, thoải mái khi mặc.', 3),

('SP047', 'Quần short cargo', 5, 'Xanh rêu', 'L', 329000, 65, '1000000000047',
 'Quần short cargo nhiều túi, phong cách cá tính.', 7),

('SP048', 'Quần short unisex', 5, 'Trắng', 'M', 209000, 105, '1000000000048',
 'Quần short unisex phù hợp cả nam và nữ.', 10),

('SP049', 'Quần short họa tiết', 5, 'Họa tiết', 'XL', 259000, 80, '1000000000049',
 'Quần short họa tiết nổi bật, phong cách trẻ trung.', 8),

('SP050', 'Quần short thể thao nhẹ', 5, 'Xám', 'L', 189000, 115, '1000000000050',
 'Quần short nhẹ, thoáng khí, phù hợp tập luyện.', 9),
 
 -- quần dài
 
 ('SP051', 'Quần dài kaki slimfit', 6, 'Be', 'L', 399000, 80, '1000000000051',
 'Quần kaki form slimfit, phù hợp đi làm và đi chơi.', 7),

('SP052', 'Quần jean xanh đậm', 6, 'Xanh đậm', 'M', 499000, 70, '1000000000052',
 'Quần jean bền đẹp, phong cách hiện đại.', 5),

('SP053', 'Quần tây công sở', 6, 'Đen', 'L', 420000, 65, '1000000000053',
 'Quần tây lịch sự, phù hợp môi trường công sở.', 3),

('SP054', 'Quần jogger thể thao', 6, 'Xám', 'M', 350000, 90, '1000000000054',
 'Quần jogger co giãn, phong cách năng động.', 9),

('SP055', 'Quần kaki basic', 6, 'Nâu', 'XL', 379000, 75, '1000000000055',
 'Quần kaki basic dễ mặc, phù hợp hàng ngày.', 2),

('SP056', 'Quần jean slimfit', 6, 'Xanh', 'L', 520000, 60, '1000000000056',
 'Quần jean slimfit tôn dáng, phong cách trẻ trung.', 5),

('SP057', 'Quần thể thao dài', 6, 'Đen', 'M', 300000, 100, '1000000000057',
 'Quần thể thao thoải mái, phù hợp tập luyện.', 9),

('SP058', 'Quần tây cao cấp', 6, 'Xám', 'L', 480000, 55, '1000000000058',
 'Quần tây cao cấp, chất liệu mềm mại, lịch lãm.', 6),

('SP059', 'Quần jogger unisex', 6, 'Be', 'M', 360000, 85, '1000000000059',
 'Quần jogger unisex, phù hợp cả nam và nữ.', 10),

('SP060', 'Quần kaki form rộng', 6, 'Xanh rêu', 'XL', 410000, 70, '1000000000060',
 'Quần kaki form rộng, phong cách hiện đại.', 7);
-- 6. Bảng Kho hàng
INSERT INTO warehouses (ma_kho, vi_tri_kho, ma_sp, so_luong_ton) VALUES
('KHO001', 'Hà Nội', 1, 30),
('KHO002', 'TP. Hồ Chí Minh', 1, 20),
('KHO001', 'Hà Nội', 2, 15),
('KHO002', 'TP. Hồ Chí Minh', 2, 15),
('KHO001', 'Hà Nội', 3, 10),
('KHO002', 'TP. Hồ Chí Minh', 3, 10),
('KHO001', 'Hà Nội', 4, 5),
('KHO002', 'TP. Hồ Chí Minh', 4, 5),
('KHO001', 'Hà Nội', 5, 12),
('KHO002', 'TP. Hồ Chí Minh', 5, 13);

-- 18. Bảng Giỏ hàng
INSERT INTO carts (ma_kh, tong_tien, trang_thai) VALUES
(1, 3500000, 'Đang xử lý'),
(2, 1200000, 'Đang xử lý'),
(3, 1500000, 'Đã thanh toán'),
(4, 1200000, 'Đang xử lý'),
(5, 5000000, 'Đang xử lý'),
(6, 2500000, 'Đã thanh toán'),
(1, 4000000, 'Đang xử lý'),
(2, 1600000, 'Đang xử lý'),
(3, 3000000, 'Đã thanh toán');

-- 19. Bảng Chi tiết giỏ hàng
INSERT INTO cart_details (ma_gh, ma_sp, so_luong, gia_ban,size) VALUES
(1, 1, 1, 3500000,'M'),
(2, 2, 1, 1200000,'L'),
(3, 3, 1, 1500000,'XL'),
(4, 4, 1, 1500000,'M'),
(5, 5, 2, 1600000,'L'),
(6, 6, 1, 800000,'M'),
(1, 7, 1, 3800000,'L'),
(2, 8, 1, 2500000,'XL'),
(3, 9, 1, 1500000,'M'),
(4, 10, 1, 5000000,'L'),
(5, 11, 1, 2200000,'M'),
(6, 12, 1, 2700000,'L'),
(1, 13, 1, 3400000,'XL');


-- 11. Bảng Hóa đơn

INSERT INTO invoices 
(ma_hd, ngay_lap, ma_kh, ma_gh, tong_tien, trang_thai, phuong_thuc_tt, loai_hoa_don, ma_nv) 
VALUES
('HD001','2024-11-20 10:30:00',1,1,7000000,'Đã thanh toán','COD','Ship COD',1),
('HD002','2024-11-21 14:00:00',2,2,1200000,'Đã thanh toán','Chuyển khoản','Bank',4),
('HD003','2024-11-22 16:00:00',3,3,1500000,'Chờ thanh toán','Chuyển khoản','Bank',1),
('HD004','2024-11-23 12:00:00',4,4,1200000,'Đã thanh toán','Chuyển khoản','Bank',5),
('HD005','2024-11-24 14:30:00',5,5,5000000,'Chờ thanh toán','COD','Ship COD',4),
('HD006','2024-11-25 16:00:00',6,6,2500000,'Đã thanh toán','Chuyển khoản','Bank',1),
('HD007','2024-11-26 10:00:00',1,1,4000000,'Chờ thanh toán','COD','Ship COD',5),
('HD008','2024-11-27 09:30:00',2,2,1600000,'Chờ thanh toán','Chuyển khoản','Bank',4),
('HD009','2024-11-27 15:00:00',3,3,3000000,'Đã thanh toán','Chuyển khoản','Bank',1),
('HD010','2024-12-05 09:15:00',4,4,5000000,'Đã thanh toán','Chuyển khoản','Bank',2),
('HD011','2024-12-20 14:45:00',5,5,6100000,'Đã thanh toán','Chuyển khoản','Bank',3),
('HD012','2025-01-03 11:00:00',2,2,3800000,'Chờ thanh toán','Chuyển khoản','Bank',4),
('HD013','2025-01-18 16:20:00',1,1,7400000,'Đã thanh toán','COD','Ship COD',5),
('HD014','2025-02-02 13:30:00',6,6,2700000,'Đã thanh toán','Chuyển khoản','Bank',1),
('HD015','2025-02-14 18:10:00',3,3,6000000,'Chờ thanh toán','Chuyển khoản','Bank',2),
('HD016','2025-03-01 10:05:00',4,4,4200000,'Đã thanh toán','Chuyển khoản','Bank',3),
('HD017','2025-03-15 15:40:00',2,2,3100000,'Đã thanh toán','COD','Ship COD',4),
('HD018','2025-04-10 09:50:00',5,5,8000000,'Chờ thanh toán','Chuyển khoản','Bank',1),
('HD019','2025-05-22 17:30:00',1,1,2900000,'Đã thanh toán','Chuyển khoản','Bank',5),
('HD020','2025-06-30 20:00:00',6,6,9500000,'Đã thanh toán','Chuyển khoản','Bank',2),
('HD021','2023-01-15 10:00:00',1,1,3500000,'Đã thanh toán','COD','Ship COD',1),
('HD022','2023-03-22 14:30:00',2,2,6400000,'Đã thanh toán','Chuyển khoản','Bank',4),
('HD023','2023-06-10 16:45:00',3,3,4200000,'Đã thanh toán','Chuyển khoản','Bank',2),
('HD024','2023-09-05 11:20:00',4,4,7800000,'Đã thanh toán','Chuyển khoản','Bank',3),
('HD025','2023-12-18 19:10:00',5,5,5000000,'Chờ thanh toán','COD','Ship COD',5),
('HD026','2026-01-08 09:30:00',6,6,2900000,'Đã thanh toán','Chuyển khoản','Bank',1),
('HD027','2026-02-14 15:00:00',1,1,7000000,'Đã thanh toán','Chuyển khoản','Bank',2),
('HD028','2026-04-20 17:40:00',3,3,3800000,'Chờ thanh toán','Chuyển khoản','Bank',4),
('HD029','2026-07-11 12:10:00',2,2,8400000,'Đã thanh toán','COD','Ship COD',5),
('HD030','2026-11-25 18:25:00',4,4,9500000,'Đã thanh toán','Chuyển khoản','Bank',3);
-- 12. Bảng Chi tiết hóa đơn
INSERT INTO invoice_details (ma_hd, ma_sp, so_luong, gia_ban,size) VALUES
(1, 1, 2, 3500000,'M'),
(2, 2, 1, 1200000,'L'),
(3, 3, 1, 1500000,'XL'),
(4, 4, 1, 1500000,'M'),
(5, 5, 2, 1600000,'L'),
(6, 6, 1, 800000,'M'),
(7, 7, 1, 3800000,'L'),
(8, 8, 1, 2500000,'XL'),
(9, 9, 1, 1500000,'M'),
-- HD010
(10, 10, 1, 5000000,'L'),

-- HD011
(11, 5, 2, 1600000,'M'),
(11, 6, 1, 2900000,'L'),

-- HD012
(12, 7, 1, 3800000,'M'),

-- HD013
(13, 1, 1, 3500000,'M'),
(13, 7, 1, 3800000,'L'),

-- HD014
(14, 12, 1, 2700000,'L'),

-- HD015
(15, 2, 1, 4200000,'M'),
(15, 9, 1, 1500000,'XL'),

-- HD016
(16, 11, 1, 2200000,'M'),
(16, 13, 1, 2000000,'L'),

-- HD017
(17, 14, 1, 3100000,'M'),

-- HD018
(18, 10, 1, 5000000,'L'),
(18, 1, 1, 3000000,'M'),

-- HD019
(19, 6, 1, 2900000,'L'),

-- HD020
(20, 7, 2, 3800000,'L'),
(20, 3, 1, 1900000,'M'),
-- HD021
(21, 1, 1, 3500000,'M'),

-- HD022
(22, 5, 2, 1600000,'L'),
(22, 6, 1, 3200000,'M'),

-- HD023
(23, 2, 1, 4200000,'L'),

-- HD024
(24, 7, 2, 3800000,'L'),

-- HD025
(25, 10, 1, 5000000,'L'),
-- HD026
(26, 6, 1, 2900000,'L'),

-- HD027
(27, 1, 1, 3500000,'M'),
(27, 11, 1, 3500000,'L'),

-- HD028
(28, 7, 1, 3800000,'L'),

-- HD029
(29, 2, 2, 4200000,'M'),

-- HD030
(30, 7, 2, 3800000,'L'),
(30, 3, 1, 1900000,'M');


-- Thêm thông tin đăng nhập cho nhân viên
INSERT INTO employee_login (id_nv, email, password) VALUES
(1, 'mai@gmail.com', 'mai123'),
(2, 'hau@gmail.com', 'hau456'),
(3, 'phong@gmail.com', 'phong789'),
(4, 'hung@gmail.com', 'hung101'),
(5, 'nhan@gmail.com', 'nhan102');



