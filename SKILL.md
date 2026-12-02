---
name: pdf-doc-parser
description: Parse scientific PDFs into evidence-linked structure and answer questions from them. Use for 文献解析, 论文阅读, PDF 文档解析, 多栏/双栏 reading order, complex tables with merged cells, section hierarchy, formulas and Greek/sub-superscripts, references, scanned PDF OCR, or any task that must return page and bbox citations for every extracted block. Trigger on .pdf inputs even when the user only asks "这篇论文讲了什么" or "把表格/章节提取出来".
---

# PDF Document Parser

Turn one scientific PDF into a structured, page-addressable document and answer
task questions with extractable evidence. The parser never invents text: every
block, table cell, figure and formula carries `page` + `bbox`, and anything it
cannot read is reported in `uncertainty`.

## When to use

Use this Skill when the input contains a PDF and the task asks for one or more of:

- full text, reading order, or translation of a paper;
- title, authors, abstract, keywords, sections, references;
- tables, merged cells, multi-row headers, cross-page continuations;
- figures/plots with captions, or formula numbering and symbols;
- question answering that must cite page/paragraph/table evidence;
- scanned or image-only PDFs that need OCR.

Do not use it for Office/HTML files; convert those with their own tools first.

## Quick start

Run the parser first; do not retype the PDF by hand.

```bash
python /skills/weekly-skill/scripts/check_env.py          # informational; needs one backend
python /skills/weekly-skill/scripts/parse_pdf.py --input /input --output /app/output
```

The second command is the required one. It writes `/app/output/result.json`,
`document.json`, `document.md`, table/figure artifacts and `selfcheck.json`.
Always use the absolute `/skills/weekly-skill/...` path: the harness may run
from `/app`, not from the Skill directory. If that directory does not exist in
your sandbox, substitute the directory containing this `SKILL.md`.

If `check_env.py` reports all three backends missing, try
`pip install pymupdf pdfplumber pypdf` once, then rerun the parser. If `/app/output`
is not writable, pass `--output /app/work/output` and copy the files back.

`--input` is the directory holding `case.json`, `task.md` and the PDF; `--output`
is where `result.json` and the editable artifacts are written. If `--input` is
omitted the parser reads `/input`; if `--output` is omitted it writes
`/app/output` when writable, otherwise `./output`.

Useful flags:

```bash
--pdf PATH              parse one explicit PDF
--questions "Q1" "Q2"   extra questions besides case.json / task.md
--table-strategy auto|lines|text
--ocr auto|on|off       default auto (OCR only pages with no text layer)
--max-pages N           stop after N pages (records a page_limit warning)
```

Exit code is `0` for success/partial and `2` for failed. A failed run still
writes a valid `result.json` with `status` and the reason.

## Execution protocol

1. Read `/input/case.json` and `/input/task.md` once to know the required fields
   and questions. Do not try to answer a layout question by eyeballing text.
2. Run the parser exactly as in Quick start. It returns in seconds for ordinary
   papers and writes all artifacts before exiting.
3. Open `/app/output/result.json`. Check `status`, `_contract_resolution.unresolved`
   and `answers`. Every contract field is already present, with `null` where the
   document genuinely does not provide it.
4. If `task.md` asks for something outside pure extraction (a translation, a
   short summary, a comparison of two passages), use `document.md` and the
   `page_map`/`blocks` evidence in `result.json`. Add your answer under
   `answers` (or the contract field that names it) and keep the page/bbox
   citation. Do not replace the parser's structured fields with prose.
5. If the parser reports `partial`, keep the partial artifacts and state the
   exact limitation in `uncertainty`; never fill a missing value by guessing.

## Output contract

`result.json` always contains:

| field | meaning |
|-|-|
| `case_id` | copied from `case.json` (`case_id` or `id`) |
| `status` | `success`, `partial`, `failed` |
| every `output_contract` field | resolved from the canonical model; `null` if genuinely unavailable |
| `_contract_resolution.unresolved` | contract fields that could not be resolved |
| `_source` | file name, SHA-256, page count, backend |
| `_run` | timestamps, duration, stage timings, exact command |
| `uncertainty` | typed issues with page/bbox whenever known |
| `answers` | extractive answers with evidence and `needs_review` |
| `artifacts` | relative paths of all emitted files |

