import json

import pytest

from vilexgraph.framework.expansion import (ExpansionStore, fuse_many, parse_expansion,
                                            personalized_pagerank)
from vilexgraph.framework.retrieve import Hit

REPLY = json.dumps({"rewrites": ["a", "b", "c"], "passage": "Điều 1. ..."}, ensure_ascii=False)


def test_parse_rejects_malformed():
    assert parse_expansion("```json\n" + REPLY + "\n```")["rewrites"] == ["a", "b", "c"]
    with pytest.raises(ValueError):
        parse_expansion(json.dumps({"rewrites": ["a"], "passage": "x"}))
    with pytest.raises(ValueError):
        parse_expansion("not json")


def test_store_calls_once_and_freezes(tmp_path):
    calls = []

    def generate(system, user):
        calls.append(user)
        return REPLY, {"model": "m"}

    path = tmp_path / "exp.jsonl"
    store = ExpansionStore(path, generate)
    assert store.queries("q?") == ["q?", "a", "b", "c", "Điều 1. ..."]
    store.queries("q?")
    assert len(calls) == 1
    frozen = ExpansionStore(path)          # no generator: read-only replay
    assert frozen.queries("q?")[1:4] == ["a", "b", "c"]
    with pytest.raises(KeyError):
        frozen.queries("other?")


def test_fuse_many_rewards_agreement():
    fused = fuse_many([[Hit("x"), Hit("y")], [Hit("y"), Hit("z")], [Hit("y")]], k=2)
    assert [h.unit_id for h in fused] == ["y", "x"]


def test_ppr_spreads_from_seed_and_ignores_unreachable():
    edges = {"s": {"a"}, "a": {"s", "b"}, "b": {"a"}, "far": set()}
    rank = personalized_pagerank(edges, {"s": 1.0})
    assert rank["s"] > rank["a"] > rank["b"] > 0
    assert rank["far"] == 0
    assert abs(sum(rank.values()) - 1) < 1e-9
