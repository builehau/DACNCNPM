# H-Menswear

Website bán hàng và quản lý cửa hàng thời trang nam, dùng Flask, SQLite, HTML/CSS và JavaScript.

## Chạy cục bộ

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Mở `http://127.0.0.1:5000`. Khi khởi động, ứng dụng tự chạy migration SQLite để bổ sung schema cần thiết và chuẩn hóa tồn kho size. Hãy sao lưu `database/store.db` trước lần chạy bản cập nhật đầu tiên.

## Chức năng đã có

- Cửa hàng thích ứng với điện thoại và máy tính, danh mục, bộ lọc, tìm kiếm và phân trang.
- Đề xuất sản phẩm theo lịch sử xem, thời gian xem, tìm kiếm, thương hiệu, danh mục, yêu thích và đơn đã thanh toán; kết quả cá nhân hóa được xếp trước phần còn lại của danh mục.
- Trợ lý tư vấn theo danh mục, phối đồ bổ trợ, ngân sách, size tham khảo, bán chạy, tìm kiếm, yêu thích, mùa lạnh và trang phục đi làm; lịch sử trò chuyện được tách theo tài khoản/phiên, admin chỉ xem xu hướng tổng hợp.
- Giỏ hàng và đặt hàng kiểm tra giá, size, tồn kho, voucher, địa chỉ người nhận và tổng tiền ở máy chủ; trừ/hoàn tồn kho trong transaction.
- Checkout có hai luồng mô phỏng: COD xác nhận cọc demo 35.000đ và thanh toán toàn bộ theo tổng tiền sau voucher. QR demo, nút xác nhận và biên nhận giữ quy trình gần với thật nhưng không chuyển hoặc xác nhận tiền ngân hàng.
- Giao hàng hiển thị khoảng ngày ước tính theo vùng tính từ kho Hà Nội. Khách hàng có điểm tích lũy theo số tiền đã thanh toán và số đơn mua lại.
- Barcode Code128 là mã định danh sản phẩm có thể quét để tra cứu trong trang quản lý kho; QR demo riêng theo đơn không phải mã nhận tiền ngân hàng.
- Thống kê sản phẩm được yêu thích, bán chạy, tìm nhiều và thương hiệu có tín hiệu quan tâm; admin xem lượt xem/tìm/thích/bán, gợi ý nhập thêm hoặc ưu tiên đẩy tồn.
- Trợ lý quản trị trả lời theo dữ liệu đơn đã thanh toán, doanh thu tháng/quý/năm, khách chi tiêu cao, nhân viên có doanh thu cao và tín hiệu nên nhập/giảm nhập; các câu trả lời về nhân viên được ghi rõ là xếp hạng theo doanh số, không thay đánh giá hiệu suất tổng thể.
- Giao diện dùng Black Ops One, EB Garamond và Courier New; nền trắng với đen, xám, burgundy, cobalt blue và champagne gold làm màu nhấn. Menu có nút đổi sáng/tối và VI/EN, lựa chọn được lưu trong trình duyệt.
- Quản lý sản phẩm, giá vốn, tồn kho theo size, đơn hàng, voucher, nhân viên, khách hàng, doanh thu, báo cáo và tín hiệu nhu cầu nhập hàng. Quản lý có thể cấp/khóa quyền trang theo thời hạn.
- Giá vốn lịch sử chưa có trong dữ liệu cũ được giữ là chưa biết; báo cáo không tự lấy giá vốn hiện tại để giả định lợi nhuận quá khứ.

## Thanh toán mô phỏng

Checkout không kết nối SePay, VNPay hoặc ngân hàng. Khách xem QR demo rồi chủ động bấm **Xác nhận thanh toán mô phỏng**; hệ thống ghi trạng thái demo, không ghi doanh thu thực và không cộng điểm mua hàng. Chi tiết: [docs/PAYMENT_DEMO.md](docs/PAYMENT_DEMO.md). Các endpoint webhook cũ từ chối xác nhận giao dịch để tránh nhận nhầm tiền thật.

## Ảnh sản phẩm

Tất cả 60 SKU hiện có ảnh tham khảo theo danh mục. Ảnh lấy từ URL CDN của Pexels theo lựa chọn tạm thời của chủ shop; chúng không xác nhận đúng màu/họa tiết của từng SKU. Xem [docs/PRODUCT_IMAGES.md](docs/PRODUCT_IMAGES.md) để biết nguồn và thay ảnh bằng hình sản phẩm thật.

## Phần thử đồ

Trang chi tiết hỗ trợ tải ảnh hoặc mở camera để ướm ảnh sản phẩm dạng lớp phủ 2D có thể chỉnh vị trí/kích thước. Ảnh xử lý ngay trong trình duyệt; đây chưa phải mô phỏng 3D chính xác và không thay thế bảng size.

## Kiểm tra đã thực hiện

Bản cập nhật có luồng đặt hàng, QR demo, xác nhận demo và biên nhận; đây không phải tích hợp thanh toán thật. Muốn nhận tiền thật trong tương lai, cần dùng cổng thanh toán có merchant account, webhook HTTPS và kiểm thử đối soát riêng trước khi mở bán.
