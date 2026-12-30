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

from .hits import Hit
from .systems import SystemSpec

SEEDS = 5
FANOUT = 3
SIGNAL = "graph"
MAX_DEPTH = 8     # Điều → Khoản → Điểm is three deep; the cap only guards a malformed tree


class Graph:
    """Neighbour lookup over `part` and `rel`."""

    def __init__(self, corpus) -> None:
        self.corpus = corpus

    def part(self, provision_id: str) -> list[str]:
        """The parent, then the direct children, of one provision."""
        parent = self.corpus.parent(provision_id)
        return ([parent] if parent else []) + self.corpus.children(provision_id, FANOUT)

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
        return self.corpus.instructions(provision_id, FANOUT, started_by=None if tier == "none" else as_of)

    def up(self, provision_id: str) -> list[str]:
        """The provision, then its ancestors: a repeal aimed at an ancestor ends this one too."""
        out = [provision_id]
        while len(out) <= MAX_DEPTH:
            parent = self.corpus.parent(out[-1])
            if not parent or parent in out:
                break
            out.append(parent)
        return out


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
            found += corpus.units_of(graph.part(unit.provision_id), spec.layer)
        if spec.expand_edges in ("rel", "rel_up"):
            for target in (graph.up(unit.provision_id) if spec.expand_edges == "rel_up" else [unit.provision_id]):
                found += graph.rel(target, tier=spec.temporal, as_of=as_of)
        for unit_id in corpus.admitted(found, spec.temporal, as_of):
            if unit_id not in seen:
                seen.add(unit_id)
                extra.append(Hit(unit_id, {SIGNAL: 1.0 / (1 + rank)}))
    return hits + extra
