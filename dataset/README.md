# ViLexTime 7.1.0

ViLexTime đánh giá khả năng trả lời câu hỏi pháp luật Việt Nam theo mốc thời gian. Mỗi mẫu gồm một câu hỏi về một điều khoản và một ngày. Hệ thống phải trả lời theo phiên bản có hiệu lực vào ngày đó, hoặc nhận ra điều khoản đã bị bãi bỏ.

| Tệp | Nội dung |
| :-- | :-- |
| `vilextime.jsonl` | 706 mẫu của 196 điều khoản thuộc 172 văn bản, trong đó 662 mẫu có đáp án |
| `vilextime_meta.jsonl` | Thông tin bổ sung cho từng mẫu, ghép qua trường `id` |
| `sample/` | Kho truy xuất mẫu gồm 30 văn bản, dùng để chạy thử |
| `corpus/` | Kho truy xuất đầy đủ, tải ở trang Releases |

## Các trường của `vilextime.jsonl`

| Trường | Ý nghĩa |
| :-- | :-- |
| `id` | Mã của mẫu, có dạng `vilextime:<nhóm>:<điều khoản>:<ngày>` |
| `split` | Luôn là `test`, vì bộ dữ liệu chỉ dùng để đánh giá |
| `group` | `control`, `two_versions`, `multi_versions` hoặc `repealed` |
| `as_of_strategy` | `boundary` là ngày sát lúc quy định thay đổi. `mid_interval` là ngày nằm trong khoảng hiệu lực, cách hai đầu ít nhất 30 ngày |
| `question` | Câu hỏi, không chứa ngày. Các mẫu của cùng một điều khoản dùng chung một câu hỏi |
| `as_of` | Ngày cần tra cứu, dạng `YYYY-MM-DD` |
| `context` | Lời văn đầy đủ có hiệu lực vào ngày đó |
| `answer` | Đáp án trích từ lời văn. Nếu có nhiều đoạn, các đoạn nối bằng ` … ` |
| `answerable` | `false` khi điều khoản không còn hiệu lực |
| `citation` | Vị trí của điều khoản, ví dụ `Khoản 1 Điều 9` |
| `lineage_id` | Mã của điều khoản, giống nhau ở mọi phiên bản |
| `version_id` | Mã của phiên bản đúng, để trống khi điều khoản đã bị bãi bỏ |
| `accepted_evidence` | Các đơn vị trong kho được chấp nhận làm căn cứ |

Tệp `vilextime_meta.jsonl` cho biết văn bản và vị trí của điều khoản (`target`, `source_url`), khoảng hiệu lực (`valid_from`, `valid_to`), cách điều khoản bị bãi bỏ (`repeal_mode`, `repealed_by`), độ giống nhau giữa các phiên bản (`near_identical`, `similarity`) và mô hình đã viết câu hỏi (`question_source`).

## Kho truy xuất

Kho được thu thập từ [vbpl.vn](https://vbpl.vn) ngày 17/09/2026. Hai thư mục `sample/` và `corpus/` có cùng định dạng JSONL nén bằng `xz`:

| Tệp | Mỗi dòng là | Số dòng trong `corpus/` |
| :-- | :-- | --: |
| `documents.jsonl.xz` | Một văn bản cùng ngày ban hành và ngày hiệu lực | 17.333 |
| `asis.jsonl.xz` | Lời văn gốc của một điều khoản, hoặc một lệnh sửa đổi, bãi bỏ | 1.509.362 |
| `versions.jsonl.xz` | Một phiên bản của điều khoản cùng các khoảng hiệu lực sau khi lan truyền | 1.477.107 |
| `graph.jsonl.xz` | Vị trí của điều khoản trong cây văn bản và khoảng hiệu lực riêng của từng phiên bản, hoặc ngày hiệu lực của một lệnh | 1.582.478 |

Khoảng hiệu lực tính cả ngày đầu và không tính ngày cuối. Ngày cuối để trống nghĩa là chưa có ngày hết hiệu lực.

## Cách xây dựng

1. Điều khoản được chọn từ kho phiên bản theo từng nhóm. Nhóm xem xét 374 ứng viên và giữ lại 196.
2. Mô hình ngôn ngữ viết câu hỏi từ lời văn của điều khoản, không đưa ngày vào câu hỏi.
3. Hai sinh viên luật gán nhãn hiệu lực độc lập, không xem kết quả sàng lọc của AI. Trên 593 mẫu mà cả hai xác định được trạng thái, hệ số Cohen κ là 0,970. Người thứ nhất ghi "không rõ" ở 113 mẫu. Khi tính cả nhãn này trên 706 mẫu, κ là 0,356.
4. Luật sư phân xử các trường hợp bất đồng cần đánh giá pháp lý.

Chương 4 của [khóa luận](../thesis/thesis.pdf) trình bày chi tiết quy trình này.

## Lưu ý khi sử dụng

- Câu hỏi do mô hình ngôn ngữ viết nên thường dùng lại từ ngữ của điều khoản. Điều này có lợi cho truy xuất theo từ khóa.
- Các điều khoản được chọn vì có thay đổi về hiệu lực. Tỷ lệ các nhóm không đại diện cho câu hỏi thực tế của người dùng.
- Kho có thể còn thiếu lệnh sửa đổi hoặc bãi bỏ, nhất là khi vbpl.vn không ghi quan hệ giữa hai văn bản.
- Bản phát hành này không có trường `review`, gồm nhãn của từng người tham gia, và lịch sử sửa câu hỏi. Vì vậy, mã băm của `vilextime_meta.jsonl` khác mã in ở phụ lục khóa luận. Mã băm của `vilextime.jsonl` vẫn khớp.
- Dữ liệu phục vụ nghiên cứu, không dùng làm tư vấn pháp lý.

## Giấy phép

Câu hỏi, đáp án và nhãn được phát hành theo [CC BY 4.0](LICENSE). Văn bản quy phạm pháp luật không thuộc đối tượng bảo hộ quyền tác giả theo Điều 15 Luật Sở hữu trí tuệ.
