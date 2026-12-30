"""The experiment table: every system is one row, and a bad row cannot exist."""
import dataclasses

import pytest

from vilexgraph.evaluate import SYSTEMS
from vilexgraph.framework.systems import REGISTRY, SystemError_, SystemSpec, get


def changed(a: str, b: str) -> set[str]:
    x, y = dataclasses.asdict(REGISTRY[a]), dataclasses.asdict(REGISTRY[b])
    return {k for k in x if x[k] != y[k]} - {"name", "note"}


@pytest.mark.parametrize("a, b, axes", [
    ("vilexgraph", "no_filter", {"temporal", "expand_edges"}),
    ("vilexgraph", "no_expansion", {"expand", "expand_edges"}),
    ("vilexgraph", "no_verifier", {"verify"}),
    ("hybrid", "document_date", {"temporal"}),
    ("hybrid", "version_filter", {"layer", "temporal"}),
    ("hybrid", "graph_ppr", {"ppr"}),
    ("hybrid", "graph_tree", {"expand", "expand_edges"}),
    ("hybrid", "hybrid_expansion", {"query_expansion"}),
    ("versioned", "versioned_rerank", {"rerank", "rerank_model", "pool"}),
    ("versioned", "versioned_prompt", {"prompt"}),
])
def test_each_comparison_moves_only_what_it_asks_about(a, b, axes) -> None:
    assert changed(a, b) == axes


def test_every_reported_system_can_be_run() -> None:
    assert set(SYSTEMS) - set(REGISTRY) == {"oracle", "oracle_current"}


@pytest.mark.parametrize("bad, message", [
    (dict(layer="asis", lexical=True, temporal="version"), "needs layer"),
    (dict(layer="asis", lexical=True, validity_note=True), "needs layer"),
    (dict(lexical=True), "cannot retrieve or filter"),
    (dict(layer="asis"), "needs lexical or dense"),
    (dict(layer="version", lexical=True, expand=2), "needs an edge set"),
    (dict(layer="version", lexical=True, expand=1, expand_edges="rel_up", temporal="version"), "rel_up"),
])
def test_a_meaningless_row_is_rejected(bad, message) -> None:
    with pytest.raises(SystemError_, match=message):
        SystemSpec(name="bad", **bad)


def test_unknown_names_are_rejected_with_the_list() -> None:
    with pytest.raises(SystemError_, match="vilexgraph"):
        get("b99")
