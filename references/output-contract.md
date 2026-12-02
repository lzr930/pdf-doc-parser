# Output contract

## Input

```
/input/
  case.json     # case_id, task, output_contract, optional questions
  task.md       # human-readable task; numbered questions are parsed
  *.pdf         # the material (largest PDF is chosen if several)
```

`output_contract` may be:

- a list of field names: `["title", "sections", ...]`;
- `{"fields": [...]}` or `{"required": [...]}`;
- a JSON-schema object with `properties`;
- a nested mapping of field -> description.

Field names are normalized (case, spaces, `-`/`_`) and resolved through an alias
table. Dotted paths such as `document.page_count` are supported.

## Always-present envelope

```json
{
  "case_id": "case-001",
  "status": "success | partial | failed",
  "_contract_resolution": {"fields": [], "unresolved": []},
  "_source": {"file": "paper.pdf", "sha256": "...", "page_count": 12, "backend": "pymupdf"},
  "_run": {"started_at": "...", "duration_s": 4.2, "command": "..."},
  "uncertainty": [],
  "answers": [],
  "artifacts": []
}
```

## Canonical fields

| field | type | notes |
|-|-|-|
| `title`, `authors`, `abstract`, `keywords` | string | first matching block; PDF metadata is only a fallback |
| `metadata` | object | bibliographic fields, DOI, year |
| `pages` | array | per-page size, rotation, `n_columns`, `is_scanned`, `ocr_used`, text, block ids |
| `blocks` | array | id, page, bbox, type, text, column, reading order, font size, lines |
| `sections` | array | id, title, level, number, parent, page_start/page_end, block_id |
| `tables` | array | id, page, bbox, n_rows/n_cols, header_rows, cells, caption, CSV/MD/HTML |
| `figures` | array | id, page, bbox, kind (raster/vector), caption, PNG path |
| `formulas` | array | id, page, bbox, text, latex_guess, number, confidence |
| `references` | array | index, text, year, doi, arxiv, url, authors_guess, parse_confidence |
| `page_map` | array | block_id -> page + bbox + type (usable as `evidence`) |
| `answers` | array | question, answer, answer_type, evidence[], confidence, needs_review |
| `text` / `markdown` | string | reading-order plain text / Markdown |
| `document_structure` | object | sections + blocks + reading_order ids |
| `uncertainty` | array | id, message, severity, page, bbox, block_id |

Unknown contract fields become `null` and are listed in
`_contract_resolution.unresolved`; the run status is then `partial`. This is
intentional: a missing field is visible, not fabricated.

## Block types

`title`, `authors`, `affiliation`, `abstract`, `keywords`, `heading`,
`paragraph`, `caption`, `footnote`, `reference`, `formula`, `other`.

## Evidence rules

- `bbox` is `[x0, y0, x1, y1]` in PDF points with the origin at the top-left of
  the visible page.
- Table cell bboxes are present when the backend supplies them; the pdfplumber
  fallback marks `table_bbox_estimated`.
- Answers always carry at least one evidence object; a `null` answer carries an
  empty list and `needs_review=true`.
- Low-confidence OCR lines keep `ocr_conf`; do not treat them as exact text.
