# Troubleshooting

## `status=failed`, no blocks

- No PDF in `/input`: place the file in the input root or a subdirectory; the
  parser walks the tree and picks the largest PDF.
- Encrypted PDF: decrypt it first (`qpdf --decrypt` or PyMuPDF with a password).
  The parser does not attempt password guessing.
- All pages image-only and OCR unavailable: install `rapidocr-onnxruntime`
  (`pip install -r requirements-ocr.txt`) or tesseract, then rerun with
  `--ocr on`.

## `status=partial`

Check `result.uncertainty`:

| issue id | meaning | action |
|-|-|-|
| `no_text_layer` | page has < 40 characters | enable OCR |
| `ocr_unavailable` | no OCR backend found | install one backend |
| `empty_pages` | page has no blocks after layout | inspect the page image |
| `garbled_text` | high ratio of replacement/control characters | try another backend; report the page |
| `out_of_page` | a block bbox exceeded the visible page | usually a cropped MediaBox; check `bbox` |
| `caption_unmatched` | caption not linked to a figure/table | position may be > 110 pt away |
| `table_bbox_estimated` | pdfplumber fallback | verify cells against the page |
| `contract_unresolved` | contract field not mapped | inspect `_contract_resolution.unresolved` |

## Wrong reading order

- A two-column page misread as one column: the gutter vote needs at least six
  narrow lines. Pages with very few body lines fall back to a single band.
- A three-column page misread as four: ragged edges create a false gutter; the
  parser fuses minima closer than `max(10, 0.045 * width)`. If a real narrow
  sidebar is fused, pass a smaller page range and inspect `pages[].columns`.
- Rotated pages: coordinates are kept in the page's visible frame. For scans
  with rotation 90/270, pre-rotate the PDF for best results.

## Tables

- Merged cells not detected: the detector needs visible ruling lines. For
  borderless tables use `--table-strategy text`; cells are then approximate and
  `method="text_lines"`.
- A table split across pages: continuation requires the same column count and
  compatible x geometry; otherwise two tables are reported.
- A page frame detected as a table: rejected when it covers > 85% of the page.

## OCR

- `rapidocr_onnxruntime` is pure pip and bundles models; first call downloads
  nothing but loads ~15 MB into memory.
- `pytesseract` needs the separate tesseract binary with the language packs
  (`eng`, `chi_sim`).
- OCR pages use left-edge clustering for columns; if a page has a centered
  title, the title may become its own block. This is expected and keeps the
  title text intact.

## Performance

A 20-page born-digital paper typically parses in a few seconds. Figure/table
passes dominate. Use `--max-pages` for a quick look; table detection is skipped
for pages beyond the limit, and a `page_limit` warning is recorded.
