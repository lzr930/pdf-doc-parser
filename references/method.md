# Method notes

## 1. Extraction ladder

`extract.py` tries PyMuPDF, pdfplumber, pypdf and the `pdftotext` binary in that
order and stops at the first backend that returns pages with text. PyMuPDF is
the only backend that yields font size, bold/italic and sup/sub flags, so the
layout stages prefer it. `clean_text` expands ligatures (ﬁ, ﬂ, ﬀ), removes soft
hyphens and NBSP, and normalizes CJK spacing.

If a page has fewer than 40 characters, it is marked `is_scanned`; when an OCR
engine is available the page is rendered at 300 dpi and re-read. OCR line boxes
are converted back to PDF points (`72 / dpi`).

## 2. Page furniture

A margin line (top 8.5% or bottom 8.5% of the page) is furniture only when its
normalized string (digits replaced by `#`) recurs on at least
`max(2, ceil(0.35 * pages))` pages. One-off margin lines are kept as content and
can be flagged later. This avoids deleting a title or a first-page footnote that
merely sits high on the page.

## 3. Columns and reading order

Two independent paths:

- **Born-digital pages.** Candidate gutters are vertical strips crossed by few
  narrow lines. Adjacent minima closer than `max(10, 0.045 * area_width)` are
  fused, because a ragged column edge otherwise produces two minima a few points
  apart. A line is spanning when it is wider than 72% of the text area, or wider
  than 42% and crosses a gutter. Spanning lines split the page into horizontal
  bands; inside a band, blocks are ordered by column then by y.
- **OCR pages.** OCR boxes are narrower than the column, so width voting
  over-segments. Left edges are clustered instead; a candidate start inside the
  horizontal extent of an already accepted column is rejected. Bands are the
  spans between accepted starts.

## 4. Paragraph grouping

Within a column, a new paragraph starts when any of these holds:

- baseline gap > 1.55 × font size;
- font size changes by more than `max(0.9, 0.10 * body)`;
- the line introduces an affiliation or e-mail and the previous line does not;
- first-line indent > 0.9 × font size (born-digital columns only);
- previous line ends with sentence punctuation and the gap is > 1.45 × font size
  with a capital/digit start.

A short bibliographic tail (lowercase start, or a bare page range) directly
under a full-width line is joined back to the reference instead of starting a
new block. Dehyphenation joins `inter-` + `national`, and CJK lines are joined
without an inserted space.

## 5. Tables

PyMuPDF `find_tables(strategy="lines_strict")` is tried before `"lines"`. The
grid rows may contain `None` for slots covered by a merged cell and repeat the
same bbox for the merged cell itself. Grid lines are inferred by clustering all
cell edges; `colspan`/`rowspan` are the number of grid slots a cell covers. This
is more reliable than comparing adjacent bboxes, because the covered slots are
`None`, not duplicates.

Header rows: two when the first row has missing cells and the second is
complete (a spanning group header above column names); otherwise one when the
first row has no digits; otherwise zero.

A table covering more than 85% of the page is rejected as a page frame. Table
boxes from a cropped MediaBox are shifted onto the visible page before use.

## 6. Figures and formulas

Raster images smaller than 1.5% of the page are ignored. Vector drawings are
clustered with a 12 pt tolerance; clusters below 3.5% of the page or 60 pt high
are ignored. A cluster overlapping a table is skipped. Each figure is cropped to
PNG at 170 dpi.

A display formula is a short line with a high ratio of math characters, an
operator, and either centering or an equation number. Sub/superscript spans are
rebuilt as `^{...}` / `_{...}`; Greek letters and common operators are mapped to
LaTeX, with a confidence score and the original text retained.

## 7. QA

Questions come from `case.json` (`questions`, `qa`, `qas`) or numbered question
lines in `task.md`. BM25 ranks block and table-row passages. The answer is the
best sentence or table cell, returned with page and bbox. Numeric questions
prefer the number in the sentence; table questions locate the table by number,
then the row by label overlap, then the column by header overlap (tie broken by
which header word appears first in the question). If the score is below the
floor the answer is `null` with `needs_review=true`.
