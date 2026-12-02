"""End-to-end tests on generated PDFs.

Run from the project root:

    python tests/make_fixtures.py tests/fixtures
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, HERE)

import make_fixtures  # noqa: E402
from pdfdoc import pipeline  # noqa: E402


class ParserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="pdfdoc-test-")
        cls.fixtures = os.path.join(cls.tmp, "fixtures")
        os.makedirs(cls.fixtures, exist_ok=True)
        make_fixtures.main(cls.fixtures)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _run(self, pdf_name: str, contract: Optional[dict] = None, questions=None) -> dict:
        case_dir = tempfile.mkdtemp(dir=self.tmp)
        shutil.copy(os.path.join(self.fixtures, pdf_name), os.path.join(case_dir, "paper.pdf"))
        case = {"case_id": "test-" + pdf_name, "task": "parse"}
        if contract:
            case["output_contract"] = contract
        if questions:
            case["questions"] = questions
        with open(os.path.join(case_dir, "case.json"), "w", encoding="utf-8") as fh:
            json.dump(case, fh, ensure_ascii=False)
        out = os.path.join(case_dir, "out")
        pipeline.run(case_dir, out, verbose=False)
        with open(os.path.join(out, "result.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def test_two_column_layout(self):
        res = self._run("two_column.pdf")
        self.assertEqual([p["n_columns"] for p in res["pages"]], [2, 2, 1])
        self.assertEqual(res["title"], "Reading Order and Table Structure in Multi-Column Scientific PDFs")
        self.assertEqual(res["authors"], "A. Researcher, B. Coauthor and C. Writer")
        self.assertEqual(len(res["tables"]), 2)
        self.assertEqual(len(res["figures"]), 1)
        self.assertEqual(len(res["formulas"]), 2)
        self.assertEqual(len(res["references"]), 6)
        self.assertTrue(res["status"] in ("success", "partial"))

    def test_merged_cells(self):
        res = self._run("two_column.pdf")
        t2 = next(t for t in res["tables"] if t["n_cols"] == 5)
        cells = {(c["row"], c["col"]): c for c in t2["cells"]}
        self.assertEqual(cells[(0, 0)]["colspan"], 2)
        self.assertEqual(cells[(0, 2)]["colspan"], 3)
        self.assertEqual(t2["header_rows"], 2)
        self.assertIn("colspan=\"2\"", t2["html"])
        self.assertIn("| Treatment |", t2["markdown"])

    def test_three_columns_do_not_interleave(self):
        res = self._run("three_column.pdf")
        self.assertEqual([p["n_columns"] for p in res["pages"]], [3, 3])
        for b in res["blocks"]:
            if b["type"] == "paragraph":
                self.assertFalse("Column 1" in b["text"] and "Column 2" in b["text"], b["text"])

    def test_chinese_contract_and_answers(self):
        res = self._run(
            "two_column.pdf",
            contract={"fields": ["标题", "作者", "章节", "表格", "公式", "参考文献", "回答", "证据", "状态"]},
            questions=["What is the mean of the High group in Table 2?"],
        )
        for key in ("标题", "作者", "章节", "表格", "公式", "参考文献", "回答", "证据", "状态"):
            self.assertIn(key, res)
            self.assertIsNotNone(res[key], key)
        self.assertEqual(res["回答"][0]["answer"], "19.2")
        self.assertEqual(res["回答"][0]["evidence"][0]["page"], 2)
        self.assertEqual(res["_contract_resolution"]["unresolved"], [])

    def test_scanned_ocr_if_available(self):
        from pdfdoc import extract
        engine = extract.OcrEngine()
        if not engine.available:
            self.skipTest("no OCR backend")
        res = self._run("scanned.pdf")
        self.assertTrue(res["pages"][0]["ocr_used"])
        self.assertGreater(len(res["blocks"]), 5)
        self.assertEqual(res["pages"][0]["n_columns"], 2)


if __name__ == "__main__":
    unittest.main()
