"""Embed one layer of an index for dense retrieval. Resumable: each shard records the last row it covers.

    <out>/<layer>/texts.sqlite       unit_id -> sha256 of its text; sha256 -> (shard, row); meta
    <out>/<layer>/shard-00000.npy    float16, L2-normalised, one row per distinct text

A text is embedded once however many units carry it. Use a GPU: the full corpus has over a million texts.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

from .framework.corpus import Corpus, Unit

MODEL = "dangvantuan/vietnamese-embedding"      # reads word-segmented text, 256 positions
MAX_TOKENS = 256
READ = 5_000


def embed(index: Path, out: Path, layer: str, *, shard_size: int = 20_000, batch: int = 32) -> int:
    import numpy as np
    from pyvi.ViTokenizer import tokenize
    from sentence_transformers import SentenceTransformer

    out = Path(out) / layer
    out.mkdir(parents=True, exist_ok=True)
    corpus = Corpus(index)
    db = sqlite3.connect(out / "texts.sqlite")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS unit (unit_id TEXT PRIMARY KEY, sha TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS text (sha TEXT PRIMARY KEY, shard INTEGER NOT NULL, row INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);""")
    source = corpus.db.execute("SELECT value FROM meta WHERE key='build_inputs'").fetchone()
    want = {"model": MODEL, "layer": layer, "max_seq_length": str(MAX_TOKENS),
            "text": "pyvi(Unit.retrieval_text(True))", "index": source[0] if source else ""}
    meta = dict(db.execute("SELECT key, value FROM meta"))
    if meta and {k: meta.get(k) for k in want} != want:
        raise SystemExit(f"{out} was built from another index or model; use another --out")
    db.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)", want.items())
    last = int(meta.get("last_rowid", 0))
    shard = db.execute("SELECT COALESCE(MAX(shard) + 1, 0) FROM text").fetchone()[0]
    model = SentenceTransformer(MODEL)
    model.max_seq_length = MAX_TOKENS
    select = Corpus._SELECT.replace("SELECT ", "SELECT u.rowid AS rid, ", 1) + \
        " WHERE u.layer = ? AND u.rowid > ? ORDER BY u.rowid LIMIT ?"
    pending: dict[str, str] = {}
    owners: list[tuple[str, str]] = []

    def flush() -> None:
        nonlocal shard
        order = sorted(pending, key=lambda sha: len(pending[sha]))    # less padding per batch
        if order:
            vectors = model.encode([tokenize(pending[sha]) for sha in order], batch_size=batch,
                                   normalize_embeddings=True, convert_to_numpy=True)
            np.save(out / f"shard-{shard:05d}.npy", vectors.astype(np.float16))
            db.executemany("INSERT INTO text VALUES (?,?,?)", [(sha, shard, i) for i, sha in enumerate(order)])
            shard += 1
        db.executemany("INSERT OR REPLACE INTO unit VALUES (?,?)", owners)
        db.execute("INSERT OR REPLACE INTO meta VALUES ('last_rowid', ?)", (str(last),))
        db.commit()
        print(f"  {layer}: row {last:,}, {shard} shards", flush=True)
        pending.clear()
        owners.clear()

    while rows := corpus.db.execute(select, (layer, last, READ)).fetchall():
        for row in rows:
            fields = dict(row)
            last = fields.pop("rid")
            text = Unit(**fields).retrieval_text(True)
            sha = hashlib.sha256(text.encode()).hexdigest()
            owners.append((fields["unit_id"], sha))
            if sha not in pending and not db.execute("SELECT 1 FROM text WHERE sha=?", (sha,)).fetchone():
                pending[sha] = text
        if len(pending) >= shard_size:
            flush()
    if owners:
        flush()
    return db.execute("SELECT COUNT(*) FROM text").fetchone()[0]
