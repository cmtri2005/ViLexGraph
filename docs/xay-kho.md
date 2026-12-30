# Xây kho dữ liệu từ vbpl.vn

Phần lớn người dùng chỉ cần tải kho có sẵn ở trang Releases. Tài liệu này dành cho người muốn thu thập lại hoặc mở rộng kho sang lĩnh vực khác.

Các lệnh chạy từ thư mục gốc của repo, sau khi đã `pip install -e .`. Dữ liệu trung gian nằm trong thư mục `data/` và không được đưa lên Git.

## 1. Thu thập văn bản

```bash
python scripts/collect_seeds.py                          # chọn văn bản hạt giống theo từ khóa
python scripts/build_graph.py --max-documents 40000      # tải văn bản và quan hệ giữa chúng
python scripts/expand_reverse.py                         # tìm văn bản đã sửa đổi, bãi bỏ các văn bản trên
python scripts/build_graph.py --max-documents 40000 --extra-seeds data/reverse_seeds.json
python scripts/fetch_histories.py                        # lịch sử hiệu lực
python scripts/fetch_provision_trees.py                  # cây Chương, Điều, Khoản, Điểm
```

Các script lưu kết quả sau từng văn bản, nên có thể dừng và chạy tiếp. Từ khóa của từng lĩnh vực nằm trong `src/vilexgraph/build/config.py`.

## 2. Dựng phiên bản và khoảng hiệu lực

Phần này chạy ngoại tuyến. Cần giữ đúng thứ tự, vì mỗi bước đọc kết quả của bước trước.

```bash
python scripts/attach_provision_text.py                  # gắn lời văn vào cây
python scripts/build_subtrees.py                         # tách Khoản, Điểm còn nằm chung trong một Điều
python scripts/build_eligibility.py                      # chọn văn bản đủ điều kiện
python scripts/build_store.py --with-subtrees            # tạo data/temporal.sqlite
python scripts/resolve_expiry_targets.py                 # điều khoản được vbpl.vn ghi là đã hết hiệu lực
python scripts/extract_provision_events.py               # đọc các lệnh sửa đổi, bổ sung, bãi bỏ
python scripts/apply_document_scope.py                   # văn bản bị bãi bỏ toàn bộ
python scripts/build_versions.py                         # chuỗi phiên bản và lan truyền hiệu lực
python scripts/build_corpus.py                           # kho truy xuất trong data/derived/corpus/
```

## 3. Lập chỉ mục và xuất kho

```bash
vilexgraph index data data/index.sqlite
python scripts/export_graph.py --index data/index.sqlite --store data/temporal.sqlite | xz -T0 > dataset/corpus/graph.jsonl.xz
```

Để có đủ bốn tệp như bản phát hành, nén thêm ba tệp `documents`, `asis` và `versions` trong `data/derived/corpus/` bằng `xz`.

Nội dung trên vbpl.vn thay đổi theo thời gian, nên kho thu thập lại sẽ khác bản ngày 17/09/2026. Bản phát hành còn có một số chỉnh sửa thủ công về khoảng hiệu lực sau khi đối chiếu với văn bản gốc. Muốn lặp lại đúng thí nghiệm, hãy dùng kho ở trang Releases.
