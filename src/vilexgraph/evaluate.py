"""Score predictions on ViLexTime (standard library only, Python >= 3.9).

Usage:
  vilexgraph evaluate predictions.jsonl [--corpus] [--ci 2000] [--json report.json]
  vilexgraph evaluate --table [r1|r2]       recompute the thesis table from results/predictions
  vilexgraph evaluate --selftest

A prediction file is JSONL, one line per row answered (a row without a line scores as an empty answer):
  {"id": "<row id>", "answer": "free text", "answerable": true, "retrieved": ["<corpus unit id>", ...],
   "citations": ["<corpus unit id>", ...]}
  - "answerable": false means the system says the provision is no longer in force (a refusal).
  - "retrieved" (optional): corpus unit ids, best first (`version:...`, `asis:...`), for the retrieval metrics.
  - "citations" (optional): the unit ids the answer cites, for joint_accuracy.

Metrics (means over the rows each one applies to):
  accuracy        answerable row: the normalised answer contains every span of the gold `answer`
                  (" … " separates spans) and no span that only another version of the same provision has,
                  so reciting every version is wrong; unanswerable row: the system refuses
  accuracy_lenient  the first condition alone (no penalty for also quoting other versions)
  refusal         accuracy on unanswerable rows only
  wrong_version   answerable rows whose provision has another version with its own spans: the answer
                  contains one of them (the system answered with an old or later version)
  f1              token F1 against the gold spans, answerable rows
  pair_consistency  two_versions lineages: both dates of a pair (same as_of_strategy) correct
  recall@k        a top-k unit belongs to the gold provision (any version) or is accepted evidence; with
                  --corpus, an amending instruction (`asis:event:...`) acting on the gold provision or its parent counts
  tv_recall@k     a top-k unit is the version in force on as_of or accepted evidence (for a repealed
                  provision, the repealing instruction)
  joint_accuracy  the answer is correct and cites accepted evidence or the version in force on as_of
  mrr             1 / rank of the first unit counted by recall

Normalisation: Unicode NFC, lower case, punctuation to spaces, single spaces; diacritics kept.
Results are reported per `as_of_strategy` (mid_interval is the recommended headline setting) and per group.
`--ci` adds 95% percentile intervals from resampling whole lineages (rows of a lineage share their question).
Pair membership is determined before resampling. Repeated draws of a lineage retain
their multiplicity; a one-date fragment never becomes a pair through resampling.
"""
import json
import lzma
import random
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "dataset"
PREDICTIONS = ROOT / "results/predictions"
KS = (1, 5, 10)
EVENT_TARGET = {}  # asis:event unit -> provision it acts on (filled by --corpus)


