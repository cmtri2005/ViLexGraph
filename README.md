<h1 align="center">ViLexGraph</h1>

<h3 align="center">Truy xuất tăng cường dựa trên đồ thị tri thức có nhận biết thời gian<br>cho hỏi đáp pháp luật Việt Nam theo mốc hiệu lực</h3>

<p align="center"><em>Temporal-aware knowledge graph RAG for point-in-time Vietnamese legal question answering</em></p>

<p align="center">
  <img src="https://img.shields.io/badge/UIT-Khóa_luận_2026-3F776C?style=flat-square" alt="Khóa luận UIT 2026">
  <img src="https://img.shields.io/badge/Python-3.10%2B-B9784A?style=flat-square" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/Mã_nguồn-MIT-B9784A?style=flat-square" alt="Mã nguồn: MIT"></a>
  <a href="dataset/LICENSE"><img src="https://img.shields.io/badge/Dữ_liệu-CC_BY_4.0-B9784A?style=flat-square" alt="Dữ liệu: CC BY 4.0"></a>
</p>

<p align="center">
  <a href="thesis/thesis.pdf"><strong>Khóa luận</strong></a> ·
  <a href="thesis/slides/slides.pdf"><strong>Slide</strong></a> ·
  <a href="#phương-pháp">Phương pháp</a> · <a href="#bộ-dữ-liệu-vilextime">Bộ dữ liệu</a> ·
  <a href="#kết-quả">Kết quả</a> · <a href="#chạy-thử">Chạy thử</a> ·
  <a href="#đánh-giá">Đánh giá</a> · <a href="#trích-dẫn">Trích dẫn</a>
</p>

<p align="center">
  Cao Minh Trí · Nguyễn Minh Trí<br>
  <sub>Giảng viên hướng dẫn: ThS. Đỗ Thị Minh Phụng<br>
  Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin, ĐHQG-HCM</sub>
</p>

## Giới thiệu

Một điều khoản có thể được sửa đổi hoặc bãi bỏ, nên câu trả lời đúng phụ thuộc vào ngày xảy ra sự việc. Ví dụ, khi hỏi về khung giờ khai thác cát, sỏi lòng sông theo khoản 1 Điều 9 Nghị định 23/2020/NĐ-CP:

| Ngày được hỏi | Quy định đang có hiệu lực |
| :-- | :-- |
| 28/02/2025 | từ 7 giờ sáng đến 5 giờ chiều |
| 01/03/2025 | từ 5 giờ đến 19 giờ |

**ViLexGraph** nhận một câu hỏi và một ngày, tìm các điều khoản có hiệu lực vào ngày đó rồi trả lời kèm căn cứ. Kho mã này gồm:

- **Hệ thống ViLexGraph**, từ bước thu thập văn bản đến bước trả lời và kiểm tra căn cứ.
- **Bộ dữ liệu ViLexTime** với 706 mẫu, dùng để đánh giá khả năng trả lời theo mốc thời gian.
- **Dự đoán đã lưu của mọi hệ thống được so sánh**, đủ để tính lại bảng kết quả chính mà không cần gọi mô hình.
- **Khóa luận và slide**, gồm cả mã nguồn LaTeX.

## Phương pháp

<p align="center">
  <img src="docs/assets/kien-truc.png" width="90%" alt="Kiến trúc ViLexGraph: phần ngoại tuyến xây đồ thị và bảng hiệu lực, phần trực tuyến lọc theo hiệu lực, duyệt đồ thị, sinh câu trả lời và kiểm chứng.">
</p>

