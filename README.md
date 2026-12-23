# Tolstoy Russian Markdown

An LLM-friendly Markdown derivative of the [Tolstoy Digital TEI/XML corpus](https://github.com/tolstoydigital/TEI) of
Leo Tolstoy's 90-volume collected works.

**Release status:** deeply audited August 18, 2026; independently re-audited
against the current upstream TEI checkout on August 23, 2026.

The TEI/XML remains the authoritative archival source. These Markdown files are
a reproducible access layer designed for translation, search, quotation,
full-text analysis, and use with language models.

## Contents

| Category | Markdown files |
|---|---:|
| Works | 767 |
| Letters | 9,087 |
| Diaries | 4,584 |
| Notebooks / notes | 100 |
| Azbuka texts | 784 |
| Krug chtenija texts | 444 |
| Scholarly commentary | 807 |
| **Total** | **16,573** |

Tolstoy's texts live under `corpus/`. Modern scholarly commentary is kept
separate under `editorial/comments/` so it cannot easily be mistaken for
Tolstoy's own writing.

## Design

Each generated file has YAML front matter linking it back to the exact TEI
source. Page boundaries from the 90-volume edition are retained as invisible
HTML comments, for example:

```md
<!-- vol. 23, p. 17 -->
```

Editorial and translation notes become Markdown footnotes. Verse lineation,
headings, tables, additions and deletions are retained in a simplified
Markdown representation. Source-authored characters that Markdown or HTML
could reinterpret (`<`, `>`, `*`, backticks, long underscore runs, and `#`)
are escaped while preserving their visible appearance.

The default corpus uses the TEI's normalized Russian reading. The converter can
also generate prereform readings or a dual mode retaining both readings.

## Reproducibility

`tools/tei_to_md.py` converts a TEI file to Markdown.

`tools/build_from_zip.py` rebuilds the corpus from a Tolstoy Digital TEI ZIP.

`tools/verify_against_tei.py` independently regenerates every document, checks
source-token order and page markers, rebuilds the manifest in memory, and
verifies the release checksums.

Generated Markdown should not be hand-edited. Fix conversion rules and
regenerate instead.

## Audit

This release received a second, independent audit after the first bulk
conversion. Among other checks:

- all 16,573 source documents map one-to-one to 16,573 Markdown documents;
- every YAML front-matter block parses and the audited metadata agrees with the
  source XML;
- all 51,162 source page breaks are retained;
- all 59,205 generated footnotes have matching definitions and references;
- an independent source-to-Markdown word-order audit checked 10,721,002 main
  body source words across all 16,573 files with zero failures;
- 59,205 source footnotes, containing 945,529 source words, were independently
  checked against their Markdown definitions;
- 17,812 direct editorial notes (750,664 source words) were checked separately;
- all files were parsed in chunks with a CommonMark parser without errors;
- tables, verse, comments, HTML wrappers, replacement characters and other
  structural failure modes were checked separately.

See `reports/DEEP_AUDIT.md` for details and the small number of source quirks
found during the audit.

See `reports/INDEPENDENT_REAUDIT_2026-08-23.md` for the later full-corpus
re-audit against upstream TEI commit
`91b92a6b6fe77abbf2302e5654c02dc27ecfdb54`.


## AI assistance

The Markdown conversion workflow and deep audit were developed with substantial
assistance from **ChatGPT (GPT-5.6 Sol, OpenAI)** under human direction and
review. The generated Markdown is a derivative access layer; the Tolstoy Digital
TEI/XML corpus remains the authoritative archival source.

## License and attribution

The TEI headers state that the texts and metatextual markup are available under
Creative Commons Attribution-ShareAlike (CC BY-SA). Preserve attribution and
share-alike requirements when redistributing derivatives.

Source project: [tolstoydigital/TEI](https://github.com/tolstoydigital/TEI) (Tolstoy Digital).

See `SOURCE.md` for the exact audited source archive hash.
