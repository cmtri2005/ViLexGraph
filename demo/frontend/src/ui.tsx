import { ReactNode, useEffect, useRef } from "react";
import {
  X,
  ArrowRight,
  BookOpen,
  CalendarDays,
  ExternalLink,
  FileText,
} from "lucide-react";
import { type Sample, dateVN, sand } from "./service";
export function Heading({
  title,
  sub,
  children,
}: {
  title: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      {children}
    </div>
  );
}
export function Tabs({
  names,
  value,
  select,
}: {
  names: string[];
  value: number;
  select: (n: number) => void;
}) {
  return (
    <div className="tabs">
      {names.map((t, i) => (
        <button key={t} aria-pressed={i === value} onClick={() => select(i)}>
          {t}
        </button>
      ))}
    </div>
  );
}
export function Sheet({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      aria-label={title}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (
          e.target === ref.current &&
          e.clientX < ref.current!.getBoundingClientRect().left
        )
          close();
      }}
    >
      <div className="sheetHeader">
        <h2>{title}</h2>
        <button aria-label="Đóng" onClick={close}>
          <X />
        </button>
      </div>
      <div className="sheetContent">{children}</div>
    </dialog>
  );
}
export function Source({ x, close }: { x: Sample; close: () => void }) {
  const demo = x.id.startsWith("demo");
  return (
    <Sheet title="Chi tiết căn cứ" close={close}>
      <span className="badge">
        <FileText />
        {x.title}
      </span>
      <h2>{x.cite}</h2>
      <p>Ngày áp dụng · {dateVN(x.date)}</p>
      <div className="note">
        <b>
          {x.active ? "Còn hiệu lực tại mốc hỏi" : "Đã bị bãi bỏ tại mốc hỏi"}
        </b>
        {x.active && (
          <p>
            {x.start ? "Từ " + dateVN(x.start) : "Chưa rõ ngày bắt đầu"}
            {x.end
              ? " đến trước " + dateVN(x.end)
              : " · Chưa có ngày kết thúc trong dữ liệu"}
          </p>
        )}
      </div>
      <h3>
        {demo
          ? "Tóm tắt ví dụ"
          : x.active
            ? "Trích đoạn trong ViLexTime"
            : "Trạng thái tham chiếu"}
      </h3>
      <blockquote>
        {x.context ||
          "Mẫu này ghi nhận điều khoản đã bị bãi bỏ. Dữ liệu hiển thị không có toàn văn lệnh bãi bỏ."}
      </blockquote>
      {demo ? (
        <p>
          Nguồn · Slide {x.q === sand ? "2–3 và phụ lục U" : "9 và phụ lục W"}{" "}
          của khóa luận
        </p>
      ) : (
        <>
          <h3>Dữ liệu đối chiếu</h3>
          {[
            ["Mã mẫu", x.id],
            ["Chuỗi phiên bản", x.lineage],
            ["Phiên bản", x.version],
            ["Mã căn cứ được chấp nhận", x.evidence.join(", ")],
          ].map(([k, v]) => (
            <div key={k} className="identifier">
              {k}
              <code>{v || "—"}</code>
            </div>
          ))}
          {x.url?.startsWith("https://vbpl.vn/") && (
            <a target="_blank" rel="noreferrer" href={x.url}>
              Mở văn bản gốc trên VBPL <ExternalLink />
            </a>
          )}
        </>
      )}
      <p className="muted">
        Dữ liệu nghiên cứu phục vụ trình diễn. Hãy kiểm tra văn bản nguồn trước
        khi áp dụng.
      </p>
    </Sheet>
  );
}
export function Calendar({
  date,
  set,
  label = "Ngày áp dụng",
}: {
  date: string;
  set: (d: string) => void;
  label?: string;
}) {
  return (
    <label className="date">
      <CalendarDays />
      {date ? dateVN(date) : "Chọn ngày"}
      <input
        type="date"
        aria-label={label}
        required
        min="1900-01-01"
        max="2100-12-31"
        value={date}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  );
}
export function Cite({ x, open }: { x: Sample; open: (x: Sample) => void }) {
  return (
    <button className="cite" onClick={() => open(x)}>
      <BookOpen />
      <span>
        {x.cite} · {x.title}
        <strong>
          Xem căn cứ <ArrowRight />
        </strong>
      </span>
    </button>
  );
}
export function Illustration() {
  return (
    <svg className="art" viewBox="0 0 420 137" aria-hidden="true">
      <defs>
        <pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse">
          <circle cx="6" cy="6" r="1" fill="#c7d2f4" />
        </pattern>
        <linearGradient id="paper" x2=".4" y2="1">
          <stop stopColor="white" />
          <stop offset="1" stopColor="#e5ecff" />
        </linearGradient>
      </defs>
      <rect x="45" y="5" width="330" height="130" rx="64" fill="url(#dots)" />
      <g fill="none" stroke="#8699dc" strokeWidth="1.6">
        <path
          d="M27 85H87L111 61H180M70 25H110L149 64M394 62H341L300 103H244M360 107H325L283 65M330 20H290L264 46"
          strokeDasharray="4 4"
        />
        {[
          [27, 85],
          [87, 85],
          [70, 25],
          [394, 62],
          [341, 62],
          [360, 107],
          [330, 20],
        ].map(([x, y], i) => (
          <circle
            key={x}
            cx={x}
            cy={y}
            r={i % 2 ? 4 : 5}
            fill={i % 2 ? "#fff" : "#bac9ff"}
          />
        ))}
      </g>
      <g
        strokeLinejoin="round"
        strokeLinecap="round"
        strokeWidth="2.7"
        stroke="#344cba"
      >
        <g transform="rotate(-10 194 71)">
          <rect x="151" y="18" width="87" height="106" rx="9" fill="#b6c7ff" />
          <path
            d="M172 9H226L247 30V108Q247 116 239 116H172Q164 116 164 108V17Q164 9 172 9Z"
            fill="url(#paper)"
          />
          <path d="M226 9V30H247" fill="#b6c7ff" />
          <path
            d="M179 40H210M179 54H230M179 68H220M179 82H207"
            stroke="#90a6ef"
          />
        </g>
        <g transform="rotate(8 254 83)" stroke="#097b79">
          <rect x="218" y="52" width="78" height="69" rx="9" fill="#fff" />
          <path
            d="M218 72V61Q218 52 227 52H287Q296 52 296 61V72Z"
            fill="#92e3d2"
          />
          <path d="M235 45V59M279 45V59" />
          <path d="M245 95L253 103L270 85" strokeWidth="5" fill="none" />
        </g>
      </g>
    </svg>
  );
}
