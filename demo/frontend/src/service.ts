import samples from "./samples.json";
export interface Sample {
  id: string;
  q: string;
  date: string;
  title: string;
  cite: string;
  group: string;
  strategy: string;
  answer: string | null;
  context: string | null;
  active: boolean;
  lineage: string;
  version: string | null;
  start: string | null;
  end: string | null;
  evidence: string[];
  url: string | null;
}
export const sand =
  "Khung giờ khai thác cát, sỏi lòng sông được quy định như thế nào?";
export const bank =
  "Khoản 4 Điều 8 Thông tư 30/2014/TT-NHNN còn hiệu lực tại ngày áp dụng không?";
export const edu = samples.find((x) =>
  x.lineage.startsWith("provision:893ab108"),
)!.q;
const stable = samples.find((x) => x.group === "control")!.q;
export const short = (q: string) =>
  q === edu
    ? "Tài liệu giáo dục được cung cấp tại những đơn vị hành chính nào?"
    : q;
export const dateVN = (v: string) => v.split("-").reverse().join("/");
export const normalize = (v: string) =>
  v
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/đ/g, "d")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
const demo: Sample[] = [0, 1, 2, 3].map((i) => {
  const mining = i < 2,
    after = i % 2 === 1,
    active = i !== 3;
  const date = ["2025-02-28", "2025-03-01", "2016-06-30", "2016-07-01"][i];
  const change = mining ? "2025-03-01" : "2016-07-01";
  return {
    q: mining ? sand : bank,
    date,
    id: "demo" + i,
    active,
    group: mining ? "two_versions" : "repealed",
    strategy: "boundary",
    lineage: mining ? "sand" : "bank",
    version: active ? "demo" + i : null,
    title: mining ? "23/2020/NĐ-CP" : "30/2014/TT-NHNN",
    cite: mining ? "Khoản 1 Điều 9" : "Khoản 4 Điều 8",
    start: after ? (mining ? change : null) : mining ? "2020-04-10" : "2015-01-01",
    end: after ? null : change,
    url: null,
    evidence: [],
    answer: ["07:00 – 17:00", "05:00 – 19:00", "Khoản 4 còn hiệu lực.", null][
      i
    ],
    context: mining
      ? "Điểm a khoản 1 Điều 4 Nghị định 10/2025/NĐ-CP sửa khoản 1 Điều 9 từ 01/03/2025. Khung giờ chung đổi từ 07:00–17:00 sang 05:00–19:00. Giờ cụ thể tùy giấy phép."
      : "Thông tư 14/2016/TT-NHNN bãi bỏ Điều 8 từ 01/07/2016. Khoản 4 thuộc Điều 8 nên cũng ngừng áp dụng từ ngày này.",
  };
});
export const library: Sample[] = samples;
const all = [...demo, ...library];
export const dates = (q: string) =>
  all.filter((x) => x.q === q).sort((a, b) => a.date.localeCompare(b.date));
export const findQ = (s: string) =>
  all.find(
    (x) =>
      normalize(x.q) === normalize(s) || normalize(short(x.q)) === normalize(s),
  )?.q;
export const lookup = (q: string, date: string) =>
  all.find((x) => x.q === q && x.date === date);
export const examples = [
  {
    q: sand,
    label: "Khai thác cát, sỏi",
    hint: "Thay đổi khung giờ",
    date: "2025-02-28",
  },
  {
    q: bank,
    label: "Hiệu lực khoản 4",
    hint: "Bãi bỏ điều cấp trên",
    date: "2016-07-01",
  },
  {
    q: edu,
    label: "Tài liệu giáo dục",
    hint: "Thay đổi địa bàn",
    date: "2024-11-28",
  },
  {
    q: stable,
    label: "Bảo trì cao tốc",
    hint: "Quy định ổn định",
    date: "2014-02-14",
  },
];
export const modes = ["Tập chính", "Sát mốc", "Đối chứng"];
export const mode = (x: Sample) =>
  x.group === "control" ? 2 : x.strategy === "boundary" ? 1 : 0;
export async function getAnswer(q: string, date: string, signal: AbortSignal) {
  await new Promise<void>((resolve, reject) => {
    const id = setTimeout(resolve, 240);
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(id);
        reject(new Error("cancelled"));
      },
      { once: true },
    );
  });
  if (import.meta.env.DEV && new URLSearchParams(location.search).has("error"))
    throw Error("mock");
  return lookup(q, date);
}
