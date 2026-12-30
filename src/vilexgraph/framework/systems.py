"""Every system in the experiments, as one row of one table.

A baseline is not a separate implementation: it is the same pipeline with something switched off.
All systems share one retriever, one generator, one prompt and one `k`, so two rows differ only in
what the comparison asks about. The decisive axis is `temporal`, a tier of `temporal.TIERS`.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .temporal import LAYER_B_ONLY, TIERS

LAYERS = ("asis", "version")                      # text as published | text of each version
EXPAND_EDGES = ("none", "rel", "part", "rel_up")  # see graphx.py
VERIFY_MODES = ("off", "warn", "reject")
RERANKER = "AITeamVN/Vietnamese_Reranker"


class SystemError_(ValueError):
    """A configuration that cannot mean what it says."""


@dataclass(frozen=True, slots=True)
class SystemSpec:
    """One row of the experiment table."""

    name: str
    layer: str | None = None          # None = no retrieval at all
    lexical: bool = False
    dense: bool = False
    rerank: bool = False
    rerank_model: str = ""            # cross-encoder id
    pool: int = 0                     # candidates fused and reranked before the top-k cut
    temporal: str = "none"            # a tier of temporal.TIERS
    context: bool = False             # prepend the document/chapter/article header to each unit
    expand: int = 0                   # hops
    expand_edges: str = "none"        # which edge set those hops follow
    verify: str = "off"
    k: int = 20
    note: str = ""
    validity_note: bool = False       # print each unit's validity windows in the prompt
    query_expansion: bool = False     # RAG-Fusion rewrites + HyDE passage, fused by RRF
    ppr: bool = False                 # HippoRAG-style Personalized PageRank over the provision graph
    prompt: str = "default"           # a key of generate.PROMPTS

    def __post_init__(self) -> None:
        if self.temporal not in TIERS:
            raise SystemError_(f"{self.name}: unknown tier {self.temporal!r}")
        if self.layer is not None and self.layer not in LAYERS:
            raise SystemError_(f"{self.name}: unknown layer {self.layer!r}")
        if self.verify not in VERIFY_MODES:
            raise SystemError_(f"{self.name}: unknown verify mode {self.verify!r}")
        if self.expand_edges not in EXPAND_EDGES:
            raise SystemError_(f"{self.name}: unknown edge set {self.expand_edges!r}")
        if self.retrieves and not (self.lexical or self.dense):
            raise SystemError_(f"{self.name}: a retrieving system needs lexical or dense")
        if not self.retrieves and (self.lexical or self.dense or self.temporal != "none"):
            raise SystemError_(f"{self.name}: layer=None cannot retrieve or filter")
        # A version window describes a version, so it says nothing about an as-published unit.
        if self.temporal in LAYER_B_ONLY and self.layer != "version":
            raise SystemError_(f"{self.name}: tier {self.temporal!r} needs layer 'version'")
        if self.validity_note and self.layer != "version":
            raise SystemError_(f"{self.name}: validity_note needs layer 'version'")
        if self.expand_edges == "rel_up" and self.temporal != "propagated":
            raise SystemError_(f"{self.name}: rel_up needs tier propagated")
        if self.expand and self.expand_edges == "none":
            raise SystemError_(f"{self.name}: expand={self.expand} needs an edge set")
        if self.query_expansion and not (self.lexical and self.dense):
            raise SystemError_(f"{self.name}: query expansion is defined over the hybrid retriever")
        if self.ppr and (self.layer != "asis" or self.temporal != "none" or self.expand):
            raise SystemError_(f"{self.name}: ppr needs layer 'asis', tier 'none' and no other expansion")

    @property
    def retrieves(self) -> bool:
        return self.layer is not None

    def variant(self, name: str, **changes) -> "SystemSpec":
        return replace(self, name=name, **changes)


_HYBRID = SystemSpec("hybrid", layer="asis", lexical=True, dense=True, context=True,
                     note="Hybrid RAG: BM25 + dense, fused by RRF")
_VERSIONED = _HYBRID.variant("versioned", layer="version", validity_note=True,
                             note="Versioned RAG: every version with its dates; the model chooses")
_RERANKED = _VERSIONED.variant("versioned_rerank", rerank=True, rerank_model=RERANKER, pool=100,
                               note="Versioned RAG + cross-encoder reranker")
_OURS = SystemSpec("vilexgraph", layer="version", lexical=True, dense=True, context=True, temporal="propagated",
                   expand=1, expand_edges="rel_up", verify="reject",
                   note="ViLexGraph: filter by propagated validity, expand to amending instructions, verify citations")

REGISTRY: dict[str, SystemSpec] = {s.name: s for s in (
    _OURS,
    _OURS.variant("no_filter", temporal="none", expand_edges="rel", note="ViLexGraph without the temporal filter"),
    _OURS.variant("no_expansion", expand=0, expand_edges="none", note="ViLexGraph without graph expansion"),
    _OURS.variant("no_verifier", verify="off", note="ViLexGraph without the verifier"),
    SystemSpec("llm_only", note="The generator alone, no retrieval"),
    SystemSpec("bm25", layer="asis", lexical=True, context=True, note="BM25"),
    SystemSpec("dense", layer="asis", dense=True, context=True, note="Dense retrieval"),
    _HYBRID,
    _HYBRID.variant("hybrid_expansion", query_expansion=True, note="Hybrid RAG + RAG-Fusion rewrites and HyDE"),
    _HYBRID.variant("graph_ppr", ppr=True, note="GraphRAG: Personalized PageRank"),
    _HYBRID.variant("graph_tree", expand=1, expand_edges="part", note="GraphRAG: provision tree"),
    _HYBRID.variant("document_date", temporal="document", note="Hybrid RAG + filter by document dates"),
    _VERSIONED,
    _RERANKED,
    _VERSIONED.variant("versioned_prompt", prompt="versioned", note="Versioned RAG with a dedicated prompt"),
    _RERANKED.variant("versioned_rerank_prompt", prompt="versioned",
                      note="Versioned RAG + reranker with a dedicated prompt"),
    _HYBRID.variant("version_filter", layer="version", temporal="version",
                    note="Versioned RAG + filter by each version's own dates"),
)}


def get(name: str) -> SystemSpec:
    try:
        return REGISTRY[name]
    except KeyError:
        raise SystemError_(f"unknown system {name!r}; known: {', '.join(REGISTRY)}") from None