| Bước | Việc thực hiện | Mã nguồn |
| :-- | :-- | :-- |
| **Xây kho** | Thu thập văn bản từ vbpl.vn, dựng cây Chương, Điều, Khoản, Điểm và quan hệ giữa các văn bản | [`build/`](src/vilexgraph/build), [`scripts/`](scripts) |
| **Dựng phiên bản** | Đọc lệnh sửa đổi, bãi bỏ để tạo các phiên bản của từng điều khoản cùng khoảng hiệu lực | [`build/temporal/`](src/vilexgraph/build/temporal) |
| **Lan truyền hiệu lực** | Khi một Điều bị bãi bỏ, các Khoản và Điểm bên trong cũng hết hiệu lực | [`effective_intervals.py`](src/vilexgraph/build/temporal/effective_intervals.py) |
| **Lọc rồi truy xuất** | Chỉ giữ phiên bản có hiệu lực vào ngày được hỏi, sau đó kết hợp BM25 và truy xuất dày đặc | [`temporal.py`](src/vilexgraph/framework/temporal.py), [`retrieve.py`](src/vilexgraph/framework/retrieve.py) |
| **Mở rộng đồ thị** | Tìm thêm lệnh sửa đổi, bãi bỏ nhắm vào điều khoản hoặc cấp chứa điều khoản đó | [`graphx.py`](src/vilexgraph/framework/graphx.py) |
| **Sinh và kiểm chứng** | Trả lời kèm căn cứ, rồi loại căn cứ không có hiệu lực vào ngày được hỏi | [`generate.py`](src/vilexgraph/framework/generate.py), [`verify.py`](src/vilexgraph/framework/verify.py) |

<p align="center">
  <img src="docs/assets/lan-truyen-hieu-luc.png" width="75%" alt="Khoản 4 Điều 8 Thông tư 30/2014/TT-NHNN không có lệnh bãi bỏ riêng nhưng hết hiệu lực từ ngày 01/07/2016 vì cả Điều 8 bị bãi bỏ.">
  <br><sub>Khoản 4 không có lệnh bãi bỏ riêng, nhưng hết hiệu lực từ ngày 01/07/2016 vì cả Điều 8 bị bãi bỏ.</sub>
</p>

## Bộ dữ liệu ViLexTime

Mỗi mẫu là một câu hỏi về một điều khoản, kèm ngày cần tra cứu. Cùng một câu hỏi được đặt ở nhiều ngày khác nhau, nên hệ thống phải chọn đúng phiên bản.

| Nhóm | Nội dung kiểm tra | Điều khoản | Mẫu |
| :-- | :-- | --: | --: |
| `control` | Điều khoản chỉ có một phiên bản | 41 | 82 |
| `two_versions` | Điều khoản có hai phiên bản | 127 | 500 |
| `multi_versions` | Điều khoản có từ ba phiên bản | 6 | 36 |
| `repealed` | Điều khoản đã bị bãi bỏ, trực tiếp hoặc theo cấp trên | 22 | 88 |
| **Tổng** | | **196** | **706** |

Hai sinh viên luật gán nhãn hiệu lực độc lập, luật sư phân xử khi có bất đồng. Kho truy xuất đi kèm có 17.333 văn bản và 1.477.107 phiên bản điều khoản. Cấu trúc các trường và những điểm cần lưu ý nằm trong [hướng dẫn dữ liệu](dataset/README.md).

## Kết quả

Bảng dưới lấy từ lượt chạy thứ nhất trên 311 mẫu có thay đổi về hiệu lực, với mốc hỏi nằm giữa khoảng hiệu lực. Mọi hệ thống dùng chung mô hình sinh `gpt-4o-mini-2024-07-18`.

