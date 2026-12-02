"""Environment check used by the Skill before a parse.

Prints a JSON object and exits 1 only when every PDF backend is missing.
Any one of pymupdf / pdfplumber / pypdf is enough to parse. Optional OCR is
reported but never fails the check.
"""
from __future__ import annotations

import json
import shutil
import sys


def check() -> dict:
    out = {"python": sys.version.split()[0], "required": {}, "optional": {}, "ok": True,
           "backends_available": []}
    for mod in ("pymupdf", "pdfplumber", "pypdf"):
        try:
            m = __import__(mod)
            out["required"][mod] = getattr(m, "__version__", "ok")
            out["backends_available"].append(mod)
        except Exception as exc:  # noqa: BLE001
            if mod == "pymupdf":
                try:
                    import fitz as m  # type: ignore
                    out["required"][mod] = getattr(m, "__version__", "ok (fitz)")
                    out["backends_available"].append(mod)
                    continue
                except Exception:
                    pass
            out["required"][mod] = "MISSING: %s" % exc
    out["ok"] = bool(out["backends_available"])
    for mod in ("pytesseract", "rapidocr_onnxruntime"):
        try:
            __import__(mod)
            out["optional"][mod] = "ok"
        except Exception as exc:  # noqa: BLE001
            out["optional"][mod] = "missing: %s" % exc
    out["optional"]["tesseract_binary"] = shutil.which("tesseract") or "not found"
    out["ocr_available"] = (
        out["optional"].get("tesseract_binary") not in (None, "not found")
        or out["optional"].get("rapidocr_onnxruntime") == "ok"
    )
    return out


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0 if result["ok"] else 1)
