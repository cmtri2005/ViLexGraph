import { createRoot } from "react-dom/client";
import { useState, useEffect, useRef } from "react";
import {
  Network,
  Play,
  History,
  ArrowRight,
  ArrowLeft,
  Clock3,
  Layers,
  BookOpen,
  Route,
  ArrowLeftRight,
  X,
  RotateCcw,
  ChevronRight,
  ChevronLeft,
  Check,
  TriangleAlert,
  Library,
  CalendarDays,
} from "lucide-react";
import {
  examples,
  short,
  sand,
  bank,
  edu,
  dates,
  lookup,
  dateVN,
  findQ,
  getAnswer,
  type Sample,
} from "./service";
import { Source, Calendar, Cite, Illustration, Sheet } from "./ui";
import { Mechanism, Dataset, Research } from "./views";
import "./styles.css";
type View =
  | "home"
  | "answer"
  | "compare"
  | "mechanism"
  | "dataset"
  | "research";
const sections: View[] = ["home", "mechanism", "dataset", "research"];
const nav = ["Tra cứu", "Cơ chế", "ViLexTime", "Thực nghiệm"];
const topics = [
  "Phiên bản",
  "Lan truyền",
  "Truy xuất",
  "Cặp mẫu",
  "Kết quả",
  "Phân tích lỗi",
];
const icons = [Clock3, Layers, BookOpen, Route];
const initial = examples[0].date;
function Highlight({
  value,
  other,
}: {
  value: string | null;
  other?: string | null;
}) {
  if (!value) return <>Đã bị bãi bỏ</>;
  if (!other || value === other) return <>{value}</>;
  const a = value.split(/(\s+)/),
    b = other.split(/(\s+)/);
  let start = 0,
    end = 0;
  while (start < Math.min(a.length, b.length) && a[start] === b[start]) start++;
  while (
    end < Math.min(a.length, b.length) - start &&
    a[a.length - end - 1] === b[b.length - end - 1]
  )
    end++;
  return (
    <>
      {a.slice(0, start).join("")}
      <mark>{a.slice(start, a.length - end).join("")}</mark>
      {a.slice(a.length - end).join("")}
    </>
  );
}
function App() {
  const [view, setView] = useState<View>("home"),
    [q, setQ] = useState(sand),
    [date, setDate] = useState(initial),
    [second, setSecond] = useState("2025-03-01");
  const [source, open] = useState<Sample>(),
    [history, showHistory] = useState(false);
  const [recent, save] = useState<Sample[]>([]);
  const [step, setStep] = useState(-1),
    [sub, setSub] = useState(0);
  const [notice, notify] = useState("");
  const [status, setStatus] = useState(""),
    [answer, setAnswer] = useState<Sample>();
  const controller = useRef<AbortController | null>(null);
  const presenting = step >= 0;
  const navigate = (v: View, n = 0) => {
    controller.current?.abort();
    notify("");
    setStatus("");
    setView(v);
    setSub(n);
    open(undefined);
    showHistory(false);
    window.scrollTo(0, 0);
  };
  const go = (v: View, n = 0) => {
    setStep(-1);
    navigate(v, n);
  };
  const reset = () => {
    go("home");
    setQ("");
    setDate("");
    setAnswer(undefined);
  };
  function present(n: number) {
    if (n < 0 || n > 5) {
      go("home");
      setDate(initial);
      setQ(sand);
      return;
    }
    setStep(n);
    if (!n) {
      setQ(sand);
      setDate(initial);
      setSecond("2025-03-01");
      navigate("compare");
    } else if (n < 3) navigate("mechanism", n - 1);
    else if (n === 3) navigate("dataset");
    else navigate("research", n === 4 ? 1 : 3);
  }
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (
        !presenting ||
        history ||
        source ||
        /INPUT|TEXTAREA|SELECT/.test((e.target as HTMLElement).tagName)
      )
        return;
      if (e.key === "ArrowRight" && step < 5) present(step + 1);
      if (e.key === "ArrowLeft" && step > 0) present(step - 1);
      if (e.key === "Escape") present(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  async function ask(question: string, d: string) {
    if (!question.trim() || !d) return;
    const key = findQ(question) ?? question.trim();
    go("answer");
    setQ(key);
    setDate(d);
    setAnswer(undefined);
    setStatus("wait");
    const req = new AbortController();
    controller.current = req;
    try {
      const item = await getAnswer(key, d, req.signal);
      if (req.signal.aborted) return;
      setStatus("");
      setAnswer(item);
      if (item)
        save((prev) =>
          [item, ...prev.filter((x) => x.id !== item.id)].slice(0, 12),
        );
    } catch {
      if (!req.signal.aborted) setStatus("error");
    }
  }
  function compare() {
    const options = dates(q);
    setSecond(
      (
        options.find(
          (x) => x.date !== date && x.strategy === answer?.strategy,
        ) || options.find((x) => x.date !== date)
      )?.date || "",
    );
    go("compare");
  }
  const suggestions = dates(q);
  const chips = (current: string, cb: (d: string) => void) => (
    <div className="chips">
      {suggestions.map((x) => (
        <button
          key={x.id}
          aria-pressed={x.date === current}
          onClick={() => cb(x.date)}
        >
          {dateVN(x.date)}
        </button>
      ))}
    </div>
  );
  const back = (
    <button className="link" onClick={() => go("home")}>
      <ArrowLeft /> Chỉnh câu hỏi
    </button>
  );
  const match = [lookup(q, date), lookup(q, second)];
  const updateDate = (i: number, d: string) => {
    if (d && d === (i ? date : second)) {
      notify("Hãy chọn hai ngày khác nhau để so sánh.");
      return;
    }
    notify("");
    (i ? setSecond : setDate)(d);
  };
  return (
    <>
      <header>
        <div className="top">
          <button className="brand" onClick={() => go("home")}>
            <svg viewBox="0 0 36 36" width="35" height="35">
              <path
                d="M6 8L30 8L18 29Z"
                stroke="#3346b8"
                fill="none"
                strokeWidth="3"
              />
              {[
                [6, 8],
                [30, 8],
                [18, 29],
              ].map(([x, y]) => (
                <circle
                  key={x}
                  cx={x}
                  cy={y}
                  r="5.5"
                  fill={x === 18 ? "#007872" : "#3346b8"}
                />
              ))}
            </svg>
            ViLexGraph
          </button>
          <nav>
            {nav.map((v, i) => (
              <button
                key={v}
                aria-current={
                  (view === "compare" || view === "answer" ? "home" : view) ===
                  sections[i]
                    ? "page"
                    : undefined
                }
                onClick={() => go(sections[i])}
              >
                {v}
              </button>
            ))}
          </nav>
          <div className="tools">
            <span className="demo">Dữ liệu minh họa</span>
            <button
              className="icon"
              aria-label="Lịch sử tra cứu"
              title="Lịch sử tra cứu"
              onClick={() => showHistory(true)}
            >
              <History />
            </button>
            <button
              className="outline"
              onClick={() => present(presenting ? -1 : 0)}
            >
              {presenting ? (
                <>
                  <X />
                  Thoát
                </>
              ) : (
                <>
                  <Play />
                  Trình diễn
                </>
              )}
            </button>
          </div>
        </div>
      </header>
      <main className={presenting ? "present" : ""} key={view}>
        {view === "home" && (
          <section className="home">
            <Illustration />
            <h1>Tra cứu pháp luật theo ngày</h1>
            <p>
              Chọn một câu hỏi mẫu và ngày áp dụng để xem phiên bản tương ứng.
            </p>
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                ask(q, date);
              }}
            >
              <textarea
                required
                aria-label="Câu hỏi"
                placeholder="Nhập câu hỏi hoặc chọn ví dụ bên dưới…"
                value={short(q)}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
                    e.preventDefault();
                    e.currentTarget.form?.requestSubmit();
                  }
                }}
              />
              <div className="row">
                <div className="dateGroup">
                  <small>Ngày áp dụng</small>
                  <Calendar date={date} set={setDate} />
                </div>
                <button className="primary" disabled={!q.trim() || !date}>
                  Xem câu trả lời <ArrowRight />
                </button>
              </div>
            </form>
            <div className="row homeLabel">
              <b>Câu hỏi mẫu</b>
              <button className="link" onClick={() => go("dataset", 1)}>
                Thư viện 706 mẫu <ChevronRight />
              </button>
            </div>
            <div className="examples">
              {examples.map(({ label, hint, q: q1, date: d }, i) => {
                const Icon = icons[i];
                return (
                  <button
                    className="panel"
                    key={label}
                    aria-pressed={q1 === q}
                    onClick={() => {
                      setQ(q1);
                      setDate(d);
                    }}
                  >
                    <span className={"tile t" + i}>
                      <Icon />
                    </span>
                    <strong>{label}</strong>
                    <small>{hint}</small>
                  </button>
                );
              })}
            </div>
          </section>
        )}
        {view === "answer" && (
          <section className="narrow">
            <div className="row">
              {back}
              <button className="link" onClick={reset}>
                Câu hỏi mới
              </button>
            </div>
            <h1>{short(q)}</h1>
            <div className="row">
              <span className="badge">
                <CalendarDays />
                {dateVN(date)}
              </span>
              {chips(date, (d) => ask(q, d))}
            </div>
            <div className="panel answer" aria-live="polite">
              {status === "wait" ? (
                <p className="loading">Đang mở dữ liệu mẫu…</p>
              ) : status === "error" ? (
                <>
                  <h2>Không tải được dữ liệu</h2>
                  <button
                    className="primary"
                    onClick={() => {
                      window.history.replaceState(null, "", location.pathname);
                      ask(q, date);
                    }}
                  >
                    Thử lại
                  </button>
                </>
              ) : answer ? (
                <>
                  <div className="row">
                    <b>Đáp án tham chiếu</b>
                    <span
                      className={"badge " + (!answer.active ? "red" : "teal")}
                    >
                      {answer.active ? "Còn hiệu lực" : "Đã bị bãi bỏ"}
                    </span>
                  </div>
                  <h2 className={q === sand ? "hours" : ""}>
                    {answer.answer || "Điều khoản đã bị bãi bỏ tại ngày hỏi."}
                  </h2>
                  {answer.id.startsWith("demo") && <p>{answer.context}</p>}
                  <Cite x={answer} open={open} />
                </>
              ) : (
                <>
                  <h2>
                    {suggestions.length
                      ? "Chưa có dữ liệu cho ngày này"
                      : "Chưa có dữ liệu minh họa cho câu hỏi này"}
                  </h2>
                  <p>
                    {suggestions.length
                      ? "Chọn một mốc được gợi ý ở trên."
                      : "Ứng dụng chỉ hiển thị các mẫu có sẵn. Tìm câu tương tự trong ViLexTime."}
                  </p>
                  <button className="outline" onClick={() => go("dataset", 1)}>
                    <Library /> Mở thư viện mẫu
                  </button>
                </>
              )}
            </div>
            {answer && (
              <div className="actions">
                <button className="primary" onClick={compare}>
                  <ArrowLeftRight />
                  So sánh theo ngày
                </button>
                {q === bank ? (
                  <button className="outline" onClick={() => go("mechanism")}>
                    <Network />
                    Xem lan truyền
                  </button>
                ) : q === edu ? (
                  <button className="outline" onClick={() => go("dataset")}>
                    So sánh hai hệ
                  </button>
                ) : null}
              </div>
            )}
          </section>
        )}
        {view === "compare" && (
          <section>
            {!presenting && back}
            <div className="heading">
              <div>
                <h1>So sánh theo ngày</h1>
                <p>{short(q)}</p>
              </div>
              <button
                className="outline"
                onClick={() => {
                  notify("");
                  setSecond(date);
                  setDate(second);
                }}
              >
                <ArrowLeftRight />
                Đảo ngày
              </button>
            </div>
            {q === sand && (
              <div className={date > second ? "timeline reverse" : "timeline"}>
                <span>01/03/2025 · NĐ 10/2025 có hiệu lực</span>
              </div>
            )}
            {notice && (
              <div role="alert" className="note warn">
                {notice}
              </div>
            )}
            {date !== second &&
              match[0]?.version &&
              match[0]?.version === match[1]?.version && (
                <div className="note">Cùng phiên bản tại hai mốc.</div>
              )}
            <div className="grid2">
              {[date, second].map((d, i) => {
                const x = match[i],
                  setter = (d: string) => updateDate(i, d);
                return (
                  <article
                    key={i}
                    className={
                      "panel compare " +
                      ((i === 0 ? date > second : second > date) ? "new" : "")
                    }
                  >
                    <Calendar label={"Mốc " + (i + 1)} date={d} set={setter} />
                    {x ? (
                      <>
                        <small>
                          {q === sand
                            ? "Khung giờ theo quy định"
                            : x.active
                              ? "Đáp án tham chiếu"
                              : "Trạng thái điều khoản"}
                        </small>
                        <h2 className={q === sand ? "hours" : ""}>
                          {q === sand ? (
                            x.answer
                          ) : (
                            <Highlight
                              value={x.answer}
                              other={match[1 - i]?.answer}
                            />
                          )}
                        </h2>
                        <Cite x={x} open={open} />
                        {q === sand && (
                          <div className="baseline">
                            <b>Hybrid RAG</b>05:00 – 19:00
                            <span
                              className={
                                "badge " + (d === initial ? "warn" : "teal")
                              }
                            >
                              {d === initial ? (
                                <>
                                  <TriangleAlert />
                                  Sai phiên bản
                                </>
                              ) : (
                                <>
                                  <Check />
                                  Đúng
                                </>
                              )}
                            </span>
                          </div>
                        )}
                      </>
                    ) : (
                      <p>Chưa có dữ liệu cho mốc này. Chọn ngày bên dưới.</p>
                    )}
                    {(!x || suggestions.length > 2) && chips(d, setter)}
                  </article>
                );
              })}
            </div>
            <div className="row ending">
              <small>
                {q === sand
                  ? "Nguồn · Slide 2–3"
                  : q === bank
                    ? "Nguồn · Slide 9"
                    : "Nguồn · ViLexTime"}
              </small>
              <button
                className="link"
                onClick={() => {
                  notify("");
                  const other = suggestions.find(
                    (x) =>
                      x.date !== answer?.date &&
                      x.strategy === answer?.strategy,
                  );
                  setDate(
                    presenting ? initial : answer?.date || suggestions[0].date,
                  );
                  setSecond(
                    presenting
                      ? "2025-03-01"
                      : other?.date || suggestions.at(-1)!.date,
                  );
                }}
              >
                <RotateCcw />
                Đặt lại
              </button>
            </div>
          </section>
        )}
        {view === "mechanism" && <Mechanism sub={sub} set={setSub} key={sub} />}
        {view === "dataset" && (
          <Dataset sub={sub} set={setSub} ask={ask} open={open} />
        )}
        {view === "research" && <Research sub={sub} set={setSub} />}
      </main>
      {presenting ? (
        <div className="presenter">
          <button aria-label="Bắt đầu lại" onClick={() => present(0)}>
            <RotateCcw />
          </button>
          <button
            disabled={!step}
            onClick={() => present(step - 1)}
            aria-label="Quay lại"
          >
            <ChevronLeft />
          </button>
          <div>
            {topics.map((t, i) => (
              <button
                aria-pressed={step === i}
                key={t}
                onClick={() => present(i)}
              >
                {i + 1}. {t}
              </button>
            ))}
          </div>
          <b>
            {step + 1}/6 · {topics[step]}
          </b>
          <button onClick={() => present(step === 5 ? -1 : step + 1)}>
            {step === 5 ? "Kết thúc" : "Tiếp"}
            <ChevronRight />
          </button>
        </div>
      ) : (
        <footer>
          ViLexGraph · UIT{" "}
          <span>Minh họa nghiên cứu, không thay thế tư vấn pháp lý.</span>
        </footer>
      )}
      {source && <Source x={source} close={() => open(undefined)} />}
      {history && (
        <Sheet title="Lịch sử trong phiên" close={() => showHistory(false)}>
          {recent.length ? (
            <>
              {recent.map((x) => (
                <button
                  key={x.id}
                  className="history"
                  onClick={() => ask(x.q, x.date)}
                >
                  {short(x.q)}
                  <small>{dateVN(x.date)}</small>
                </button>
              ))}
              <button className="link" onClick={() => save([])}>
                Xóa lịch sử
              </button>
            </>
          ) : (
            <p>Chưa có lượt tra cứu nào trong phiên này.</p>
          )}
        </Sheet>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
