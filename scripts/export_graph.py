#!/usr/bin/env python3
"""Export `graph.jsonl`: what the public corpus needs, besides its texts, to rebuild the index.

One line per provision (tree position, context header, each version's own window) and one per
amending or repealing instruction (its effective date). Run after `build_corpus.py` and
`vilexgraph index --data`, then compress with `xz -T0`.

    python scripts/export_graph.py --index data/index.sqlite --store data/temporal.sqlite \
        | xz -T0 > dataset/corpus/graph.jsonl.xz
"""
import argparse
import json
import sqlite3
import sys
from itertools import groupby
from pathlib import Path


def export(index: Path, store: Path, out) -> None:
    db = sqlite3.connect(f"file:{index}?mode=ro", uri=True)
    tree = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
    def emit(row):
        out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")

    documents = {d for d, in db.execute("SELECT document_id FROM documents")}
    owners = {p for p, in db.execute("SELECT DISTINCT provision_id FROM units WHERE provision_id IS NOT NULL")}
    # An instruction can target a provision of a document outside the corpus: keep it and its ancestors.
    for path, in tree.execute("SELECT path FROM provisions"):
        parts = [p for p in path.split("/") if p]
        if parts and parts[-1] in owners:
            owners.update(parts)
    header = dict(db.execute("SELECT provision_id, header FROM pctx"))
    local = {}
    rows = db.execute("SELECT provision_id, ordinal, local_from, local_to FROM units WHERE layer='version'"
                      " ORDER BY provision_id, ordinal")
    for provision, versions in groupby(rows, key=lambda r: r[0]):
        local[provision] = {str(n): [start, end] for _, n, start, end in versions}
    for pid, doc, level, title, parent, order in tree.execute(
            "SELECT id, document_id, level, title, parent_id, order_index FROM provisions"
            " ORDER BY document_id, order_index, id"):
        if doc in documents or pid in owners:
            emit({"provision_id": pid, "document_id": doc, "level": level, "title": title, "parent_id": parent,
                  "order_index": order, "header": header.get(pid, ""), "local": local.get(pid, {})})
    for unit, start in db.execute("SELECT unit_id, instruction_from FROM units WHERE kind='instruction'"
                                  " ORDER BY unit_id"):
        emit({"unit_id": unit, "effective_on": start})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--index", type=Path, required=True)
    ap.add_argument("--store", type=Path, required=True)
    args = ap.parse_args()
    export(args.index, args.store, sys.stdout)