| Hệ thống | TV-Recall@10 | Accuracy | WV ↓ | TCS | Joint Accuracy |
| :-- | --: | --: | --: | --: | --: |
| Hybrid RAG | 0,531 | 0,296 | 0,284 | 0,049 | 0,270 |
| RAG-Fusion + HyDE | 0,576 | 0,296 | 0,307 | 0,033 | 0,264 |
| GraphRAG (PPR) | 0,469 | 0,299 | 0,276 | 0,041 | 0,260 |
| Versioned RAG | 0,569 | 0,428 | 0,054 | 0,221 | 0,363 |
| Versioned RAG + Reranker | **0,723** | 0,457 | 0,070 | 0,213 | 0,392 |
| Versioned RAG, lời nhắc riêng | 0,569 | 0,463 | 0,167 | 0,311 | 0,434 |
| Versioned RAG + Reranker, lời nhắc riêng | **0,723** | 0,534 | 0,167 | 0,344 | 0,489 |
| Hybrid RAG + lọc ngày văn bản | 0,656 | 0,492 | 0,183 | 0,303 | 0,466 |
| Versioned RAG + lọc phiên bản | 0,711 | 0,650 | 0,004 | 0,648 | 0,601 |
| **ViLexGraph** | 0,711 | **0,666** | **0,000** | **0,656** | **0,624** |
| ViLexGraph w/o lọc thời gian | 0,569 | 0,315 | 0,323 | 0,025 | 0,273 |
| ViLexGraph w/o mở rộng đồ thị | 0,711 | 0,659 | 0,004 | **0,656** | 0,608 |
| ViLexGraph w/o kiểm chứng | 0,711 | **0,666** | **0,000** | **0,656** | **0,624** |

<sub>**TV-Recall@10**: tỷ lệ mẫu có đúng phiên bản hoặc căn cứ được chấp nhận trong 10 kết quả đầu. **WV**: tỷ lệ trả lời bằng nội dung của phiên bản khác, càng thấp càng tốt. **TCS**: tỷ lệ cặp câu hỏi được trả lời đúng ở cả hai ngày. **Joint Accuracy**: tỷ lệ trả lời đúng và dẫn đúng căn cứ.</sub>

- **Lọc theo hiệu lực đóng góp nhiều nhất.** ViLexGraph cao hơn Hybrid RAG 37,0 điểm phần trăm Accuracy (khoảng tin cậy 95% từ 31,1 đến 42,9). Khi bỏ bước lọc, Accuracy giảm còn 0,315.
- **Mức chênh so với hệ chỉ lọc theo từng phiên bản còn nhỏ.** Chênh lệch là 1,6 điểm phần trăm (từ −0,3 đến 3,5) và chưa có ý nghĩa thống kê. Phần đóng góp của bước mở rộng đồ thị và bước kiểm chứng cũng chưa có ý nghĩa thống kê.
- **Nhận biết điều khoản đã bị bãi bỏ vẫn khó.** ViLexGraph nhận đúng 5 trong 22 mẫu thuộc loại này.

Toàn bộ thí nghiệm là phân tích hậu kiểm. Đáp án và bộ lọc cùng dùng một kho hiệu lực, nên kết quả chưa phản ánh các lỗi có sẵn trong kho. Khóa luận trình bày đầy đủ các giới hạn này ở Chương 6 và Chương 7.

## Chạy thử

```bash
git clone https://github.com/cmtri2005/ViLexGraph.git
cd ViLexGraph
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

Kho mẫu 30 văn bản có sẵn trong repo. Các lệnh dưới đây dùng BM25 nên không cần GPU hay khóa API:

```bash
vilexgraph index dataset/sample
vilexgraph ask "Khung giờ khai thác cát, sỏi lòng sông được quy định thế nào?" \
    --as-of 2025-02-28 --as-of 2025-03-01 --lexical-only --no-llm
```

Để nhận câu trả lời hoàn chỉnh, chép `.env.example` thành `.env`, điền `OPENAI_API_KEY` rồi bỏ `--no-llm`. Lệnh sau mở trang web tại `http://127.0.0.1:8000`:

```bash
vilexgraph serve --lexical-only
```

<details>
<summary><strong>Chạy trên toàn bộ kho dữ liệu</strong></summary>

