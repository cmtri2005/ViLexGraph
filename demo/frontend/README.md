# ViLexGraph · Bản giao diện phục vụ bảo vệ

Bản trực tuyến: <https://vilexgraph.vercel.app>.

Mở **ViLexGraph.html** ở thư mục ngay phía trên bằng Chrome hoặc Edge. Tệp đã chứa giao diện, font chữ và dữ liệu. Không cần mạng, API key, Python hay máy chủ khi trình diễn. Liên kết ngoài đến VBPL cần mạng.

## Kịch bản trình diễn

Nhấn **Trình diễn** và dùng phím mũi tên trái/phải. Nhấn Esc để đóng bảng nguồn hoặc thoát trình diễn. Dùng nút mũi tên tròn để trở về bước đầu. Trên máy chiếu nên dùng toàn màn hình F11 với mức thu phóng 100%.

1. **Phiên bản** — So sánh khung giờ theo ngày, mở căn cứ và thử đảo ngày. Số liệu Hybrid RAG theo slide 3.
2. **Lan truyền** — Ở 01/07/2016, tắt rồi bật “Tính cả cấp trên”. Mở Điều 8 để giải thích vì sao khoản 4 bị loại.
3. **Truy xuất** — Chọn nhánh chính và nhánh bổ sung. Phân biệt bằng chứng được tìm với bằng chứng đã được trích.
4. **Cặp mẫu** — Ẩn rồi mở dự đoán từng hệ, nhấn ngày để xem nguồn. Mở “Cách xây dựng” để giải thích tập 706 mẫu.
5. **Kết quả** — Chọn chỉ số trong RQ2. Mở RQ1 để xem Oracle, RQ3 để phân biệt hai cách lọc và phép loại bỏ thành phần.
6. **Phân tích lỗi** — Đối chiếu 22 trường hợp sau bãi bỏ. Chọn Kết thúc để về tra cứu.

Tra cứu khớp câu hỏi mẫu và ngày. Tìm từ khóa không dấu trong **ViLexTime → Thư viện** để chọn một trong 706 mẫu. Hai ví dụ bổ sung từ slide nằm ở trang chủ. Lịch sử giữ tối đa 12 mẫu trong bộ nhớ của tab và được xóa khi tải lại.

## Phát triển

Dùng Node 22.23.1 theo .nvmrc. Chạy các lệnh sau trong thư mục frontend.

~~~sh
nvm use
npm ci
npm run dev
~~~

Xem URL Vite in ra trong terminal. Dùng ?error=1 khi chạy dev để thử tình huống lỗi tải. Nút Thử lại bỏ cờ này.

~~~sh
npm run check
npm run build
npx playwright install chromium
npm test
~~~

Build tạo dist/ cho máy chủ tĩnh và ../ViLexGraph.html cho trình diễn ngoại tuyến. Cảnh báo chunk lớn do đóng gói cả bộ mẫu. Playwright chỉ cần cài Chromium một lần. Nếu đã có Chromium, đặt biến BROWSER_PATH trỏ đến tệp thực thi. Ảnh kiểm thử được ghi vào test-results/.

## Deploy

Dự án `vilexgraph` trên Vercel không nối với GitHub, nên push không tự cập nhật trang. Cần đăng nhập Vercel và chạy `npx vercel@latest link` một lần, rồi mỗi lần cập nhật:

~~~sh
npx vercel@latest build --prod
npx vercel@latest deploy --prebuilt --prod
TEST_URL=https://vilexgraph.vercel.app/ npm test
~~~

## Tài liệu bàn giao

- [Dữ liệu và cách nối backend](docs/handoff.md)
- [Kiểm thử và giới hạn](docs/qa.md)
- [Giấy phép thư viện](docs/NOTICE.txt)

Dữ liệu từ ViLexTime, khóa luận của Cao Minh Trí và Nguyễn Minh Trí, UIT. Các ví dụ, số liệu và nội dung minh họa lấy từ slides.pdf và thesis.pdf trong thư mục thesis/ của repo. Bản mẫu phục vụ nghiên cứu, chưa có suy luận trực tiếp. Kiểm tra quyền phân phối dữ liệu trước khi công bố ra ngoài nhóm.
