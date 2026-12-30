# Kiểm tra bản 1.0.0

Ngày 29/12/2026. TypeScript và Vite build thành công. Chạy tests/smoke.mjs bằng Playwright và Chromium headless trên WSL, mở trực tiếp tệp ViLexGraph.html trong browser context offline.

| Màn hình | Kết quả |
|---|---|
| 1366×768 | Đạt. 6 bước trình diễn mặc định vừa khung, không tràn ngang |
| 1440×900 | Đạt. 6 bước trình diễn mặc định vừa khung |
| 390×844 | Đạt. Bố cục cuộn dọc, không tràn ngang ở các trạng thái đã chụp |

Kịch bản thử tra cứu, nguồn và Esc, đảo mốc, chặn trùng ngày, thiếu ngày, bật tắt lan truyền, hai nhánh xử lý, 6 bước trình diễn, các tab RQ, đổi sang WV, tìm kiếm không dấu, lọc tập chính, khác biệt phiên bản, lịch sử và mẫu ổn định. Không ghi nhận lỗi JavaScript hoặc yêu cầu HTTP trong luồng thử. Chạy npm test để xem lại kết quả chi tiết. Ảnh chụp được ghi vào test-results/.

Giới hạn kiểm thử gồm thiết bị mô phỏng thay vì điện thoại vật lý, chưa thử trên máy chiếu thật, Safari, dịch vụ backend hoặc toàn bộ tổ hợp 706 mẫu. Không kiểm tra truy cập trang ngoài VBPL. Cần người nhận xác nhận tiếp nhận thực tế.
