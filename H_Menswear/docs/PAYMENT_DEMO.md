# Thanh toán mô phỏng

## Quy trình

1. Khách điền đầy đủ người nhận, số điện thoại, khu vực và địa chỉ. Máy chủ kiểm tra lại các trường, giá, voucher và tồn kho trước khi tạo hóa đơn.
2. Với COD, hệ thống tạo QR demo số tiền cọc 35.000đ. Với thanh toán toàn bộ, QR demo mang số tiền bằng tổng hóa đơn sau giảm giá.
3. QR chỉ chứa chuỗi nhận diện `H-MENSWEAR-DEMO|...`, không chứa số tài khoản và không phải QR chuyển khoản ngân hàng. Khách bấm **Xác nhận thanh toán mô phỏng** để hoàn tất bước demo.
4. Máy chủ ghi `payment_mode=simulation`, tạo mã giao dịch `SIM-...`, cập nhật trạng thái demo và hiển thị biên nhận theo dữ liệu trên hóa đơn. Mỗi biên nhận đều nêu rõ không có tiền thật được chuyển.

## Ghi nhận và báo cáo

- Đơn thanh toán đủ được lưu là `Đã thanh toán mô phỏng`; cọc COD lưu là `Đã cọc mô phỏng`. Khi đơn COD demo được giao, trạng thái vẫn là `Đã thanh toán mô phỏng`.
- Các báo cáo doanh thu hiện chỉ lấy trạng thái `Đã thanh toán`, nên đơn demo không bị tính là doanh thu thu thật. Điểm mua hàng cũng không cộng cho thanh toán demo.
- Checkout mới đặt `payment_mode=simulation`. Hóa đơn cũ giữ nguyên chế độ khi được tạo.
- Endpoint SePay và VNPay không xác nhận thanh toán thật trong bản này. `/payment/sepay/webhook` và `/payment/vnpay/ipn` trả HTTP 410.

## Lưu ý

Ảnh QR được tạo bởi dịch vụ QR bên ngoài từ chuỗi demo và cần kết nối Internet để tải. Nó chỉ để minh họa thao tác quét; ngay cả khi quét bằng ứng dụng camera/ngân hàng, QR không chứa thông tin nhận tiền. Không dùng biên nhận demo làm chứng từ kế toán hoặc bằng chứng ngân hàng đã nhận tiền.