`output_contract` is read from `case.json` and may be a list, `{"fields": [...]}`,
`{"required": [...]}`, or a JSON-schema `properties` object. Common English and
Chinese field names are mapped (`title/标题`, `sections/章节`, `tables/表格`,
`formulas/公式`, `references/参考文献`, `answers/回答`, `evidence/证据`, ...).
When no contract is present the full canonical document is returned, so the
result is always a superset rather than a guess at one fixed schema.

Side artifacts: `document.json` (full model), `document.md` (reading-order
Markdown), `selfcheck.json` (automated checks), `evidence_pack.json` (retrieval
candidates), `answer_draft.json`, `tables/*.csv|md|html`, `figures/*.png`.
All relative paths are listed in `result.artifacts`.

## Method (what the parser does)

1. **Extraction ladder** — PyMuPDF first; pdfplumber, pypdf and `pdftotext` are
   fallbacks. Text is cleaned of ligatures, NBSP and control characters.
2. **Page furniture** — a margin line is removed only when the same normalized
   string recurs across pages; one-off margin notes are kept and flagged.
3. **Columns and reading order** — gutters are found from narrow-line crossings,
   false minima are fused, and lines that genuinely span the gutter become band
   boundaries. Text is emitted column by column, top to bottom. For OCR pages,
   columns are inferred from clustered left edges instead.
4. **Paragraphs** — baseline spacing, font-size change, first-line indent,
   hyphenation and CJK spacing decide continuation. Short bibliographic tails
   (`doi:`, page ranges) stay with their reference.
5. **Structure** — title/authors/affiliation/abstract/keywords, multi-level
   numbered headings, captions, footnotes and a reference list with year/DOI/
   arXiv/URL when present.
6. **Tables** — PyMuPDF line grids first; repeated cell boxes become explicit
   `rowspan`/`colspan`; header rows and cross-page continuations are detected.
   pdfplumber is used only when no ruled table exists, and its boxes are
   validated against the visible page.
7. **Figures and formulas** — raster images and dense vector clusters are
   cropped to PNG and linked to the nearest caption. Display formulas are
   detected by isolation + centering + numbering; sub/superscripts are rebuilt
   as `^{...}`/`_{...}` and a LaTeX guess is recorded with a confidence.
8. **QA** — BM25 retrieves passages, then an extractive answer returns the
   supporting sentence or table cell with page and bbox. If no passage clears
   the evidence floor, the answer is `null`, `needs_review=true`, and the reason
   is stated. Table questions are answered by row/column lookup.

## Evidence and honesty rules

- Every block/table/formula has `page` and `bbox` in PDF points; `page_map`
  lists all block locators. `document.md` preserves reading order.
- `status=partial` when a page has no text layer, OCR is unavailable, a contract
  field is unresolved, or the text layer looks garbled.
- Scanned pages are marked `is_scanned`; OCR pages `ocr_used`. If no OCR backend
  is installed the issue is `ocr_unavailable` — never silently guessed.
- Do not overwrite `null` answers with plausible text. Report the limit instead.

## Limits

- Formula output is best-effort linear text/LaTeX, not a full MathML/OMML tree.
- Tables without ruling lines are approximate; cell bboxes may be estimated by
  the pdfplumber fallback and are marked `table_bbox_estimated`.
- Figure detection records position and caption; it does not interpret the
  scientific meaning of a plot.
- Encrypted PDFs must be decrypted by the caller; the parser reports failure.
- OCR accuracy depends on scan quality and the installed backend (`tesseract`
  or `rapidocr_onnxruntime`); low-confidence lines keep `ocr_conf`.

## Files

- `scripts/parse_pdf.py` — CLI entry point.
- `scripts/pdfdoc/` — extraction, layout, classification, tables, figures,
  formulas, sections, QA, contract resolution and the pipeline.
- `references/method.md` — algorithm details and thresholds.
- `references/output-contract.md` — field mapping and result schema.
- `references/troubleshooting.md` — failure modes and fixes.
- `examples/` — a minimal case and an illustrative output (not a test answer).
- `tests/` — fixture generator and unit tests (no PDFs are shipped).

Version 1.0.0. See `README.md` for installation and maintenance.
