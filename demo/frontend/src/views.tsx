import { useState } from "react";
import {
  ChevronRight,
  ArrowDown,
  Search,
  CheckCircle2,
  XCircle,
  Layers,
  BookOpen,
  GitBranch,
  Database,
  ShieldCheck,
  ArrowRight,
} from "lucide-react";
import {
  edu,
  library,
  lookup,
  normalize,
  mode,
  modes,
  dateVN,
  short,
  type Sample,
} from "./service";
import { Heading, Tabs } from "./ui";
type Nav = { sub: number; set: (v: number) => void };
const flow = [
  [
    "Dựng kho phiên bản",
    "Văn bản nguồn và lệnh tác động",
    "Tách cây văn bản, định vị nơi sửa, tạo phiên bản và tính khoảng hiệu lực qua cấp cha.",
    "17.333 văn bản · 1.477.107 phiên bản theo báo cáo",
  ],
  [
    "Nhánh chính",
    "Câu hỏi x và ngày áp dụng t",
    "Lọc các phiên bản đủ điều kiện theo t trước khi chọn top-K. BM25 tìm theo từ khóa, embedding tìm theo ngữ nghĩa. RRF cộng 1/(60 + hạng) cho mỗi danh sách có chứa đoạn đó.",
    "Tối đa 20 kết quả chính",
  ],
  [
    "Nhánh bổ sung",
    "Tối đa 5 kết quả BM25 chưa lọc",
    "Dùng khoản 4 để tìm lên Điều 8. Lấy tối đa 3 lệnh đã có hiệu lực cho mỗi đích. Một đoạn cũ có thể giúp định vị nhưng không thể dùng làm quy định còn hiệu lực.",
    "Lệnh bãi bỏ Điều 8 từ Thông tư 14/2016/TT-NHNN",
  ],
  [
    "Hợp nhất và sinh",
    "Danh sách chính và lệnh bổ sung",
    "Loại trùng, nối lệnh vào cuối danh sách. Mô hình chỉ nhận các đoạn nằm trong ngân sách 8.192 token, nên có lệnh trong danh sách chưa chắc đã có trong lời nhắc.",
    "Câu trả lời · Trạng thái hiệu lực · Nhãn căn cứ",
  ],
  [
    "Kiểm chứng trích dẫn",
    "Nhãn nguồn và ngày áp dụng",
    "Kiểm tra nhãn có trỏ đến căn cứ đã cung cấp và nguồn có đúng thời điểm. Nếu sai thời gian, bỏ căn cứ không hợp lệ và thử sinh lại một lần khi còn nguồn.",
    "Giới hạn · Chưa kiểm tra được mọi kết luận có được lời văn hỗ trợ hay không.",
  ],
];
function Pipeline() {
  const [i, pick] = useState(2);
  const step = (n: number) => {
    const Icon = [Database, Layers, GitBranch, BookOpen, ShieldCheck][n];
    return (
      <button aria-pressed={i === n} onClick={() => pick(n)}>
        <Icon />
        {flow[n][0]}
      </button>
    );
  };
  return (
    <div className="split">
      <div className="panel dots flow">
        {step(0)}
        <ArrowDown />
        <div className="branches">
          {step(1)}
          {step(2)}
        </div>
        <ArrowDown />
        {step(3)}
        <ArrowDown />
        {step(4)}
      </div>
      <aside className="panel">
        <span className="badge">Minh họa cơ chế</span>
        <h2>{flow[i][0]}</h2>
        <small>Đầu vào</small>
        <b>{flow[i][1]}</b>
        <p>{flow[i][2]}</p>
        <div className="note">{flow[i][3]}</div>
        <button className="link" onClick={() => pick((i + 1) % 5)}>
          {i === 4 ? "Xem từ đầu" : "Bước tiếp"}
          <ArrowRight />
        </button>
      </aside>
    </div>
  );
}
function Inheritance() {
  const [after, setDate] = useState(true),
    [prop, toggle] = useState(true),
    [focus, select] = useState(2);
  const removed = after && prop;
  const nodes = [
    "Thông tư 30/2014/TT-NHNN",
    "Điều 8",
    "Khoản 4",
    "Thông tư 14/2016/TT-NHNN",
  ];
  const status = [
    "Còn hiệu lực",
    after ? "Bị bãi bỏ" : "Còn hiệu lực",
    removed ? "Bị loại" : "Đủ điều kiện",
    after ? "Đã có hiệu lực" : "Chưa áp dụng",
  ];
  const info = [
    "Ngày hiệu lực của cả thông tư chưa đủ để quyết định một khoản có được dùng hay không.",
    after
      ? "Lệnh bãi bỏ nhắm vào Điều 8, có hiệu lực từ ngày 01/07/2016."
      : "Ngày 30/06/2016 vẫn nằm trước mốc bãi bỏ.",
    removed
      ? "Điều 8 hết hiệu lực từ ngày 01/07/2016. Khoản 4 thuộc Điều 8 nên bị loại dù chưa có ngày kết thúc riêng."
      : after
        ? "Chỉ xét khoảng riêng khiến bộ lọc vẫn giữ khoản 4 sau khi Điều 8 bị bãi bỏ. Đây là lỗi của cách lọc cục bộ."
        : "Điều 8 vẫn còn hiệu lực ở ngày này. Cả hai cách lọc đều giữ khoản 4.",
    "Thông tư này bãi bỏ Điều 8 từ ngày 01/07/2016. Lệnh không cần nhắc riêng đến khoản 4.",
  ];
  const node = (i: number) => (
    <button
      onClick={() => select(i)}
      aria-pressed={focus === i}
      className={
        "node " +
        (i === 3
          ? "violet"
          : (i === 1 && after) || (i === 2 && removed)
            ? "red"
            : "teal")
      }
    >
      <small>{status[i]}</small>
      <strong>{nodes[i]}</strong>
    </button>
  );
  return (
    <div className="split">
      <div className="panel dots graph">
        <div className="tree">
          {node(0)}
          <ArrowDown />
          {node(1)}
          <ArrowDown className={removed ? "danger" : ""} />
          {node(2)}
        </div>
        <div className="edge">
          <small>Bãi bỏ</small>
          <span>⟵</span>
        </div>
        {node(3)}
      </div>
      <aside className="panel">
        <small>Ngày áp dụng</small>
        <Tabs
          names={["30/06/2016", "01/07/2016"]}
          value={+after}
          select={(n) => {
            setDate(!!n);
            select(2);
          }}
        />
        <button
          className="switch row"
          role="switch"
          aria-checked={prop}
          onClick={() => {
            toggle(!prop);
            select(2);
          }}
        >
          Tính cả cấp trên <i />
        </button>
        <h2>{nodes[focus]}</h2>
        <p>{info[focus]}</p>
        <div className={"note " + (removed ? "red" : after ? "warn" : "teal")}>
          <b>Khoản 4 · {status[2]}</b>
          <br />
          {prop ? "Khoảng riêng ∩ hiệu lực cấp cha" : "Chỉ xét khoảng riêng"}
        </div>
      </aside>
    </div>
  );
}
export function Mechanism({ sub, set }: Nav) {
  return (
    <>
      <Heading
        title={sub ? "Truy xuất và kiểm chứng" : "Lan truyền hiệu lực"}
        sub={
          sub
            ? "Chọn từng bước để xem đầu vào và kết quả."
            : "Chọn một nút hoặc đổi mốc để xem điều kiện truy xuất."
        }
      >
        <Tabs names={["Lan truyền", "Quy trình"]} value={sub} select={set} />
      </Heading>
      {sub ? <Pipeline /> : <Inheritance />}
      <p className="muted">
        Minh họa cơ chế ·{" "}
        {sub ? "Slide 7, 10 · Thuật toán 4" : "Slide 9 · Phụ lục W"} · Trạng
        thái lọc không phải kết luận của mô hình.
      </p>
    </>
  );
}
function Browser({
  ask,
  open,
}: {
  ask: (q: string, d: string) => void;
  open: (x: Sample) => void;
}) {
  const [search, filter] = useState(""),
    [group, choose] = useState(-1),
    [page, jump] = useState(0);
  const items = library.filter(
    (x) =>
      (group === -1 || mode(x) === group) &&
      normalize(
        x.q + " " + x.title + " " + x.cite + " " + dateVN(x.date),
      ).includes(normalize(search)),
  );
  const count = Math.ceil(items.length / 8);
  return (
    <div className="panel">
      <div className="row">
        <label className="search">
          <Search />
          <input
            aria-label="Tìm mẫu"
            placeholder="Tìm câu hỏi, số hiệu, ngày…"
            value={search}
            onChange={(e) => {
              filter(e.target.value);
              jump(0);
            }}
          />
        </label>
        <Tabs
          names={["Tất cả", ...modes]}
          value={group + 1}
          select={(i) => {
            choose(i - 1);
            jump(0);
          }}
        />
      </div>
      <p>
        {items.length} mẫu · {new Set(items.map((x) => x.q)).size} câu hỏi
      </p>
      {items.slice(page * 8, page * 8 + 8).map((x) => (
        <div key={x.id} className="item">
          <button onClick={() => ask(x.q, x.date)}>
            <small>
              {dateVN(x.date)} · {modes[mode(x)]} · {x.title}
            </small>
            {x.q}
          </button>
          <button className="link" onClick={() => open(x)}>
            Căn cứ <ChevronRight />
          </button>
        </div>
      ))}
      {!items.length ? (
        <p>Không có mẫu phù hợp. Hãy thử từ khóa khác.</p>
      ) : (
        <div className="row ending">
          <button disabled={!page} onClick={() => jump(page - 1)}>
            Trước
          </button>
          Trang {page + 1} / {count}
          <button disabled={page + 1 === count} onClick={() => jump(page + 1)}>
            Sau
          </button>
        </div>
      )}
    </div>
  );
}
export function Dataset({
  sub,
  set,
  ask,
  open,
}: Nav & { ask: (q: string, d: string) => void; open: (x: Sample) => void }) {
  const [show, reveal] = useState(2),
    [expanded, expand] = useState(false);
  const cols = ["28/11/2024", "01/03/2026"];
  return (
    <>
      <Heading
        title={sub ? "Thư viện ViLexTime" : "Một câu hỏi, hai ngày áp dụng"}
        sub="ViLexTime · 196 câu hỏi thuộc 172 văn bản"
      >
        <Tabs names={["Cặp mẫu", "Thư viện"]} value={sub} select={set} />
      </Heading>
      {sub ? (
        <Browser ask={ask} open={open} />
      ) : (
        <>
          <section className="panel table">
            <h2>{short(edu)}</h2>
            <p>Điểm c khoản 2 Điều 31 Nghị định 120/2021/NĐ-CP</p>
            <div className="matrix">
              <strong>Phương pháp</strong>
              {cols.map((v, i) => (
                <button
                  key={v}
                  className="link"
                  onClick={() =>
                    open(lookup(edu, i ? "2026-03-01" : "2024-11-28")!)
                  }
                >
                  {v} <ChevronRight />
                </button>
              ))}
              <b>Đúng cả cặp</b>
            </div>
            {["Đáp án", "Hybrid RAG", "ViLexGraph"]
              .slice(0, show + 1)
              .map((t, i) => (
                <div key={t} className={"matrix r" + i}>
                  <b>{t}</b>
                  <span>{!i ? "xã, phường, " : ""}thị trấn</span>
                  <span>
                    {!i ? "xã, phường, " : ""}
                    <mark>{i === 1 ? "thị trấn" : "đặc khu"}</mark>
                  </span>
                  <span>
                    {!i ? (
                      "—"
                    ) : i === 1 ? (
                      <span className="badge warn">Không</span>
                    ) : (
                      <span className="badge teal">Có</span>
                    )}
                  </span>
                </div>
              ))}
            <div className="row">
              <small>Cụm từ trích · Phụ lục Y · r1</small>
              <button className="link" onClick={() => reveal((show + 1) % 3)}>
                {["Hiện Hybrid RAG", "Hiện ViLexGraph", "Ẩn dự đoán"][show]}
              </button>
            </div>
          </section>
          <section className="panel distribution">
            <button
              className="row"
              aria-expanded={expanded}
              onClick={() => expand(!expanded)}
            >
              <h2>706 mẫu đánh giá</h2>
              <span className="link">
                {expanded ? "Thu gọn" : "Cách xây dựng"} <ChevronRight />
              </span>
            </button>
            <div className="stack">
              {[311, 313, 82].map((n) => (
                <i key={n} style={{ flex: n }} />
              ))}
            </div>
            <div className="legend">
              {modes.map((v, i) => (
                <span key={i}>
                  <i />
                  {[311, 313, 82][i]} · {v}
                </span>
              ))}
            </div>
            {expanded && (
              <>
                <p>
                  Nhóm soạn câu hỏi, tạo nhiều mốc rồi cho hai người gán nhãn
                  độc lập. Từ 722 mẫu, nhóm loại 14 sau phân xử và 2 cần nhiều
                  điều khoản. Còn 706 mẫu.
                </p>
                <p>
                  311 mẫu giữa khoảng thuộc 155 chuỗi phiên bản dùng cho đánh
                  giá chính. 313 mẫu sát mốc kiểm tra ngày chuyển tiếp. 82 mẫu
                  đối chứng gồm 41 giữa khoảng và 41 sát mốc.
                </p>
                <button className="link" onClick={() => set(1)}>
                  Khám phá dữ liệu <ArrowRight />
                </button>
              </>
            )}
          </section>
        </>
      )}
    </>
  );
}
const stats = [
  ["Hybrid RAG", 53.1, 29.6, 27, 28.4, 4.9],
  ["Hybrid RAG + lọc văn bản", 65.6, 49.2, 46.6, 18.3, 30.3],
  ["Versioned RAG", 56.9, 42.8, 36.3, 5.4, 22.1],
  ["Versioned RAG + lọc phiên bản", 71.1, 65, 60.1, 0.4, 64.8],
  ["ViLexGraph", 71.1, 66.6, 62.4, 0, 65.6],
] as const;
const metrics = [
  "TV-Recall@10 ↑",
  "Accuracy ↑",
  "Joint Accuracy ↑",
  "WV ↓",
  "TCS ↑",
];
const formula = [
  "Có căn cứ đúng trong 10 kết quả đầu / 311 mẫu",
  "Số câu trả lời đúng / 311 mẫu",
  "Đúng nội dung và dẫn ít nhất một căn cứ đúng / 311 mẫu",
  "Dùng đoạn chỉ có ở phiên bản khác / 257 mẫu có đoạn tương phản",
  "Số cặp trả lời đúng ở cả hai mốc / 122 cặp",
];
function Bars({ rows }: { rows: [string, number][] }) {
  return (
    <div className="bars">
      {rows.map(([name, n]) => (
        <div key={name}>
          <span>{name}</span>
          <div>
            <i style={{ width: n + "%" }} />
          </div>
          <b>{n.toFixed(1).replace(".", ",")}%</b>
        </div>
      ))}
    </div>
  );
}
export function Research({ sub, set }: Nav) {
  const [metric, choose] = useState(1);
  return (
    <>
      <Heading
        title="Kết quả thực nghiệm"
        sub="Tập chính · 311 mẫu · GPT-4o mini · Lượt r1"
      >
        <Tabs
          names={[
            "RQ1 · Lỗi",
            "RQ2 · So sánh",
            "RQ3 · Thành phần",
            "Phân tích lỗi",
          ]}
          value={sub}
          select={set}
        />
      </Heading>
      {sub === 0 && (
        <div className="split">
          <div className="panel">
            <h2>Sai phiên bản khi bỏ qua ngày</h2>
            <p>WV ↓ · 257 mẫu có đoạn phân biệt</p>
            <Bars
              rows={[
                ["BM25 kèm tiêu đề", 26.1],
                ["Truy xuất vectơ", 27.2],
                ["Hybrid RAG", 28.4],
                ["RAG-Fusion + HyDE", 30.7],
                ["GraphRAG (PPR)", 27.6],
                ["GraphRAG (cây điều khoản)", 28.8],
              ]}
            />
          </div>
          <aside className="panel">
            <h2>Khi cấp sẵn căn cứ</h2>
            <p>Accuracy ↑ · Thử nghiệm Oracle</p>
            <Bars
              rows={[
                ["Không có căn cứ", 0.6],
                ["Bản mới nhất", 45.3],
                ["Bản đúng ngày", 96.1],
              ]}
            />
            <div className="note">
              Cấp bản đúng ngày thay cho bản mới nhất giúp tăng 50,8 điểm phần
              trăm. Thử nghiệm này bỏ qua bước tự tìm căn cứ.
            </div>
          </aside>
        </div>
      )}
      {sub === 1 && (
        <div className="split">
          <div className="panel">
            <div className="row">
              <h2>So sánh theo độ đo</h2>
              <select
                aria-label="Độ đo"
                value={metric}
                onChange={(e) => choose(+e.target.value)}
              >
                {metrics.map((m, i) => (
                  <option key={m} value={i}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
            <Bars rows={stats.map((r) => [r[0], Number(r[metric + 1])])} />
            <div className="note">
              {formula[metric]}
              {metric === 3 &&
                ". 0% chỉ có nghĩa bộ chấm không ghi nhận lỗi này trên tập xét."}
            </div>
          </div>
          <aside className="panel">
            <h2>Đúng cả hai mốc</h2>
            <div className="row stat">
              Hybrid RAG <strong>6/122 cặp</strong>
            </div>
            <div className="row stat">
              ViLexGraph <strong>80/122 cặp</strong>
            </div>
            <div className="note">
              Accuracy so với Hybrid RAG<h2>+37,0 điểm phần trăm</h2>KTC 95%
              [31,1 ; 42,9]
            </div>
            <p>
              So với Versioned RAG có lọc, chênh lệch +1,6 điểm với KTC [−0,3 ;
              3,5]. Chưa đủ bằng chứng về ưu thế ổn định.
            </p>
          </aside>
        </div>
      )}
      {sub === 2 && (
        <div className="split">
          <section className="panel">
            <h2>Đổi bộ lọc trên cùng kho phiên bản</h2>
            <p>Accuracy ↑ · Tắt mở rộng, kiểm chứng và xếp hạng lại</p>
            <Bars
              rows={[
                ["Ngày hiệu lực văn bản", 37],
                ["Phiên bản cục bộ", 65.3],
                ["Có lan truyền", 66.2],
              ]}
            />
            <div className="note">
              <b>+28,3 điểm phần trăm</b> khi chuyển từ văn bản sang phiên bản.
              KTC 95% [23,5 ; 33,1].
            </div>
            <p>
              Lan truyền tăng khoảng 1,0 điểm theo số đếm gốc. KTC [−0,3 ; 2,5]
              chứa 0. Mức 49,2% ở RQ2 dùng kho văn bản gốc.
            </p>
          </section>
          <aside className="panel">
            <h2>Tắt từng thành phần</h2>
            <Bars
              rows={[
                ["Bỏ mở rộng", 65.9],
                ["Bỏ kiểm chứng", 66.6],
                ["Hệ đầy đủ", 66.6],
              ]}
            />
            <div className="note">
              Bật mở rộng đồ thị làm tỷ lệ ngữ cảnh có căn cứ đúng tăng từ 77,5%
              lên 81,4%.
            </div>
          </aside>
        </div>
      )}
      {sub === 3 && (
        <>
          <div className="split">
            <div className="panel">
              <h2>22 mẫu sau khi bãi bỏ</h2>
              <p>Tìm được lệnh chưa đảm bảo kết luận đúng.</p>
              <div className="grid2">
                <div className="note">
                  <CheckCircle2 /> Có lệnh trong ngữ cảnh<h2>4/11 đúng</h2>7 câu
                  vẫn trả lời nội dung
                </div>
                <div className="note warn">
                  <XCircle /> Thiếu lệnh<h2>1/11 đúng</h2>10 câu vẫn trả lời nội
                  dung
                </div>
              </div>
              <h2 className="summary">
                5/22 đúng trạng thái · 3/22 dẫn đúng lệnh
              </h2>
            </div>
            <aside className="panel">
              <h2>104 câu sai trên 311 mẫu</h2>
              {[
                "Trích thiếu nội dung",
                "Thiếu căn cứ đúng",
                "Bỏ sót bãi bỏ",
                "Báo nhầm hết hiệu lực",
              ].map((t, i) => (
                <div className="row stat" key={t}>
                  {t}
                  <strong>{[44, 38, 17, 5][i]}</strong>
                </div>
              ))}
            </aside>
          </div>
          <div className="note">
            Giới hạn · Lịch sử sửa đổi còn thiếu. Đáp án và bộ lọc dùng chung
            kho. Cần đánh giá độc lập trên câu hỏi thực tế và kiểm tra bãi bỏ
            trước khi sinh.
          </div>
        </>
      )}
      <div className="row ending">
        <small>
          Nguồn ·{" "}
          {
            [
              "Slide 15",
              "Slide 16, 18 · Bảng 6.3",
              "Slide 17–18 · Phụ lục A",
              "Slide 19–21 · Phụ lục Z",
            ][sub]
          }
        </small>
        <button className="link" onClick={() => set((sub + 1) % 4)}>
          {
            [
              "So sánh hệ",
              "Đóng góp thành phần",
              "Phân tích lỗi",
              "Quay lại RQ1",
            ][sub]
          }
          <ChevronRight />
        </button>
      </div>
    </>
  );
}
