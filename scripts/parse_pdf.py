#!/usr/bin/env python3
"""Command-line entry point for the literature-document parser.

Usage:
    python3 scripts/parse_pdf.py --input /input --output /app/output
    python3 scripts/parse_pdf.py --pdf paper.pdf --output out --questions "What is ...?"
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pdfdoc import pipeline  # noqa: E402


def _writable_dir(path: str) -> str:
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".write_test")
        with open(probe, "w") as fh:
            fh.write("ok")
        os.remove(probe)
        return path
    except Exception:
        return os.path.join(os.getcwd(), "output")


def main() -> int:
    ap = argparse.ArgumentParser(description="Evidence-anchored PDF document parser")
    ap.add_argument("--input", default="/input", help="directory containing case.json, task.md and the PDF")
    ap.add_argument("--output", default="/app/output", help="output directory")
    ap.add_argument("--pdf", default="", help="parse this PDF directly, bypassing case.json discovery")
    ap.add_argument("--questions", action="append", default=[], help="extra question(s) to ground")
    ap.add_argument("--table-strategy", choices=["auto", "lines", "text"], default="auto")
    ap.add_argument("--ocr", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--max-pages", type=int, default=0)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    out = _writable_dir(args.output)
    if args.pdf:
        # a one-file case is useful for tests and for direct CLI use
        inp = os.path.join(out, "_input")
        os.makedirs(inp, exist_ok=True)
        case_path = os.path.join(inp, "case.json")
        case = {}
        if os.path.isfile(case_path):
            try:
                with open(case_path, encoding="utf-8") as fh:
                    case = json.load(fh)
            except Exception:
                case = {}
        case["pdf"] = os.path.abspath(args.pdf)
        if args.questions:
            case["questions"] = args.questions
        with open(case_path, "w", encoding="utf-8") as fh:
            json.dump(case, fh, ensure_ascii=False)
        args.input = inp
    elif args.questions:
        case_path = os.path.join(args.input, "case.json")
        case = {}
        if os.path.isfile(case_path):
            with open(case_path, encoding="utf-8") as fh:
                case = json.load(fh)
        case["questions"] = list(case.get("questions", [])) + args.questions
        with open(case_path, "w", encoding="utf-8") as fh:
            json.dump(case, fh, ensure_ascii=False)

    result = pipeline.run(args.input, out, table_strategy=args.table_strategy, ocr=args.ocr,
                          max_pages=args.max_pages or None, verbose=not args.quiet)
    print(json.dumps({"result": os.path.join(out, "result.json"), "status": result.get("status")},
                     ensure_ascii=False))
    return 0 if result.get("status") != "failed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
