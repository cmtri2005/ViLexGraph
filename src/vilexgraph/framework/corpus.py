"""The retrieval index every system searches: one SQLite file, derived and rebuildable.

It is built from either of two sources:

* the released corpus (`dataset/corpus/` or `dataset/sample/`): `documents`, `asis`, `versions` and
  `graph` as `.jsonl` or `.jsonl.xz`;
* the working folder of the offline pipeline (`data/`), which holds `temporal.sqlite`.

**Two kinds of validity window are stored apart**, because the experiments compare them:

    tier `document`    the document's dates
    tier `version`     document ∩ the version chain's own window (`units.local_from/local_to`)
    tier `propagated`  document ∩ chain ∩ every ancestor        (`prop_iv`)

Each tier intersects strictly more than the one above it, so the admitted sets are nested;
`temporal.assert_monotone` checks this on real rows.

`context` is the document's heading plus the first line of each ancestor (Phần/Chương/Mục/Điều).
A unit's own text rarely identifies it, so every retrieval system gets this header.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .temporal import INSTRUCTION_STARTED, predicate

ANCESTOR_LEVELS = ("Part", "Chapter", "Section", "Subsection", "Article")
HEADING_CHARS = 150          # an ancestor contributes its heading, never its body
BATCH = 20_000
INDEX_SCHEMA_VERSION = 3

SCHEMA = """
CREATE TABLE IF NOT EXISTS units (
    unit_id      TEXT PRIMARY KEY,
    layer        TEXT NOT NULL,          -- 'asis' | 'version'
    kind         TEXT NOT NULL,          -- 'provision' | 'instruction' | 'version'
    provision_id TEXT,                   -- instruction units: the target, when resolved
    document_id  TEXT NOT NULL,
    level        TEXT,
    ordinal      INTEGER,                -- layer B only
    local_from   TEXT,                   -- tier `version`: the chain's own window
    local_to     TEXT,
    instruction_from TEXT,              -- event commencement, independent of the actor's dates
    text         TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prop_iv (     -- tier `propagated`; several disjoint windows allowed (C7)
    unit_id TEXT NOT NULL,
    start   TEXT,
    end     TEXT,
    PRIMARY KEY (unit_id, start)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS documents (
    document_id    TEXT PRIMARY KEY,
    law_id         TEXT,
    title          TEXT,
    rank           TEXT,
    issued_on      TEXT,
    effective_from TEXT,
    effective_to   TEXT
);
CREATE TABLE IF NOT EXISTS pctx (        -- provision -> document + ancestor headings
    provision_id TEXT PRIMARY KEY,
    header       TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS provisions (  -- the legal hierarchy, walked by graphx.Graph
    id TEXT PRIMARY KEY, document_id TEXT, level TEXT, title TEXT, parent_id TEXT, order_index INTEGER
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""
INDEXES = (
    "CREATE INDEX IF NOT EXISTS units_provision ON units(provision_id)",
    "CREATE INDEX IF NOT EXISTS units_document  ON units(document_id)",
    "CREATE INDEX IF NOT EXISTS units_layer     ON units(layer)",
    "CREATE INDEX IF NOT EXISTS provisions_parent ON provisions(parent_id)",
)


@dataclass(frozen=True, slots=True)
class Unit:
    """One retrievable unit, with whichever window the caller's tier needs."""

    unit_id: str
    layer: str
    kind: str
    provision_id: str | None
    document_id: str
    level: str | None
    ordinal: int | None
    text: str
    context: str

    def retrieval_text(self, with_context: bool) -> str:
        """What the index sees, and what a prompt quotes."""
        if with_context and self.context:
            return f"{self.context}\n{self.text}"
        return self.text


def _heading(text: str) -> str:
    """An ancestor's first line, which is its heading — never its whole body."""
    line = (text or "").strip().split("\n", 1)[0].strip()
    return line[:HEADING_CHARS]


def _document_heading(number: str | None, title: str | None, rank: str | None) -> str:
    """The document's heading, without repeating its own number.

    `documents.title` on this portal usually already opens with the rank and the
    number ("Thông tư số 23/2026/TT-BXD Quy định…"), so prefixing them again
    produced a header that said the number twice.
    """
    title = (title or "").strip()
    number = (number or "").strip()
    if number and number in title:
        return title
    return " ".join(filter(None, ((rank or "").strip(), number, title))).strip()


def _connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.executescript("PRAGMA journal_mode=WAL; PRAGMA synchronous=OFF;")
    return db


def _done(db: sqlite3.Connection, stage: str) -> bool:
    row = db.execute("SELECT value FROM meta WHERE key=?", (f"stage:{stage}",)).fetchone()
    return bool(row and row[0] == "done")


def _finish(db: sqlite3.Connection, stage: str) -> None:
    db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (f"stage:{stage}", "done"))
    db.commit()


def _rows(path: Path):
    """Rows of `path`, or of its `.xz` when only the compressed file is there."""
    packed = path.with_name(path.name + ".xz")
    opener = path.open if path.exists() or not packed.exists() else lambda **kw: lzma.open(packed, "rt", **kw)
    with opener(encoding="utf-8") as handle:
        for line in handle:
            yield json.loads(line)


class StaleIndexError(ValueError):
    """An existing index cannot be resumed from different source artifacts."""


def _is_release(source: Path) -> bool:
    return any((source / name).exists() for name in ("graph.jsonl", "graph.jsonl.xz"))


def _source_fingerprint(source: Path) -> str:
    """Hash the actual inputs, so an interrupted build only resumes from the same files."""
    names = (("documents.jsonl", "asis.jsonl", "versions.jsonl", "graph.jsonl") if _is_release(source) else
             ("derived/corpus/documents.jsonl", "derived/corpus/asis.jsonl", "derived/corpus/versions.jsonl",
              "derived/versions.jsonl", "temporal.sqlite"))
    inputs = {}
    for name in names:
        path = source / name if (source / name).exists() else source / f"{name}.xz"
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                digest.update(chunk)
        inputs[path.name if _is_release(source) else name] = digest.hexdigest()
    return json.dumps({"schema_version": INDEX_SCHEMA_VERSION, "inputs": inputs}, sort_keys=True)


def _check_resume(out: Path, fingerprint: str) -> None:
    if not out.exists() or not out.stat().st_size:
        return
    with closing(sqlite3.connect(f"file:{out}?mode=ro", uri=True)) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not tables:
            return
        row = db.execute("SELECT value FROM meta WHERE key='build_inputs'").fetchone() if "meta" in tables else None
        if row is None or row[0] != fingerprint:
            raise StaleIndexError(
                f"{out}: source hashes or index schema changed (or this is an unbound legacy index); "
                "build a new index at another path with `vilexgraph index`")


def build(data: Path, out: Path, *, log=lambda _m: None) -> dict[str, int]:
    """Build the index. Each stage is recorded, so an interrupted run resumes."""
    data, out = Path(data), Path(out)
    corpus = data if _is_release(data) else data / "derived/corpus"
    fingerprint = _source_fingerprint(data)
    _check_resume(out, fingerprint)
    out.parent.mkdir(parents=True, exist_ok=True)
    db = _connect(out)
    try:
        return _build_stages(db, data, corpus, fingerprint, log=log)
    finally:
        db.close()


def _build_stages(db, data: Path, corpus: Path, fingerprint: str, *, log) -> dict[str, int]:
    db.executescript(SCHEMA)
    db.execute("INSERT OR REPLACE INTO meta VALUES ('build_inputs', ?)", (fingerprint,))
    db.commit()

    if not _done(db, "documents"):
        log("documents...")
        db.executemany(
            "INSERT OR REPLACE INTO documents VALUES (:document_id,:law_id,:title,:rank,"
            ":issued_on,:effective_from,:effective_to)",
            ({k: d.get(k) for k in ("document_id", "law_id", "title", "rank",
                                    "issued_on", "effective_from", "effective_to")}
             for d in _rows(corpus / "documents.jsonl")))
        _finish(db, "documents")

    if not _done(db, "asis"):
        log("layer A units...")
        batch = []
        for u in _rows(corpus / "asis.jsonl"):
            target = u.get("target_provision_id")
            batch.append((u["unit_id"], "asis", u["kind"],
                          u.get("provision_id") or (target if target not in (None, "None") else None),
                          u["document_id"], u.get("level"), None, None, None,
                          u.get("effective_on") if u["kind"] == "instruction" else None, u.get("text") or ""))
            if len(batch) >= BATCH:
                db.executemany("INSERT OR REPLACE INTO units (unit_id,layer,kind,provision_id,"
                               "document_id,level,ordinal,local_from,local_to,instruction_from,text) "
                               "VALUES (?,?,?,?,?,?,?,?,?,?,?)", batch)
                batch.clear()
        if batch:
            db.executemany("INSERT OR REPLACE INTO units (unit_id,layer,kind,provision_id,"
                           "document_id,level,ordinal,local_from,local_to,instruction_from,text) "
                           "VALUES (?,?,?,?,?,?,?,?,?,?,?)", batch)
        _finish(db, "asis")

    if not _done(db, "versions"):
        log("layer B units + propagated windows...")
        units, ivs = [], []
        for u in _rows(corpus / "versions.jsonl"):
            units.append((u["unit_id"], "version", "version", u["provision_id"], u["document_id"],
                          u.get("level"), u.get("ordinal"), None, None, u.get("text") or ""))
            for window in u.get("effective_intervals") or ():
                ivs.append((u["unit_id"], window.get("start"), window.get("end")))
            if len(units) >= BATCH:
                db.executemany("INSERT OR REPLACE INTO units (unit_id,layer,kind,provision_id,"
                               "document_id,level,ordinal,local_from,local_to,text) "
                               "VALUES (?,?,?,?,?,?,?,?,?,?)", units)
                db.executemany("INSERT OR REPLACE INTO prop_iv VALUES (?,?,?)", ivs)
                units.clear(); ivs.clear()
        db.executemany("INSERT OR REPLACE INTO units (unit_id,layer,kind,provision_id,"
                       "document_id,level,ordinal,local_from,local_to,text) "
                       "VALUES (?,?,?,?,?,?,?,?,?,?)", units)
        db.executemany("INSERT OR REPLACE INTO prop_iv VALUES (?,?,?)", ivs)
        _finish(db, "versions")

    if _is_release(data):
        if not _done(db, "graph"):
            log("provision tree, version windows and context headers...")
            _load_graph(db, corpus / "graph.jsonl")
            _finish(db, "graph")
            for stage in ("local", "context"):
                _finish(db, stage)

    if not _done(db, "local"):
        # The chain's own window lives only in the L3 output, keyed by the same id.
        log("local windows from the version chain...")
        db.execute("CREATE TEMP TABLE local_iv (unit_id TEXT PRIMARY KEY, f TEXT, t TEXT)")
        batch = []
        for v in _rows(data / "derived/versions.jsonl"):
            batch.append((v["id"], v.get("valid_from"), v.get("valid_to")))
            if len(batch) >= BATCH:
                db.executemany("INSERT OR REPLACE INTO local_iv VALUES (?,?,?)", batch)
                batch.clear()
        db.executemany("INSERT OR REPLACE INTO local_iv VALUES (?,?,?)", batch)
        db.execute("UPDATE units SET local_from=local_iv.f, local_to=local_iv.t "
                   "FROM local_iv WHERE units.unit_id=local_iv.unit_id")
        _finish(db, "local")

    if not _done(db, "context"):
        log("context headers...")
        src = sqlite3.connect(data / "temporal.sqlite")
        db.executemany("INSERT OR REPLACE INTO provisions VALUES (?,?,?,?,?,?)", src.execute(
            "SELECT id, document_id, level, title, parent_id, order_index FROM provisions"))
        heading = {pid: _heading(text) for pid, text in src.execute(
            "SELECT p.id, v.text FROM provisions p JOIN versions v"
            "  ON v.provision_id = p.id AND v.ordinal = 1"
            f" WHERE p.level IN ({','.join('?' * len(ANCESTOR_LEVELS))})", ANCESTOR_LEVELS)}
        doc = {d: _document_heading(n, t, r)
               for d, n, t, r in src.execute("SELECT id, number, title, rank FROM documents")}
        batch = []
        for pid, document_id, path in src.execute("SELECT id, document_id, path FROM provisions"):
            parts = [p for p in (path or "").split("/") if p and p != pid]
            crumbs = [heading[p] for p in parts if p in heading and heading[p]]
            batch.append((pid, " › ".join([doc.get(document_id, ""), *crumbs]).strip(" ›")))
            if len(batch) >= BATCH:
                db.executemany("INSERT OR REPLACE INTO pctx VALUES (?,?)", batch)
                batch.clear()
        db.executemany("INSERT OR REPLACE INTO pctx VALUES (?,?)", batch)
        src.close()
        _finish(db, "context")

    if not _done(db, "indexes"):
        log("indexes...")
        for statement in INDEXES:
            db.execute(statement)
        _finish(db, "indexes")

    db.commit()
    counts = _counts(db)
    db.execute("INSERT OR REPLACE INTO meta VALUES ('counts', ?)", (json.dumps(counts),))
    db.commit()
    return counts


def _load_graph(db: sqlite3.Connection, path: Path) -> None:
    """`graph.jsonl`: tree, headers and local windows per provision; effective date per instruction."""
    tree, headers, local, dates = [], [], [], []

    def flush() -> None:
        db.executemany("INSERT OR REPLACE INTO provisions VALUES (?,?,?,?,?,?)", tree)
        db.executemany("INSERT OR REPLACE INTO pctx VALUES (?,?)", headers)
        db.executemany("UPDATE units SET local_from=?, local_to=? WHERE unit_id=?", local)
        db.executemany("UPDATE units SET instruction_from=? WHERE unit_id=?", dates)
        for batch in (tree, headers, local, dates):
            batch.clear()

    for row in _rows(path):
        if "unit_id" in row:
            dates.append((row["effective_on"], row["unit_id"]))
        else:
            pid = row["provision_id"]
            tree.append((pid, row["document_id"], row["level"], row["title"], row["parent_id"], row["order_index"]))
            headers.append((pid, row["header"]))
            base = "version:" + pid.removeprefix("provision:")
            local += [(start, end, f"{base}:{n}") for n, (start, end) in row["local"].items()]
        if len(tree) + len(dates) >= BATCH:
            flush()
    flush()


def _counts(db: sqlite3.Connection) -> dict[str, int]:
    one = lambda q: db.execute(q).fetchone()[0]
    return {
        "documents": one("SELECT COUNT(*) FROM documents"),
        "units_asis": one("SELECT COUNT(*) FROM units WHERE layer='asis'"),
        "units_version": one("SELECT COUNT(*) FROM units WHERE layer='version'"),
        "instructions": one("SELECT COUNT(*) FROM units WHERE kind='instruction'"),
        "instructions_without_effective_date": one(
            "SELECT COUNT(*) FROM units WHERE kind='instruction' AND instruction_from IS NULL"),
        "propagated_windows": one("SELECT COUNT(*) FROM prop_iv"),
        "versions_with_local_window": one(
            "SELECT COUNT(*) FROM units WHERE layer='version' AND local_from IS NOT NULL"),
        "provisions_with_context": one("SELECT COUNT(*) FROM pctx WHERE header <> ''"),
    }


# ---------------------------------------------------------------- lexical index

#: One contentless FTS5 table with two columns, so a single build serves both
#: `context` settings: off matches and scores `body` alone via a column filter
#: plus a zero weight on `ctx`, while on searches both. Vietnamese needs its
#: diacritics kept, so `remove_diacritics` is explicitly 0 — the default would
#: fold "hiệu lực" and "hieu luc" together and change what BM25 counts.
FTS_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS units_fts USING fts5(
    ctx, body, content='', tokenize='unicode61 remove_diacritics 0'
);
-- Document frequency per term, so a long question can be cut down to its rare
-- words before it is run. "định" occurs in 2.541.452 of 2.978.024 units and
-- costs most of the index to score while carrying almost no signal.
CREATE VIRTUAL TABLE IF NOT EXISTS units_vocab USING fts5vocab(units_fts, 'row');
"""


def build_lexical(out: Path, *, log=lambda _m: None) -> dict[str, int]:
    """Build the BM25 index over the units already in `out`.

    Separate from `build` because it is the slow half; `vilexgraph index` runs both.
    """
    db = _connect(out)
    db.executescript(FTS_SCHEMA)
    if not _done(db, "lexical"):
        log("BM25 index over context + text...")
        db.execute("INSERT INTO units_fts(rowid, ctx, body) "
                   "SELECT u.rowid, COALESCE(c.header,''), u.text "
                   "FROM units u LEFT JOIN pctx c ON c.provision_id = u.provision_id")
        _finish(db, "lexical")
    if not _done(db, "lexical-optimize"):
        log("optimising the BM25 index...")
        db.execute("INSERT INTO units_fts(units_fts) VALUES ('optimize')")
        _finish(db, "lexical-optimize")
    db.commit()
    counts = {"indexed": db.execute("SELECT COUNT(*) FROM units_fts").fetchone()[0]}
    db.close()
    return counts


def has_lexical(db: sqlite3.Connection) -> bool:
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='units_fts'").fetchone())


class Corpus:
    """Read access to the built index."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(
                f"no retrieval index at {self.path}; build it with "
                f"`vilexgraph index <corpus folder> {self.path}`")
        self.db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        if "instruction_from" not in {r[1] for r in self.db.execute("PRAGMA table_info(units)")}:
            self.db.close()
            raise StaleIndexError(
                f"{self.path}: legacy index has no instruction effect dates; "
                "build a new one with `vilexgraph index`")

    # `context` is joined, not stored per unit: one header serves every unit under it.
    _SELECT = ("SELECT u.unit_id, u.layer, u.kind, u.provision_id, u.document_id, u.level,"
               " u.ordinal, u.text, COALESCE(c.header,'') AS context"
               " FROM units u LEFT JOIN pctx c ON c.provision_id = u.provision_id")

    def unit(self, unit_id: str) -> Unit | None:
        row = self.db.execute(f"{self._SELECT} WHERE u.unit_id=?", (unit_id,)).fetchone()
        return Unit(**dict(row)) if row else None

    def units(self, unit_ids: list[str]) -> list[Unit]:
        """The named units, in the order asked — a ranking must survive the lookup."""
        if not unit_ids:
            return []
        found = {}
        for chunk in (unit_ids[i:i + 500] for i in range(0, len(unit_ids), 500)):
            rows = self.db.execute(
                f"{self._SELECT} WHERE u.unit_id IN ({','.join('?' * len(chunk))})", chunk)
            for row in rows:
                found[row["unit_id"]] = Unit(**dict(row))
        return [found[u] for u in unit_ids if u in found]

    def document(self, document_id: str) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM documents WHERE document_id=?",
                               (document_id,)).fetchone()

    def build_inputs(self) -> str:
        """Fingerprint of the sources this index was built from."""
        row = self.db.execute("SELECT value FROM meta WHERE key='build_inputs'").fetchone()
        return row[0] if row else ""

    def units_after(self, layer: str, rowid: int, limit: int) -> list[tuple[int, Unit]]:
        """The next `limit` units of a layer in storage order, each with its rowid."""
        select = self._SELECT.replace("SELECT ", "SELECT u.rowid AS rid, ", 1)
        rows = self.db.execute(f"{select} WHERE u.layer = ? AND u.rowid > ? ORDER BY u.rowid LIMIT ?",
                               (layer, rowid, limit))
        return [(fields.pop("rid"), Unit(**fields)) for fields in map(dict, rows)]

    # -- provision tree and instructions ---------------------------------------------------

    def provision(self, provision_id: str) -> sqlite3.Row | None:
        return self.db.execute("SELECT level, title, parent_id FROM provisions WHERE id=?",
                               (provision_id,)).fetchone()

    def parent(self, provision_id: str) -> str | None:
        row = self.provision(provision_id)
        return row["parent_id"] if row else None

    def children(self, provision_id: str, limit: int) -> list[str]:
        return [r[0] for r in self.db.execute(
            "SELECT id FROM provisions WHERE parent_id=? ORDER BY order_index LIMIT ?", (provision_id, limit))]

    def instructions(self, provision_id: str, limit: int, *, started_by: str | None = None) -> list[str]:
        """Instructions aimed at a provision; with `started_by`, only those already in effect then."""
        where, params = (f" AND {INSTRUCTION_STARTED}", [started_by]) if started_by is not None else ("", [])
        return [r[0] for r in self.db.execute(
            "SELECT u.unit_id FROM units u WHERE u.kind='instruction' AND u.provision_id=?"
            f"{where} ORDER BY u.unit_id LIMIT ?", [provision_id, *params, limit])]

    def units_of(self, provision_ids: list[str], layer: str) -> list[str]:
        """The units that stand for these provisions in `layer`."""
        if not provision_ids:
            return []
        marks = ",".join("?" * len(provision_ids))
        kind = "provision" if layer == "asis" else "version"
        return [r[0] for r in self.db.execute(
            f"SELECT unit_id FROM units WHERE layer=? AND kind=? AND provision_id IN ({marks})",
            [layer, kind, *provision_ids])]

    def admitted(self, unit_ids: list[str], tier: str, as_of: str) -> list[str]:
        """Keep the units this tier admits at `as_of`, in the order given."""
        if not unit_ids or tier == "none":
            return unit_ids
        marks = ",".join("?" * len(unit_ids))
        kept = set()
        for op, (clause, params) in (("=", (INSTRUCTION_STARTED, [as_of])), ("!=", predicate(tier, as_of))):
            kept.update(r[0] for r in self.db.execute(
                "SELECT u.unit_id FROM units u LEFT JOIN documents d ON d.document_id = u.document_id"
                f" WHERE u.unit_id IN ({marks}) AND u.kind {op} 'instruction' AND {clause}",
                [*unit_ids, *params]))
        return [u for u in unit_ids if u in kept]

    @property
    def lexical(self) -> bool:
        return has_lexical(self.db)

    @property
    def total_units(self) -> int:
        if getattr(self, "_total", None) is None:
            self._total = self.db.execute("SELECT COUNT(*) FROM units").fetchone()[0]
        return self._total

    @property
    def vocab(self) -> bool:
        return bool(self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='units_vocab'").fetchone())

    def counts(self) -> dict[str, int]:
        row = self.db.execute("SELECT value FROM meta WHERE key='counts'").fetchone()
        return json.loads(row[0]) if row else _counts(self.db)

    def close(self) -> None:
        self.db.close()
