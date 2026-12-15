# Yêu cầu hệ thống SaaS (bạn điền sau)

> Mẫu gợi ý — xoá phần không cần. Core AI đã có; phần này mô tả sản phẩm bao quanh nó.

## 1. Khách hàng & mô hình kinh doanh
- Ai trả tiền (shop thời trang, sàn TMĐT, người dùng cuối)? Gói giá, giới hạn lượt thử?

## 2. Kênh tích hợp
- Widget nhúng web shop / plugin (Shopify, WooCommerce, Haravan, Sapo…) / API / app mobile?

## 3. Luồng người dùng
- Chụp/tải ảnh → nhận phản hồi gate (chụp lại) → chọn sản phẩm → xem kết quả → mua?

## 4. Quản lý catalog
- Nhập sản phẩm (ảnh, category, độ dài, SKU) thế nào? Đồng bộ từ shop?

## 5. Tài khoản, phân quyền, đa tenant

## 6. Lưu trữ & quyền riêng tư ảnh người
- Thời gian lưu, xoá theo yêu cầu, đồng ý (consent), khu vực lưu dữ liệu.

## 7. Hạ tầng GPU
- Số request/giờ dự kiến, giờ cao điểm, autoscale, ngân sách GPU/tháng.

## 8. SLA & hiệu năng
- Mục tiêu 2-5 s/lần thử (core: docs/03-architecture.md, D-009).

## 9. Thanh toán, hoá đơn, báo cáo

## 10. Analytics cho shop (tỉ lệ thử → mua, sản phẩm được thử nhiều)
