"""Question + date -> answer with evidence: the one path behind `ask`, `serve` and `run`."""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

from . import llm
from .framework import generate, systems, verify
from .framework.corpus import Corpus
from .framework.retrieve import Dense, RetrievalCache, searcher
from .framework.temporal import in_force, windows_for

# The locked generator of the thesis experiments.
PROVIDER, MODEL = "openai", "gpt-4o-mini-2024-07-18"
SETTINGS = {"temperature": 0.0, "max_tokens": 1024, "seed": 20261109}
EVIDENCE_TOKENS = 8192


def choose_evidence(units, count_tokens, budget: int = EVIDENCE_TOKENS):
    """Whole units in rank order under the budget; an oversized unit is skipped, never clipped."""
    kept, used = [], 0
    for unit in units:
        size = count_tokens(unit.retrieval_text(True))
        if used + size <= budget:
            kept.append(unit)
            used += size
    return kept


def _phobert_counter(model: str):
    from pyvi.ViTokenizer import tokenize
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(model)
    return lambda text: len(tokenizer.encode(tokenize(text), add_special_tokens=False, truncation=False))


class Engine:
    """One system over one index. `embed` is a folder with `asis/` and `version/`; without it a
    hybrid system runs on BM25 alone (`lexical_only`)."""

    def __init__(self, system: str = "vilexgraph", *, index: Path | None = None, embed: Path | None = None,
                 lexical_only: bool = False, provider: str = PROVIDER, model: str = MODEL,
                 cache: Path | None = None, expansions: Path | None = None) -> None:
        spec = systems.get(system)
        if lexical_only and spec.dense:
            if not spec.lexical or spec.query_expansion or spec.rerank:
                raise ValueError(f"{system} needs embeddings")
            spec = spec.variant(f"{system}-lexical", dense=False)
        self.spec, self.provider, self.model = spec, provider, model
        self.corpus = self.search = None
        # ponytail: without the model stack the budget counts words, not PhoBERT tokens
        self.count_tokens = lambda text: len(text.split())
        if not spec.retrieves:
            return
        if spec.dense and embed is None:
            raise ValueError(f"{system} needs --embed <folder>, or --lexical-only to run on BM25 alone")
        self.corpus = Corpus(index)
        dense = Dense(Path(embed) / spec.layer) if spec.dense else None
        if dense:
            self.count_tokens = _phobert_counter(dense.meta["model"])
        scope = self.corpus.db.execute("SELECT value FROM meta WHERE key='build_inputs'").fetchone()
        store = None
        if spec.query_expansion:
            from .framework.expansion import ExpansionStore
            store = ExpansionStore(expansions or Path("outputs/query_expansions.jsonl"), self._expand)
        self.search = searcher(self.corpus, spec, RetrievalCache(cache, scope[0] if scope else ""),
                               dense=dense, expansions=store)

    def _expand(self, system: str, user: str):
        done = llm.complete(system, user, provider=self.provider, model=self.model, **SETTINGS | {"max_tokens": 512})
        return done.text, {"served_model": done.served_model}

    def retrieve(self, question: str, as_of: str):
        """The ranked unit ids, and the units that fit the evidence budget."""
        if self.search is None:
            return [], []
        ranked = [hit.unit_id for hit in self.search(question, as_of)]
        return ranked, choose_evidence(self.corpus.units(ranked), self.count_tokens)

    def validity(self, units):
        return {u.unit_id: windows_for(self.corpus, u.unit_id, "propagated") for u in units}

    def ask(self, question: str, as_of: str, *, generate_answer: bool = True) -> dict:
        if not question.strip():
            raise ValueError("the question is empty")
        if date.fromisoformat(as_of).isoformat() != as_of:
            raise ValueError("the date must be YYYY-MM-DD")
        spec = self.spec
        ranked, units = self.retrieve(question, as_of)
        result = {"question": question, "as_of": as_of, "system": spec.name, "answer": "", "answerable": True,
                  "citations": [], "retrieved": ranked, "shown_unit_ids": [u.unit_id for u in units]}
        if not generate_answer:
            return result | {"evidence": self.evidence(units, as_of)}

        def call(evidence):
            return generate.answer(question, as_of, evidence, with_context=spec.context, prompt=spec.prompt,
                                   validity=self.validity(evidence) if spec.validity_note else None,
                                   provider=self.provider, model=self.model,
                                   allow_model_knowledge=not spec.retrieves, **SETTINGS)
        answer = call(units)
        answer, verdict = verify.verify(self.corpus, mode=spec.verify, tier=spec.temporal, as_of=as_of,
                                        units=units, answer=answer, regenerate=call)
        return result | {"answer": answer.text, "answerable": answer.answerable, "citations": list(answer.citations),
                         "abstention_reason": answer.abstention_reason, "verification": verdict.as_dict(),
                         "raw": answer.raw, "evidence": self.evidence(units, as_of)}

    def evidence(self, units, as_of: str) -> list[dict]:
        out = []
        for label, unit in enumerate(units, 1):
            tier = "document" if unit.layer == "asis" else "propagated"
            windows = windows_for(self.corpus, unit.unit_id, tier)
            out.append({"label": label, "unit_id": unit.unit_id, "kind": unit.kind, "source": self.source(unit),
                        "text": unit.text, "valid": [list(w) for w in windows], "in_force": in_force(windows, as_of)})
        return out

    def source(self, unit) -> str:
        """`khoản 1 Điều 9, 23/2020/NĐ-CP`, read from the provision tree."""
        law = (self.corpus.document(unit.document_id) or {"law_id": ""})["law_id"]
        if unit.kind == "instruction":
            return f"lệnh sửa đổi, bãi bỏ trong {law}"
        names, node = [], unit.provision_id
        while node:
            row = self.corpus.db.execute("SELECT level, title, parent_id FROM provisions WHERE id=?", (node,)).fetchone()
            if row is None:
                break
            short = re.match(r"(Điểm|Khoản|Điều)\s+[\w.]*\w", row["title"] or "")
            names.append(short[0] if short else (row["title"] or "").split("\n")[0])
            if row["level"] == "Article":
                break
            node = row["parent_id"]
        return f"{' '.join(names)}, {law}".strip(", ")


def run(engine: Engine, rows: list[dict], out: Path, *, retrieval_only: bool = False) -> int:
    """Answer benchmark rows into `out`, resuming after the ids already there.

    The engine is handed the question and the date only, so no gold field can reach a prompt.
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    if text and not text.endswith("\n"):          # a line cut off by an interrupted run
        text = text[:text.rfind("\n") + 1]
        out.write_text(text, encoding="utf-8")
    done = {json.loads(line)["id"] for line in text.splitlines()}
    todo = [r for r in rows if r["id"] not in done]
    keep = ("answer", "answerable", "citations", "retrieved", "shown_unit_ids", "abstention_reason",
            "verification", "raw")
    with out.open("a", encoding="utf-8") as sink:
        for n, row in enumerate(todo, 1):
            result = engine.ask(row["question"], row["as_of"], generate_answer=not retrieval_only)
            line = {"id": row["id"], "system": engine.spec.name, **{k: result[k] for k in keep if k in result}}
            sink.write(json.dumps(line, ensure_ascii=False) + "\n")
            sink.flush()
            print(f"{engine.spec.name}: {len(done) + n}/{len(rows)}", file=sys.stderr)
    return len(todo)
