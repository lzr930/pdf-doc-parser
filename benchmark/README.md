# Structural check (synthetic, deterministic)

`results.json` records a reproducible comparison on `tests/fixtures/two_column.pdf`,
whose ground truth is known because `tests/make_fixtures.py` draws it.

What is measured on page 2:

- **Page furniture in body text** — PyMuPDF `get_text("text")` emits the running
  header, year and page number (3 lines). The Skill removes cross-page repeated
  furniture (0 lines).
- **Table structure** — PyMuPDF flattens Table 2 into bare lines with no row/column
  index and no merged-header relation. The Skill returns 22 cells covering all 25
  grid slots, with `Treatment` colspan=2 and `Measurement` colspan=3; covered
  slots stay empty instead of being duplicated.

These are structural facts, not a leaderboard. The platform's three hidden cases
and its baseline comparison are the authority for the actual score.

Reproduce:

```bash
python tests/make_fixtures.py tests/fixtures
python scripts/parse_pdf.py --input tests/sample_case --output execution/sample_run
```
