"""One-hop graph expansion of retrieved units.

Two edge sets, each used by a different system:

    part     the legal hierarchy: a unit's parent and its direct children (Điều → Khoản → Điểm)
    rel      the amending or repealing instructions aimed at a unit's provision
    rel_up   the same instructions, looked up on the provision and on all its ancestors (ViLexGraph)

Both live in the retrieval index (`provisions` and the `instruction` units), so no graph
database has to run.

**Expansion honours the system's tier.** A neighbour is part of the search space, so a temporal
system only admits neighbours that pass its own predicate; a non-temporal one admits all. An
instruction has no version window: it uses its own effective date, and its effect persists after
the acting document lapses. An instruction without a known date is excluded.

    SEEDS    expand only the top-ranked hits, so the prompt stays bounded
    FANOUT   neighbours taken per seed per edge kind
"""
from __future__ import annotations

from .retrieve import Hit
from .systems import SystemSpec
from .temporal import INSTRUCTION_STARTED, predicate

SEEDS = 5
FANOUT = 3
SIGNAL = "graph"
MAX_DEPTH = 8     # Điều → Khoản → Điểm is three deep; the cap only guards a malformed tree


class Graph:
    """Neighbour lookup over `part` and `rel`."""

    def __init__(self, corpus) -> None:
        self.corpus, self.tree = corpus, corpus.db

    # -- edges ---------------------------------------------------------------------------

    def part(self, provision_id: str) -> list[str]:
        """The parent, then the direct children, of one provision."""
        row = self.tree.execute(
            "SELECT parent_id FROM provisions WHERE id=?", (provision_id,)).fetchone()
        out = [row[0]] if row and row[0] else []
        out += [r[0] for r in self.tree.execute(
            "SELECT id FROM provisions WHERE parent_id=? ORDER BY order_index LIMIT ?",
            (provision_id, FANOUT))]
        return out[:FANOUT + 1]

    def rel(self, provision_id: str, *, tier: str = "none", as_of: str | None = None) -> list[str]:
        """Instructions for this target, applying effectivity before the fanout cap.

        Instruction units use their own event commencement at every temporal tier.
        Tier none preserves the non-temporal baseline's original ordering/cap.
        """
        if tier != "none" and as_of is None:
            raise ValueError("temporal relation lookup requires as_of")
        # A command keeps its effect after the document that issued it lapses: a repealed
        # provision does not come back when the repealing act expires (Luật 80/2015 Điều 154,
        # Luật 64/2025 Điều 57 list no revival; vn-law-verifier 12/11/2026). So a temporal tier
        # only asks that the event has started, never that the actor is still in force.
        where, params = ("", []) if tier == "none" else (f" AND {INSTRUCTION_STARTED}", [as_of])
        return [r[0] for r in self.corpus.db.execute(
            "SELECT u.unit_id FROM units u LEFT JOIN documents d ON d.document_id=u.document_id"
            " WHERE u.kind='instruction' AND u.provision_id=?"
            f"{where} ORDER BY u.unit_id LIMIT ?", [provision_id, *params, FANOUT])]

    def up(self, provision_id: str) -> list[str]:
        """The provision, then its ancestors: a repeal aimed at an ancestor ends this one too."""
        out = [provision_id]
        while len(out) <= MAX_DEPTH:
            row = self.tree.execute("SELECT parent_id FROM provisions WHERE id=?", (out[-1],)).fetchone()
            if not row or not row[0] or row[0] in out:
                break
            out.append(row[0])
        return out

    # -- units ---------------------------------------------------------------------------

    def _units_of(self, provision_ids: list[str], layer: str) -> list[str]:
        """The units that stand for these provisions in `layer`."""
        if not provision_ids:
            return []
        marks = ",".join("?" * len(provision_ids))
        kind = "provision" if layer == "asis" else "version"
        return [r[0] for r in self.corpus.db.execute(
            f"SELECT unit_id FROM units WHERE layer=? AND kind=? AND provision_id IN ({marks})",
            [layer, kind, *provision_ids])]

    def _admit(self, unit_ids: list[str], tier: str, as_of: str) -> list[str]:
        """Keep the units this tier admits at `as_of`, in the order given."""
        if not unit_ids or tier == "none":
            return unit_ids
        marks = ",".join("?" * len(unit_ids))
        kept = set()
        for kind, use in (("instruction", None), (None, tier)):
            clause, params = (INSTRUCTION_STARTED, [as_of]) if use is None else predicate(use, as_of)
            rows = self.corpus.db.execute(
                "SELECT u.unit_id FROM units u"
                " LEFT JOIN documents d ON d.document_id = u.document_id"
                f" WHERE u.unit_id IN ({marks}) AND u.kind {'=' if kind else '!='} ?"
                f" AND {clause}", [*unit_ids, kind or "instruction", *params])
            kept.update(r[0] for r in rows)
        return [u for u in unit_ids if u in kept]


def expand(graph: Graph, spec: SystemSpec, hits: list[Hit], as_of: str,
           seeds: list[Hit] | None = None) -> list[Hit]:
    """`hits` followed by their admitted neighbours, each with a `graph` signal.

    A neighbour already among the hits is not added again, and its first
    appearance keeps the signal it was ranked with.

    With `rel_up` the repeal of an ancestor ends a provision too, so
    the instruction is looked up on the whole chain, and `seeds` — the best matches
    *before* the date filter — start the walk: the provision a question is about
    has already been filtered out of `hits` once something repealed it, and then
    there is nothing left to expand from. Other edge sets are unchanged.
    """
    if not spec.expand or spec.expand_edges == "none" or not (hits or seeds):
        return hits
    corpus = graph.corpus
    seen = {h.unit_id for h in hits}
    extra: list[Hit] = []
    source = seeds if spec.expand_edges == "rel_up" and seeds is not None else hits
    for rank, hit in enumerate(source[:SEEDS]):
        unit = corpus.unit(hit.unit_id)
        if unit is None or unit.provision_id is None:
            continue
        found: list[str] = []
        if spec.expand_edges == "part":
            found += graph._units_of(graph.part(unit.provision_id), spec.layer)
        if spec.expand_edges in ("rel", "rel_up"):
            for target in (graph.up(unit.provision_id) if spec.expand_edges == "rel_up" else [unit.provision_id]):
                found += graph.rel(target, tier=spec.temporal, as_of=as_of)
        for unit_id in graph._admit(found, spec.temporal, as_of):
            if unit_id not in seen:
                seen.add(unit_id)
                extra.append(Hit(unit_id, {SIGNAL: 1.0 / (1 + rank)}))
    return hits + extra