Tải bốn tệp `.jsonl.xz` ở trang [Releases](https://github.com/cmtri2005/ViLexGraph/releases) vào `dataset/corpus/`, rồi chạy:

```bash
(cd dataset/corpus && sha256sum -c SHA256SUMS)
pip install -e ".[dense]"
vilexgraph index dataset/corpus outputs/full.sqlite
vilexgraph embed --index outputs/full.sqlite
vilexgraph ask "..." --as-of 2025-03-01 --index outputs/full.sqlite --embed outputs/embed
```

Chỉ mục đầy đủ chiếm khoảng 4 GB. Bước `embed` phải mã hóa hơn một triệu đoạn văn, nên cần GPU. Khi truy vấn, máy cần khoảng 3 GB RAM để giữ các vector.

Muốn xây lại kho từ vbpl.vn, xem [hướng dẫn xây kho](docs/xay-kho.md).
</details>

## Đánh giá

Tính lại bảng kết quả từ dự đoán đã lưu, chỉ cần thư viện chuẩn của Python:

```bash
vilexgraph evaluate --table        # lượt thứ nhất, thêm r2 để xem lượt thứ hai
```

Chấm hệ thống của bạn trên ViLexTime:

```bash
vilexgraph evaluate predictions.jsonl --ci 2000
```

Mỗi dòng của tệp dự đoán có dạng `{"id": "...", "answer": "...", "answerable": true, "retrieved": [...], "citations": [...]}`. Đặt `answerable` là `false` khi hệ thống cho rằng quy định không còn hiệu lực.

Chạy lại một hệ thống trong bảng trên kho đầy đủ:

```bash
vilexgraph run --system vilexgraph --index outputs/full.sqlite --embed outputs/embed --out outputs/vilexgraph.jsonl
```

Tên của các hệ thống nằm trong [`systems.py`](src/vilexgraph/framework/systems.py). Câu trả lời do mô hình sinh qua API có thể khác đôi chút giữa các lượt chạy.

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
| :-- | :-- |
| [`src/vilexgraph/build/`](src/vilexgraph/build) | Thu thập văn bản, dựng phiên bản và khoảng hiệu lực |
| [`src/vilexgraph/framework/`](src/vilexgraph/framework) | Truy xuất, mở rộng đồ thị, sinh câu trả lời và kiểm chứng |
| [`scripts/`](scripts) | Các bước xây kho từ vbpl.vn |
| [`dataset/`](dataset) | ViLexTime, kho mẫu và hướng dẫn dữ liệu |
| [`results/predictions/`](results/predictions) | Dự đoán của các hệ thống ở hai lượt chạy |
| [`thesis/`](thesis) | Khóa luận, slide và mã nguồn LaTeX |
| [`demo/`](demo) | Bản trình diễn: [xem trực tuyến](https://vilexgraph.vercel.app), hoặc mở [`ViLexGraph.html`](demo/ViLexGraph.html) khi không có mạng |
| [`tests/`](tests) | Kiểm thử, gồm phép đối chiếu với số liệu trong khóa luận |

<details>
<summary><strong>Chạy kiểm thử</strong></summary>

```bash
pip install -e ".[dev]"
pytest
```
</details>

## Trích dẫn

```bibtex
@thesis{cao2026vilexgraph,
  title       = {Truy xuất tăng cường dựa trên đồ thị tri thức có nhận biết thời gian cho hỏi đáp pháp luật Việt Nam theo mốc hiệu lực},
  author      = {Cao, Minh Trí and Nguyễn, Minh Trí},
  type        = {Khóa luận tốt nghiệp},
  institution = {Trường Đại học Công nghệ Thông tin, ĐHQG-HCM},
  year        = {2026}
}
```

## Giấy phép

Mã nguồn dùng giấy phép [MIT](LICENSE). Bộ dữ liệu ViLexTime dùng giấy phép [CC BY 4.0](dataset/LICENSE). Hệ thống phục vụ nghiên cứu và không thay thế tư vấn pháp lý.
