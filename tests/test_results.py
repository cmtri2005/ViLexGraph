"""The saved predictions must give exactly the numbers printed in the thesis."""
import pytest

from vilexgraph import evaluate

# TV-Recall@10, Accuracy, WV, TCS, Joint Accuracy, copied from the thesis tables.
THESIS = {
    "r1": {
        "llm_only": (None, "0.006", "0.008", "0.000", None),
        "bm25": ("0.498", "0.299", "0.261", "0.074", "0.244"),
        "dense": ("0.415", "0.251", "0.272", "0.025", "0.219"),
        "hybrid": ("0.531", "0.296", "0.284", "0.049", "0.270"),
        "hybrid_expansion": ("0.576", "0.296", "0.307", "0.033", "0.264"),
        "graph_ppr": ("0.469", "0.299", "0.276", "0.041", "0.260"),
        "graph_tree": ("0.531", "0.322", "0.288", "0.066", "0.293"),
        "document_date": ("0.656", "0.492", "0.183", "0.303", "0.466"),
        "versioned": ("0.569", "0.428", "0.054", "0.221", "0.363"),
        "versioned_rerank": ("0.723", "0.457", "0.070", "0.213", "0.392"),
        "version_filter": ("0.711", "0.650", "0.004", "0.648", "0.601"),
        "no_filter": ("0.569", "0.315", "0.323", "0.025", "0.273"),
        "no_expansion": ("0.711", "0.659", "0.004", "0.656", "0.608"),
        "no_verifier": ("0.711", "0.666", "0.000", "0.656", "0.624"),
        "vilexgraph": ("0.711", "0.666", "0.000", "0.656", "0.624"),
        "oracle": (None, "0.961", "0.000", "0.959", None),
        "oracle_current": (None, "0.453", "0.510", "0.000", None),
        "versioned_prompt": ("0.569", "0.463", "0.167", "0.311", "0.434"),
        "versioned_rerank_prompt": ("0.723", "0.534", "0.167", "0.344", "0.489"),
    },
    "r2": {
        "llm_only": (None, "0.006", "0.008", "0.000", None),
        "bm25": ("0.498", "0.312", "0.241", "0.090", "0.264"),
        "dense": ("0.415", "0.260", "0.268", "0.041", "0.228"),
        "hybrid": ("0.531", "0.289", "0.304", "0.049", "0.267"),
        "hybrid_expansion": ("0.576", "0.293", "0.311", "0.025", "0.257"),
        "graph_ppr": ("0.469", "0.302", "0.276", "0.066", "0.264"),
        "graph_tree": ("0.531", "0.315", "0.292", "0.049", "0.289"),
        "document_date": ("0.656", "0.498", "0.179", "0.295", "0.473"),
        "versioned": ("0.569", "0.424", "0.062", "0.238", "0.360"),
        "versioned_rerank": ("0.723", "0.479", "0.066", "0.238", "0.402"),
        "version_filter": ("0.711", "0.656", "0.004", "0.648", "0.608"),
        "no_filter": ("0.569", "0.322", "0.315", "0.033", "0.283"),
        "no_expansion": ("0.711", "0.669", "0.004", "0.656", "0.611"),
        "no_verifier": ("0.711", "0.662", "0.000", "0.656", "0.617"),
        "vilexgraph": ("0.711", "0.662", "0.000", "0.656", "0.617"),
        "oracle": (None, "0.958", "0.000", "0.959", None),
        "oracle_current": (None, "0.450", "0.510", "0.000", None),
        "versioned_prompt": ("0.569", "0.460", "0.179", "0.311", "0.437"),
        "versioned_rerank_prompt": ("0.723", "0.553", "0.156", "0.369", "0.511"),
    },
}


@pytest.mark.parametrize("run", ["r1", "r2"])
def test_predictions_reproduce_the_thesis_table(run):
    got = evaluate.table(run)
    assert got.keys() == THESIS[run].keys()
    for system, expected in THESIS[run].items():
        actual = tuple(f"{got[system][m]:.3f}" if m in got[system] else None for m in evaluate.TABLE)
        assert actual == expected, system


def test_scorer_selftest():
    evaluate.selftest()
