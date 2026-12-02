#!/usr/bin/env python3
"""ARM entrypoint wrapper.

Keeps the manifest entrypoint stable while letting the platform pass only the
standard --input/--output arguments.  All parsing logic lives in
scripts/parse_pdf.py and the pdfdoc package next to it.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "parse_pdf.py"


def main() -> int:
    args = sys.argv[1:] or ["--input", "/input", "--output", "/app/output"]
    cmd = [sys.executable, str(CLI), *args]
    print("[run_skill]", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
