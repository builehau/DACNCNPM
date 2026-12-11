(() => {
    const translations = {
        'Trang Chủ':'Home', 'Sản Phẩm':'Products', 'Sản phẩm':'Products', 'Bộ sưu tập':'Collections', 'Bộ Sưu Tập':'Collections',
        'Liên Hệ':'Contact', 'Liên hệ':'Contact', 'Ưu đãi':'Offers', 'Ưu Đãi / Khuyến Mãi':'Offers & promotions',
        'Sản Phẩm Yêu Thích':'Favorites', 'Yêu Thích':'Favorites', 'Yêu thích':'Favorites', 'Giỏ hàng':'Shopping bag',
        'Đăng nhập':'Sign in', 'Đăng Nhập':'Sign in', 'Đăng xuất':'Sign out', 'ĐĂNG XUẤT':'SIGN OUT',
        'Tất cả sản phẩm':'All products', 'Tất Cả Sản Phẩm':'All products', 'DANH MỤC':'CATEGORIES',
        'TÌM KIẾM':'SEARCH', 'Nhập tên sản phẩm...':'Search products...', 'SẮP XẾP':'SORT BY',
        'Mặc định':'Recommended for you', 'Mới nhất':'Newest', 'Giá: Thấp đến Cao':'Price: low to high', 'Giá: Cao đến Thấp':'Price: high to low',
        'DANH MỤC':'CATEGORIES', 'THƯƠNG HIỆU':'BRAND', 'MÀU SẮC':'COLOR', 'Tất cả':'All',
        'Tất cả sản phẩm':'All products', 'XÓA BỘ LỌC':'CLEAR FILTERS', 'TẢI LẠI':'RELOAD',
        'XEM CHI TIẾT':'VIEW DETAILS', 'Hết hàng':'Out of stock', 'Chỉ còn':'Only', 'SP':'left',
        'THƯƠNG HIỆU ĐỐI TÁC':'PARTNER BRANDS', 'THƯƠNG HIỆU ĐƯỢC QUAN TÂM NHIỀU':'MOST DISCOVERED BRANDS',
        'GỢI Ý TRANG PHỤC':'STYLE EDIT', 'Khám phá ngay':'Explore now', 'KHÁM PHÁ NGAY':'EXPLORE NOW',
        'XEM TẤT CẢ':'VIEW ALL', 'MUA NGAY':'SHOP NOW', 'MUA BỘ SƯU TẬP':'SHOP THE COLLECTION',
        'TRỢ LÝ PHỐI ĐỒ':'STYLE ASSISTANT', 'TRỢ LÝ QUẢN TRỊ':'ADMIN ASSISTANT', 'Xóa lịch sử':'Clear history',
        'Bán chạy':'Best sellers', 'Đi làm':'Workwear', 'Mùa lạnh':'Cold weather', 'Ít được quan tâm':'Low interest',
        'GỬI YÊU CẦU':'SEND', 'ĐANG TRA CỨU...':'SEARCHING...', 'Chiều cao (cm)':'Height (cm)', 'Cân nặng (kg)':'Weight (kg)',
        'Tên sản phẩm':'Product name', 'Thương hiệu':'Brand', 'Giá':'Price', 'Số lượng':'Quantity', 'Tổng cộng':'Total',
        'Tiếp tục mua sắm':'Continue shopping', 'Thanh toán':'Checkout', 'Đặt hàng':'Place order',
        'THÔNG TIN GIAO HÀNG':'DELIVERY DETAILS', 'Thông tin giao hàng':'Delivery details', 'Họ và tên':'Full name',
        'Số điện thoại':'Phone number', 'Địa chỉ giao hàng':'Delivery address', 'Tỉnh/Thành phố':'Province/City',
        'Quận/Huyện':'District', 'Phường/Xã':'Ward', 'Ghi chú':'Note', 'Dự kiến giao hàng':'Estimated delivery',
        'Thanh toán khi nhận hàng':'Cash on delivery', 'Chuyển khoản ngân hàng':'Bank transfer', 'Thanh toán QR':'QR payment',
        'Thời trang nam':'Menswear', 'Sản phẩm phù hợp được ưu tiên trước, toàn bộ mặt hàng vẫn nằm trong danh sách.':'Relevant products appear first. The full catalog remains available.',
        'Nhu cầu khách hàng & tồn kho':'Customer demand & inventory', 'Tín hiệu theo sản phẩm':'Product demand signals',
        'Từ khóa tìm kiếm phổ biến':'Popular search terms', 'Thương hiệu được quan tâm':'Brands customers follow',
        'Cân nhắc nhập':'Consider restocking', 'Đẩy tồn':'Move excess stock', 'Theo dõi / thiếu dữ liệu':'Monitor / more data needed',
        'Khách hỏi trợ lý phối đồ':'Customer stylist questions', 'Tất cả':'All', 'Đơn tuần này':'This week', 'Lượt xem':'Views', 'Tìm kiếm':'Searches',
        'Yêu thích':'Favorites', 'Đã bán':'Sold', 'Tồn':'Stock', 'Gợi ý':'Recommendation', 'Sản phẩm':'Products',
        'Nhân viên':'Employees', 'Khách hàng':'Customers', 'Đơn hàng':'Orders', 'Doanh thu':'Revenue', 'Vận hành':'Operations',
        'Khuyến mãi':'Promotions', 'Nhật ký':'Audit log', 'Tổng quan':'Overview', 'Nhu cầu & xu hướng':'Demand & trends',
        'Xem thêm':'See more', 'Quay lại':'Back', 'Lưu thay đổi':'Save changes', 'Cập nhật':'Update', 'Hủy':'Cancel',
        'Đang cập nhật':'Coming soon', 'Thử đồ online':'Virtual try-on', 'Đăng nhập để nhận ưu đãi':'Sign in for offers',
        'THÔNG TIN CÁ NHÂN':'PERSONAL DETAILS', 'LỊCH SỬ ĐƠN HÀNG':'ORDER HISTORY', 'ĐIỂM TÍCH LŨY':'LOYALTY POINTS',
        'Mã giảm giá':'Discount code', 'Áp dụng':'Apply', 'Tạm tính':'Subtotal', 'Phí vận chuyển':'Shipping', 'Miễn phí':'Free',
        'Đăng ký':'Register', 'Đăng ký tài khoản':'Create account', 'Tạo tài khoản':'Create account', 'Quên mật khẩu?':'Forgot password?',
        'Tên đăng nhập':'Username', 'Mật khẩu':'Password', 'Xác nhận mật khẩu':'Confirm password', 'Ghi nhớ đăng nhập':'Remember me',
        'Đăng nhập ngay':'Sign in now', 'Chưa có tài khoản?':'New here?', 'Đã có tài khoản?':'Already have an account?',
        'THÔNG TIN TÀI KHOẢN':'ACCOUNT DETAILS', 'CẬP NHẬT HỒ SƠ':'UPDATE PROFILE', 'CẬP NHẬT THÔNG TIN':'UPDATE DETAILS',
        'ĐƠN HÀNG CỦA TÔI':'MY ORDERS', 'Thông tin tài khoản':'Account details', 'Địa chỉ':'Address', 'Email':'Email',
        'Họ tên':'Full name', 'Số điện thoại':'Phone number', 'Mã đơn hàng':'Order number', 'Ngày đặt':'Order date',
        'Trạng thái đơn hàng':'Order status', 'Trạng thái thanh toán':'Payment status', 'Phương thức thanh toán':'Payment method',
        'Đang chờ thanh toán':'Awaiting payment', 'Đã xác nhận':'Confirmed', 'Đang giao':'In transit', 'Đã giao':'Delivered',
        'Đã hủy':'Cancelled', 'Yêu cầu hủy':'Cancellation requested', 'Chờ thanh toán':'Awaiting payment',
        'Tổng giá trị đơn':'Order total', 'Xem đơn hàng':'View order', 'Theo dõi đơn hàng':'Track order',
        'Thông tin sản phẩm':'Product details', 'MÔ TẢ SẢN PHẨM':'PRODUCT DESCRIPTION', 'MÔ TẢ':'DESCRIPTION',
        'Chọn kích thước':'Select size', 'Bảng size':'Size guide', 'Chọn màu sắc':'Select color', 'Chọn số lượng':'Select quantity',
        'Thêm vào giỏ hàng':'Add to bag', 'MUA NGAY':'BUY NOW', 'Sản phẩm liên quan':'Related products',
        'Sản phẩm được đề xuất':'Recommended products', 'Sản phẩm bán chạy':'Best sellers', 'Sản phẩm được yêu thích':'Customer favorites',
        'Sản phẩm được tìm kiếm nhiều':'Most searched products', 'Được quan tâm & dễ phối đồ':'Popular & easy to style',
        'Bộ sưu tập mới':'New collection', 'Tất cả bộ sưu tập':'All collections', 'Được yêu thích nhất':'Most loved',
        'Tìm kiếm sản phẩm':'Search products', 'Lọc theo':'Filter by', 'Xóa':'Clear', 'Xóa tất cả':'Clear all',
        'Trang trước':'Previous page', 'Trang sau':'Next page', 'Không tìm thấy sản phẩm nào phù hợp với bộ lọc.':'No products match these filters.',
        'Không tìm thấy sản phẩm nào':'No products found', 'Đã thêm vào giỏ hàng':'Added to your bag', 'Sản phẩm yêu thích':'Favorites',
        'LIÊN HỆ VỚI CHÚNG TÔI':'CONTACT US', 'Gửi liên hệ':'Send message', 'Chủ đề':'Subject', 'Nội dung':'Message',
        'Gửi tin nhắn':'Send message', 'Câu hỏi thường gặp':'Frequently asked questions', 'Chính sách đổi trả':'Returns policy',
        'Chính sách bảo mật':'Privacy policy', 'Điều khoản sử dụng':'Terms of use', 'Về chúng tôi':'About us',
        'DANH SÁCH NHÂN VIÊN':'EMPLOYEE LIST', 'QUẢN LÝ NHÂN VIÊN':'EMPLOYEE MANAGEMENT', 'QUẢN LÝ SẢN PHẨM':'PRODUCT MANAGEMENT',
        'QUẢN LÝ ĐƠN HÀNG':'ORDER MANAGEMENT', 'QUẢN LÝ KHÁCH HÀNG':'CUSTOMER MANAGEMENT', 'BÁO CÁO DOANH THU':'REVENUE REPORT',
        'TỔNG QUAN KINH DOANH':'BUSINESS OVERVIEW', 'THỐNG KÊ NHU CẦU':'DEMAND ANALYTICS', 'Nhu cầu khách hàng & tồn kho':'Customer demand & inventory',
        'Sản phẩm nên cân nhắc nhập':'Products to consider restocking', 'Sản phẩm nên đẩy tồn':'Products to move from stock',
        'Từ khóa có nhu cầu':'Demand keywords', 'Tín hiệu đã ghi nhận':'Signals recorded', 'Điểm quan tâm':'Interest score',
        'Tồn kho':'Inventory', 'Tổng doanh thu':'Total revenue', 'Doanh thu đã thu':'Collected revenue', 'Lợi nhuận':'Profit',
        'Nhân viên bán hàng':'Sales employees', 'Mã nhân viên':'Employee ID', 'Chức vụ':'Role', 'Phân quyền':'Permissions',
        'Thêm nhân viên':'Add employee', 'Thêm sản phẩm':'Add product', 'Lưu sản phẩm':'Save product', 'Cập nhật sản phẩm':'Update product',
        'Mã sản phẩm':'Product code', 'Mã vạch':'Barcode', 'Giá bán':'Sale price', 'Giá nhập':'Cost price', 'Số lượng tồn':'Stock quantity',
        'Sản phẩm nên giảm nhập':'Products to reduce purchasing', 'Nên nhập thêm':'Restock suggestions', 'Theo dõi':'Monitor',
        'Chưa đủ dữ liệu':'Not enough data', 'Cân nhắc nhập thêm':'Consider restocking', 'Giảm nhập, ưu tiên đẩy tồn':'Reduce purchasing; move current stock',
        'Hãy nhập nhu cầu hoặc đủ chiều cao và cân nặng.':'Enter your request or both height and weight.',
        'Ví dụ: áo Yody đi làm dưới 700k':'Example: Yody shirt for work under VND 700k',
        'Ví dụ: nên nhập thêm mẫu nào?':'Example: which products should I restock?', 'Giao diện và ngôn ngữ':'Appearance and language',
        'Chuyển sang giao diện sáng':'Switch to light theme', 'Chuyển sang giao diện tối':'Switch to dark theme',
        'XÁC NHẬN CỌC COD':'CONFIRM COD DEPOSIT', 'THANH TOÁN ĐƠN HÀNG':'PAY FOR ORDER',
        'Thanh toán mô phỏng':'Simulated payment', 'QR demo của đơn hàng':'Demo QR for this order',
        'Chế độ mô phỏng:':'Simulation mode:', 'Mã QR demo số tiền':'Demo QR amount',
        'XÁC NHẬN THANH TOÁN MÔ PHỎNG':'CONFIRM SIMULATED PAYMENT', 'THANH TOÁN TOÀN BỘ BẰNG QR MÔ PHỎNG':'PAY TOTAL WITH DEMO QR',
        'MỞ QR MÔ PHỎNG':'OPEN DEMO QR', 'MỞ QR CỌC DEMO 35.000đ':'OPEN VND 35,000 DEMO DEPOSIT QR',
        'THANH TOÁN MÔ PHỎNG':'SIMULATED PAYMENT', 'Chi tiết đơn & biên nhận':'Order details & receipt',
        'BIÊN NHẬN THANH TOÁN MÔ PHỎNG':'SIMULATED PAYMENT RECEIPT', 'Mã biên nhận':'Receipt number',
        'Ngày giờ xác nhận':'Confirmation time', 'Xác nhận thanh toán mô phỏng':'Confirm simulated payment',
        'THEO DÕI ĐƠN HÀNG':'TRACK ORDER', 'IN BIÊN NHẬN':'PRINT RECEIPT',
        'Không có tiền thật được chuyển.':'No real money is transferred.',
        'demo, không chuyển tiền thật':'demo, no real money transferred', 'Mô phỏng · không có giao dịch tiền thật':'Simulation · no real transaction',
        'QR demo hiển thị đúng tổng tiền sau giảm giá. Bạn xác nhận trên trang kế tiếp để mô phỏng luồng thanh toán; không cần và không thể chuyển tiền thật.':'The demo QR shows the correct discounted total. Confirm on the next page to simulate checkout; no real transfer is made.',
        'Cọc mô phỏng 35.000đ để xác nhận đơn. Khoản cọc demo được trừ vào tổng đơn; phần còn lại thanh toán khi nhận hàng. Không có tiền thật được chuyển.':'Confirm the order with a simulated VND 35,000 deposit. The demo deposit is deducted from the total; pay the balance on delivery. No real money is transferred.'
    };
    const reverse = Object.fromEntries(Object.entries(translations).map(([vi, en]) => [en, vi]));
    const ui = { vi: translations, en: reverse };
    const storage = {
        get(key, fallback) { try { return localStorage.getItem(key) || fallback; } catch (_) { return fallback; } },
        set(key, value) { try { localStorage.setItem(key, value); } catch (_) {} }
    };
    const initialTheme = storage.get('hm-theme', 'light') === 'dark' ? 'dark' : 'light';
    const initialLanguage = storage.get('hm-language', 'vi') === 'en' ? 'en' : 'vi';
    document.documentElement.dataset.theme = initialTheme;
    document.documentElement.lang = initialLanguage;

    function translateNode(node, language) {
        const map = ui[language];
        const original = node.nodeValue || '';
        const trimmed = original.trim();
        if (!trimmed || !map[trimmed]) return;
        const start = original.indexOf(trimmed);
        node.nodeValue = original.slice(0, start) + map[trimmed] + original.slice(start + trimmed.length);
    }
    function translatePage(language) {
        if (!document.body) return;
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
            acceptNode(node) {
                const parent = node.parentElement;
                if (!parent || parent.closest('script,style,textarea,code,pre,[data-no-translate]')) return NodeFilter.FILTER_REJECT;
                return NodeFilter.FILTER_ACCEPT;
            }
        });
        let node;
        while ((node = walker.nextNode())) translateNode(node, language);
        document.querySelectorAll('[placeholder],[title],[aria-label]').forEach(element => {
            for (const attribute of ['placeholder', 'title', 'aria-label']) {
                const value = element.getAttribute(attribute);
                if (value && ui[language][value]) element.setAttribute(attribute, ui[language][value]);
            }
        });
        document.documentElement.lang = language;
        const languageButton = document.querySelector('.preference-language');
        if (languageButton) {
            languageButton.textContent = language === 'vi' ? 'VI' : 'EN';
            languageButton.setAttribute('aria-label', language === 'vi' ? 'Switch to English' : 'Chuyển sang tiếng Việt');
        }
        const themeButton = document.querySelector('.preference-theme');
        if (themeButton) {
            const dark = document.documentElement.dataset.theme === 'dark';
            themeButton.textContent = dark ? '☼' : '◐';
            themeButton.title = language === 'vi' ? (dark ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối') : (dark ? 'Switch to light theme' : 'Switch to dark theme');
            themeButton.setAttribute('aria-pressed', String(dark));
        }
    }
    function installPreferences() {
        if (!document.body || document.querySelector('.site-preferences')) return;
        const controls = document.createElement('div');
        controls.className = 'site-preferences';
        controls.setAttribute('role', 'group');
        controls.setAttribute('aria-label', 'Giao diện và ngôn ngữ');
        controls.innerHTML = '<button class="preference-theme" type="button" aria-label="Đổi giao diện" title="Đổi giao diện"></button><button class="preference-language" type="button" aria-label="Đổi ngôn ngữ"></button>';
        const adminLogout = document.querySelector('.admin-page .sidebar a[href="/logout"]');
        const adminFooter = adminLogout?.parentElement || null;
        if (adminFooter) adminFooter.classList.add('admin-sidebar-footer');
        const menuHost = adminFooter
            || document.querySelector('.header-content')
            || document.querySelector('.side-menu-content')
            || document.querySelector('header');
        if (adminFooter && adminLogout) adminFooter.insertBefore(controls, adminLogout);
        else (menuHost || document.body).appendChild(controls);
        controls.querySelector('.preference-theme').addEventListener('click', () => {
            const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
            document.documentElement.dataset.theme = next; storage.set('hm-theme', next); translatePage(storage.get('hm-language', 'vi'));
        });
        controls.querySelector('.preference-language').addEventListener('click', () => {
            const next = storage.get('hm-language', 'vi') === 'vi' ? 'en' : 'vi';
            storage.set('hm-language', next); translatePage(next);
        });
        translatePage(initialLanguage);
        const observer = new MutationObserver(records => {
            const language = storage.get('hm-language', 'vi');
            records.forEach(record => record.addedNodes.forEach(added => {
                if (added.nodeType === Node.TEXT_NODE) translateNode(added, language);
                else if (added.nodeType === Node.ELEMENT_NODE && !added.matches('.site-preferences')) {
                    const walker = document.createTreeWalker(added, NodeFilter.SHOW_TEXT);
                    let text; while ((text = walker.nextNode())) translateNode(text, language);
                }
            }));
        });
        observer.observe(document.body, { childList: true, subtree: true });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', installPreferences, { once: true });
    else installPreferences();
})();
