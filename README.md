# pdf-doc-parser

A layout-aware scientific PDF parser delivered as an Agent Skill. It reconstructs
reading order, tables, sections, formulas and references, then answers questions
with page/bbox evidence.

## 中文速用

触发场景：输入含 `.pdf`，任务要求全文/阅读顺序、标题作者摘要、章节层级、复杂表格、公式与希腊字母、参考文献、图表题注，或需要带页码与 bbox 依据的问答；扫描件也走同一入口。

```bash
python /skills/weekly-skill/scripts/parse_pdf.py --input /input --output /app/output
```

产物在 `/app/output`：`result.json` 按 `case.json` 的 `output_contract` 解析，并同时保留完整 canonical 字段；`document.json`、`document.md`、`tables/`、`figures/`、`selfcheck.json` 可直接复核。每个 block/表格/公式都带 `page` 与 `bbox`；读不出的字段写 `null` 并进入 `uncertainty`，不猜。

## Install

```bash
python -m pip install -r requirements.txt
# optional OCR backends (either one is enough)
python -m pip install -r requirements-ocr.txt
```

Python 3.9+. Core dependencies: `pymupdf`, `pdfplumber`, `pypdf`.

## Run

```bash
python scripts/parse_pdf.py --input /input --output /app/output
# stable wrapper used by the ARM manifest
python src/reproduce.py --input /input --output /app/output
```

The input directory must contain a PDF and may contain `case.json` and
`task.md`. `result.json` is always written, including on failure.

Minimal direct invocation:

```bash
python scripts/parse_pdf.py --pdf paper.pdf --output ./out
```

## Output

| file | contents |
|-|-|
| `result.json` | contract-resolved result, status, evidence, uncertainty |
| `document.json` | full canonical model (pages, blocks, tables, figures, formulas, sections, references) |
| `document.md` | reading-order Markdown |
| `selfcheck.json` | automated consistency checks |
| `evidence_pack.json` | retrieved passages for the task questions |
| `answer_draft.json` | extractive answers with citations |
| `tables/` | one CSV/HTML/Markdown file per table |
| `figures/` | cropped PNG per detected figure |
| `benchmark/results.json` | reproducible structural comparison on the synthetic fixture |

## Design

- No OCR is applied to pages that already have a usable text layer.
- A merged cell is detected from the repeated bbox reported by the line grid, so
  `rowspan`/`colspan` are explicit rather than guessed from text.
- Cropped PDFs (common in slide exports) are normalized from the uncropped
  MediaBox onto the visible page before figure/table geometry is used.
- Contract fields are resolved through an alias table; unresolved fields are
  `null` and listed, never filled with invented content.

## Tests

```bash
python tests/make_fixtures.py tests/fixtures
python -m unittest discover -s tests -v
```

Fixtures are generated locally with `reportlab`; no binary PDF is shipped.

## Limits

See `SKILL.md` and `references/troubleshooting.md`. The parser does not interpret
the scientific meaning of figures, and formula LaTeX is approximate.

## License

MIT. See `LICENSE`.

## Public repository

https://github.com/lzr930/pdf-doc-parser