def load_events():
    """Amending/repealing instructions of the corpus and the provision each acts on (reads asis.jsonl.xz, ~1 min)."""
    with lzma.open(DATA / "corpus" / "asis.jsonl.xz", "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith('{"unit_id": "asis:event'):
                u = json.loads(line)
                if u.get("target_provision_id"):
                    EVENT_TARGET[u["unit_id"]] = u["target_provision_id"]


def norm(text):
    text = unicodedata.normalize("NFC", text or "").lower()
    text = "".join(" " if unicodedata.category(ch).startswith("P") else ch for ch in text)
    return " ".join(text.split())


def spans(answer):
    return [s for s in (norm(part) for part in (answer or "").split("…")) if s]


def has(padded, span):
    return f" {span} " in padded


def load():
    rows = [json.loads(x) for x in (DATA / "vilextime.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    meta = {m["id"]: m for m in map(json.loads, (DATA / "vilextime_meta.jsonl").read_text(encoding="utf-8").splitlines())}
    by_version = defaultdict(dict)
    for r in rows:
        if r["answerable"]:
            by_version[r["lineage_id"]][r["version_id"]] = r["answer"]
    for r in rows:  # spans that only another version of this provision has
        r["_lead_in"] = meta[r["id"]]["target"].get("lead_in") or ""
        r["_scope"] = {r["lineage_id"], meta[r["id"]]["target"].get("parent_id")} - {None}
        if r["answerable"]:
            gold = f" {norm(r['_lead_in'] + ' ' + r['context'])} "
            r["_other"] = sorted({s for v, a in by_version[r["lineage_id"]].items() if v != r["version_id"]
                                  for s in spans(a) if not has(gold, s)})
    return rows


def f1(pred, gold):
    p, g = norm(pred).split(), gold.split()
    common = sum((Counter(p) & Counter(g)).values())
    if not common:
        return 0.0
    prec, rec = common / len(p), common / len(g)
    return 2 * prec * rec / (prec + rec)


def row_scores(r, pred):
    said = pred.get("answer") or "" if pred.get("answerable") is not False else ""
    padded = f" {norm(said)} "
    out = {}
    if r["answerable"]:
        ok = pred.get("answerable") is not False and all(has(padded, s) for s in spans(r["answer"]))
        other = any(has(padded, s) for s in r["_other"])
        out.update(accuracy=float(ok and not other), accuracy_lenient=float(ok),
                   f1=f1(said, " ".join(spans(r["answer"]))))
        if r["_other"]:
            out["wrong_version"] = float(other)
    else:
        out["accuracy"] = out["accuracy_lenient"] = out["refusal"] = float(pred.get("answerable") is False)
    if "citations" in pred:
        gold = set(r["accepted_evidence"]) | ({r["version_id"]} - {None, ""})
        out["joint_accuracy"] = float(out["accuracy"] == 1 and bool(gold & set(pred["citations"])))
    retrieved = pred.get("retrieved")
    if retrieved is not None:
        prov = r["lineage_id"].split(":", 1)[1]
        acc = set(r["accepted_evidence"])
        hit = [u in acc or u == "asis:" + r["lineage_id"] or u.startswith(f"version:{prov}:")
               or EVENT_TARGET.get(u) in r["_scope"] for u in retrieved]
        first = next((i for i, h in enumerate(hit, 1) if h), None)
        out["mrr"] = 1 / first if first else 0.0
        for k in KS:
            out[f"recall@{k}"] = float(any(hit[:k]))
            out[f"tv_recall@{k}"] = float(any(u in acc or (r["version_id"] and u == r["version_id"]) for u in retrieved[:k]))
    return out


def aggregate(rows, per_row):
    sums = defaultdict(list)
    for r in rows:
        for m, v in per_row[r["id"]].items():
            sums[m].append(v)
    out = {m: sum(v) / len(v) for m, v in sums.items()}
    pairs = defaultdict(list)
    for r in rows:
        if r["group"] == "two_versions":
            pairs[(r["lineage_id"], r["as_of_strategy"])].append(per_row[r["id"]]["accuracy"])
    both = [v for v in pairs.values() if len(v) == 2]
    if both:
        out["pair_consistency"] = sum(all(v) for v in both) / len(both)
    out["rows"] = len(rows)
    return out


def ci(rows, per_row, draws, seed=0):
    """Resample sums/counts per lineage, including complete-pair contributions.

    Calling aggregate() on duplicate rows would discard pairs drawn twice (four
    rows) and create spurious pairs from singleton fragments drawn twice. Compute
    the eligible pairs once and carry their weighted contributions instead.
    """
    if draws < 2:
        raise ValueError("confidence intervals require at least two bootstrap draws")
    lineages = sorted({r["lineage_id"] for r in rows})
    if not lineages:
        return {}
    totals, counts, pairs = defaultdict(lambda: defaultdict(float)), defaultdict(Counter), defaultdict(list)
    for r in rows:
        lid = r["lineage_id"]
        for metric, value in per_row[r["id"]].items():
            totals[metric][lid] += value
            counts[metric][lid] += 1
        if r["group"] == "two_versions":
            pairs[(lid, r["as_of_strategy"])].append(r["id"])
    for (lid, _), ids in pairs.items():
        if len(ids) == 2:
            totals["pair_consistency"][lid] += float(all(per_row[i]["accuracy"] for i in ids))
            counts["pair_consistency"][lid] += 1
    rng, samples = random.Random(seed), defaultdict(list)
    for _ in range(draws):
        weights = Counter(rng.choices(lineages, k=len(lineages)))
        for metric in totals:
            n = sum(weight * counts[metric][lid] for lid, weight in weights.items())
            if n:
                samples[metric].append(sum(weight * totals[metric][lid] for lid, weight in weights.items()) / n)
    return {m: ([round(q, 4) for q in statistics.quantiles(v, n=40, method="inclusive")[::38]]
                if len(v) >= 2 else None) for m, v in samples.items()}


def evaluate(rows, preds, draws=0):
    # In a retrieval run, omitted retrieval lists count as empty. Otherwise a
    # partially populated prediction file silently drops rows from the recall
    # denominator. A wholly closed-book run continues to have no retrieval score.
    retrieval_run = any("retrieved" in p for p in preds.values())
    per_row = {r["id"]: row_scores(r, ({"retrieved": []} | preds.get(r["id"], {}))
                                 if retrieval_run else preds.get(r["id"], {})) for r in rows}
    report = {}
    for strat in ("mid_interval", "boundary"):
        sub = [r for r in rows if r["as_of_strategy"] == strat]
        report[strat] = {"all": aggregate(sub, per_row)}
        if draws:
            report[strat]["all"]["ci95"] = ci(sub, per_row, draws)
        for g in sorted({r["group"] for r in sub}):
            report[strat][g] = aggregate([r for r in sub if r["group"] == g], per_row)
    return report


def show(report):
    cols = ["rows", "accuracy", "accuracy_lenient", "refusal", "wrong_version", "f1", "pair_consistency", "joint_accuracy",
            "recall@1", "recall@10", "tv_recall@1", "tv_recall@10", "mrr"]
    cols = [c for c in cols if any(c in v for s in report.values() for v in s.values())]
    print("setting/group".ljust(30) + "".join(c[:12].rjust(13) for c in cols))
    for strat, groups in report.items():
        for g, v in groups.items():
            cells = "".join((f"{v[c]:.3f}" if isinstance(v.get(c), float) else str(v.get(c, "-"))).rjust(13) for c in cols)
            print(f"{strat}/{g}".ljust(30) + cells)
        if "ci95" in groups["all"]:
            print("  95% CI (all):", {m: groups["all"]["ci95"][m] for m in cols if m in groups["all"]["ci95"]})


def selftest():
    rows = load()
    oracle = {r["id"]: {"answer": r["_lead_in"] + " " + r["context"], "answerable": True,
                        "retrieved": [r["version_id"]]} if r["answerable"]
              else {"answerable": False, "retrieved": r["accepted_evidence"]} for r in rows}
    rep = evaluate(rows, oracle)["mid_interval"]["all"]
    assert rep["accuracy"] == 1.0 and rep.get("wrong_version", 0) == 0, rep
    no_evidence = [r["id"] for r in rows if not r["version_id"] and not r["accepted_evidence"]]
    assert all(row_scores(r, oracle[r["id"]])["tv_recall@1"] == 1.0 for r in rows if r["id"] not in no_evidence)
    hedge = {r["id"]: {"answer": " ".join(x["answer"] for x in rows if x["lineage_id"] == r["lineage_id"] and x["answerable"]),
                       "answerable": True} for r in rows}
    h = evaluate(rows, hedge)["mid_interval"]["all"]
    assert h["accuracy"] < h["accuracy_lenient"] and h["refusal"] == 0.0, h
    refuse = evaluate(rows, {r["id"]: {"answerable": False} for r in rows})["mid_interval"]["all"]
    assert refuse["refusal"] == 1.0 and refuse["accuracy_lenient"] < 0.2, refuse
    assert evaluate(rows, {})["mid_interval"]["all"]["accuracy"] == 0.0
    print(f"selftest OK: oracle accuracy 1.000, tv_recall@1 1.000 except {len(no_evidence)} row(s) whose repealing "
          "document is not in the corpus;" f" hedge strict {h['accuracy']:.3f} vs lenient {h['accuracy_lenient']:.3f}; "
          f"refuse-all {refuse['accuracy']:.3f}")


# Table order and names of the thesis; the last two use a prompt written for dated versions.
SYSTEMS = {
    "llm_only": "Chỉ LLM", "bm25": "BM25", "dense": "Dense", "hybrid": "Hybrid RAG",
    "hybrid_expansion": "RAG-Fusion + HyDE", "graph_ppr": "GraphRAG (PPR)",
    "graph_tree": "GraphRAG (cây điều khoản)", "versioned": "Versioned RAG",
    "versioned_rerank": "Versioned RAG + Reranker", "versioned_prompt": "Versioned RAG, lời nhắc riêng",
    "versioned_rerank_prompt": "Versioned RAG + Reranker, lời nhắc riêng",
    "document_date": "Hybrid RAG + lọc ngày văn bản", "version_filter": "Versioned RAG + lọc phiên bản",
    "vilexgraph": "ViLexGraph", "no_filter": "ViLexGraph w/o lọc thời gian",
    "no_expansion": "ViLexGraph w/o mở rộng đồ thị", "no_verifier": "ViLexGraph w/o kiểm chứng",
    "oracle": "Oracle (phiên bản đúng)", "oracle_current": "Oracle (phiên bản hiện hành)"}
TABLE = ("tv_recall@10", "accuracy", "wrong_version", "pair_consistency", "joint_accuracy")


def table(run="r1"):
    """{system: metrics} on the main slice: mid-interval rows of provisions that changed (311 rows)."""
    rows = [r for r in load() if r["as_of_strategy"] == "mid_interval" and r["group"] != "control"]
    out = {}
    for system in SYSTEMS:
        with open(PREDICTIONS / run / f"{system}.jsonl", encoding="utf-8") as f:
            preds = {p["id"]: p for p in map(json.loads, f)}
        missing = [r["id"] for r in rows if r["id"] not in preds]
        if missing:
            raise ValueError(f"{system}/{run}: {len(missing)} rows have no prediction")
        out[system] = aggregate(rows, {r["id"]: row_scores(r, preds[r["id"]]) for r in rows})
    return out


def show_table(run="r1"):
    print("| Hệ thống | TV-Recall@10 | Accuracy | WV | TCS | Joint Accuracy |\n|---|---:|---:|---:|---:|---:|")
    for system, m in table(run).items():
        print(f"| {SYSTEMS[system]} | " + " | ".join(f"{m[c]:.3f}" if c in m else "–" for c in TABLE) + " |")


def main(args=None):
    args = list(sys.argv[1:] if args is None else args)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return
    if args[0] == "--table":
        run = args[1] if len(args) > 1 else "r1"
        if run not in ("r1", "r2"):
            sys.exit("--table takes r1 or r2")
        return show_table(run)
    if args[0] == "--selftest":
        return selftest()
    rows = load()
    known = {r["id"] for r in rows}
    preds = {}
    for line in Path(args[0]).read_text(encoding="utf-8").splitlines():
        if line.strip():
            p = json.loads(line)
            if p["id"] not in known:
                sys.exit(f"unknown row id in predictions: {p['id']}")
            preds[p["id"]] = p
    if "--corpus" in args:
        load_events()
    draws = int(args[args.index("--ci") + 1]) if "--ci" in args else 0
    report = evaluate(rows, preds, draws)
    print(f"{len(preds)}/{len(rows)} rows predicted")
    show(report)
    if "--json" in args:
        Path(args[args.index("--json") + 1]).write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
