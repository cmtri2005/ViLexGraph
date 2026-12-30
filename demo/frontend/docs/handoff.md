# Hướng dẫn tiếp nhận UI

Bản 1.0.0 dùng React, TypeScript, Vite và CSS cục bộ để xuất được tệp HTML duy nhất. Các tệp HTML từ Stitch là tham khảo bố cục. Mã chạy nằm trong src/.

| Phần | Vị trí | Nhu cầu dữ liệu |
|---|---|---|
| Tra cứu | main.tsx → ask → service.ts/getAnswer | Câu hỏi, ngày ISO và AbortSignal. Trả một Sample hoặc undefined nếu không có mẫu |
| So sánh | main.tsx → lookup, dates | Hai ngày cùng câu hỏi. Khi tích hợp cần tải hai kết quả độc lập, giữ cột còn lại nếu một bên lỗi |
| Trích dẫn | ui.tsx → Source | Nguồn gắn với kết quả, ngày hiệu lực, trích đoạn và mã căn cứ |
| ViLexTime | views.tsx → Dataset, Browser | Thư viện offline, lọc phía client, phân trang 8 mẫu |
| Đồ thị và quy trình | views.tsx → Inheritance, Pipeline | Sơ đồ minh họa cố định. Cần mô hình nút, cạnh, khoảng hiệu lực và trace riêng nếu chuyển sang động |
| Thực nghiệm | views.tsx → Research, Bars | Bảng tổng hợp tĩnh từ slide 14–19 và phụ lục A, Y, Z. Không thay đổi khi tra cứu |
| Trình diễn | main.tsx → present | Sáu bước chuyển màn hình, dùng chung các component |

## Mô hình Sample

Kiểu TypeScript trong src/service.ts là nguồn định nghĩa cho giao diện. Có thể thay lớp dịch vụ sau khi thống nhất hợp đồng API.

- id là mã một mẫu. q là câu hỏi gốc. date là ngày áp dụng dạng YYYY-MM-DD, không chuyển múi giờ.
- title và cite cho biết số hiệu và vị trí. lineage nhận diện chuỗi. version có thể null khi bãi bỏ.
- active là trạng thái tham chiếu của bộ thử. Khi có BE cần bổ sung trạng thái chưa xác định, phân biệt với lỗi kết nối và không có dữ liệu.
- answer và context có thể null. evidence là danh sách mã có thể chấp nhận khi chấm, không phải danh sách trích dẫn do mô hình sinh. url có thể null.
- start được tính, end bị loại khỏi khoảng. Giá trị thiếu không chứng minh thời hạn vô hạn.
- group và strategy dành cho phân tích tập mẫu. Không chuyển đáp án, mã phiên bản chuẩn hoặc evidence làm đầu vào mô hình.

## Nguồn và tái dựng

src/samples.json chỉ giữ các trường hiển thị, ghép theo id từ hai tệp 706 mẫu trong dataset/ ở gốc repo. Khi dữ liệu đổi, chạy python3 extract.py rồi build lại. Repo đã có sẵn JSON, không cần bước này khi cài mới.

Ví dụ về cát, sỏi và lan truyền được khai báo riêng trong service.ts. Phụ lục Y rút gọn câu hỏi trên giao diện và dùng kết quả r1 đã công bố. Không gán dự đoán cho mốc khác. Các mẫu thư viện chỉ chứa đáp án tham chiếu.

## Bàn giao

Người nhận chạy từ gói sạch, thử một câu biết trước, một câu ngoài dữ liệu, so sánh hai ngày và kiểm tra nguồn. Thống nhất riêng cách BE trả nhiều nguồn, trạng thái chưa rõ, dữ liệu đồ thị, thông tin lượt chạy, lỗi và thời gian chờ. Không đưa khóa dịch vụ vào frontend. Giữ chế độ ngoại tuyến để dự phòng.
