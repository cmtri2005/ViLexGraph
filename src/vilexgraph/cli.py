"""`vilexgraph index | embed | ask | serve | run | evaluate`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import evaluate, qa
from .framework import systems
from .framework.corpus import Corpus, build, build_lexical

INDEX = Path("outputs/index.sqlite")


def _engine_options(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--system", choices=sorted(systems.REGISTRY), default="vilexgraph")
    ap.add_argument("--index", type=Path, default=INDEX)
    ap.add_argument("--embed", type=Path, help="folder written by `vilexgraph embed`")
    ap.add_argument("--lexical-only", action="store_true", help="BM25 without embeddings")
    ap.add_argument("--provider", default=qa.PROVIDER)
    ap.add_argument("--model", default=qa.MODEL)
    ap.add_argument("--expansions", type=Path, help="frozen query expansions (system hybrid_expansion)")


def _engine(args, **extra) -> qa.Engine:
    return qa.Engine(args.system, index=args.index, embed=args.embed, lexical_only=args.lexical_only,
                     provider=args.provider, model=args.model, expansions=args.expansions, **extra)


def show(result: dict, evidence: int = 3) -> None:
    print(f"\n[{result['as_of']}] {result['system']}")
    if "raw" in result:
        if result["abstention_reason"]:
            print("Chưa đủ căn cứ để trả lời.")
        elif not result["answerable"]:
            print("Quy định đã hết hiệu lực hoặc chưa có hiệu lực vào ngày này.")
        else:
            print(result["answer"])
    cited = [e for e in result["evidence"] if e["unit_id"] in result["citations"]]
    for e in cited or result["evidence"][:evidence]:
        spans = "; ".join(f"{a} → {b or 'nay'}" for a, b in e["valid"])
        print(f"  [{e['label']}] {e['source']}  (hiệu lực: {spans or 'không có'})\n      "
              + e["text"].replace("\n", "\n      ")[:600])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="vilexgraph", description="Hỏi đáp pháp luật Việt Nam theo mốc hiệu lực.")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("index", help="build the retrieval index")
    p.add_argument("source", type=Path, help="dataset/sample, dataset/corpus, or the pipeline's data/ folder")
    p.add_argument("out", type=Path, nargs="?", default=INDEX)

    p = sub.add_parser("embed", help="embed the index for dense retrieval")
    p.add_argument("--index", type=Path, default=INDEX)
    p.add_argument("--out", type=Path, default=Path("outputs/embed"))
    p.add_argument("--layer", choices=systems.LAYERS, default="version", help="asis is only for baselines")
    p.add_argument("--batch", type=int, default=32)

    p = sub.add_parser("ask", help="answer one question at one or more dates")
    p.add_argument("question")
    p.add_argument("--as-of", action="append", required=True, metavar="YYYY-MM-DD")
    p.add_argument("--no-llm", action="store_true", help="show the evidence in force, without an answer")
    p.add_argument("--json", action="store_true")
    _engine_options(p)

    p = sub.add_parser("serve", help="local web page")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-llm", action="store_true")
    _engine_options(p)

    p = sub.add_parser("run", help="answer ViLexTime and write predictions")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dates", choices=("mid_interval", "boundary"), default="mid_interval")
    p.add_argument("--limit", type=int)
    p.add_argument("--retrieval-only", action="store_true")
    p.add_argument("--hits-cache", type=Path, default=Path("outputs/retrieval.sqlite"))
    _engine_options(p)

    sub.add_parser("evaluate", help="score predictions, or --table for the thesis tables", add_help=False)

    args, rest = ap.parse_known_args(argv)
    if args.command == "evaluate":
        return evaluate.main(rest)
    if rest:
        ap.error(f"unrecognized arguments: {' '.join(rest)}")
    try:
        if args.command == "index":
            log = lambda message: print(message, file=sys.stderr, flush=True)  # noqa: E731
            build(args.source, args.out, log=log)
            build_lexical(args.out, log=log)
            corpus = Corpus(args.out)
            print(json.dumps(corpus.counts(), indent=1))
        elif args.command == "embed":
            from .embed import embed
            print(f"{embed(args.index, args.out, args.layer, batch=args.batch):,} texts -> {args.out / args.layer}")
        elif args.command == "ask":
            engine = _engine(args)
            results = [engine.ask(args.question, day, generate_answer=not args.no_llm) for day in args.as_of]
            if args.json:
                print(json.dumps(results, ensure_ascii=False, indent=1))
            else:
                for result in results:
                    show(result)
        elif args.command == "serve":
            from .web import serve
            serve(_engine(args), args.port, generate_answer=not args.no_llm)
        elif args.command == "run":
            rows = [r for r in evaluate.load() if r["as_of_strategy"] == args.dates][:args.limit]
            qa.run(_engine(args, cache=args.hits_cache), rows, args.out, retrieval_only=args.retrieval_only)
            print(f"score it: vilexgraph evaluate {args.out}")
    except (ValueError, FileNotFoundError, qa.llm.LLMError) as error:
        sys.exit(f"vilexgraph: {error}")


if __name__ == "__main__":
    main()
