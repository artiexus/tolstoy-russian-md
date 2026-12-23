# Deep audit report

Audit date: August 18, 2026 (Toronto time)

## Scope

A second audit was performed after the initial 16,573-file conversion. The
purpose was broader than detecting dropped prose: it also looked for metadata
loss, misplaced notes, Markdown rendering hazards, broken page references, and
TEI structures whose words could survive while their semantics were lost.

## 1. Corpus mapping and release integrity

The archival source tree `texts/` contains exactly 16,573 XML documents. The
release manifest contains exactly 16,573 unique source paths and 16,573 unique
output paths, and the generated tree contains exactly those 16,573 Markdown
documents.

Category totals:

- works: 767
- letters: 9,087
- diaries: 4,584
- notes/notebooks: 100
- azbuka: 784
- krug_chtenija: 444
- scholarly comments: 807

All core XML files parse successfully.

The original ZIP packaging exposed one filename-encoding problem in an early
release ZIP. The audited ZIP is repacked with UTF-8-aware Python `zipfile` and
its member names are verified against the release directory.

## 2. Metadata audit and fixes

All 16,573 YAML front-matter blocks were parsed independently and checked
against source XML metadata.

The second audit found and fixed several real metadata omissions in the first
release:

- all 9,087 letters now receive their volume number; the TEI letter headers
  omit it, so it is inferred from the unambiguous `vNN_...` source filename;
- 1,084 correspondence dates expressed by `notBefore`/`notAfter` are retained
  as intervals instead of disappearing;
- creation dates expressed as ranges or textual dates are retained;
- 189 letters with multiple recipients now preserve every named recipient
  rather than only the first.

Six collected documents declare a primary language other than Russian (French
or English, sometimes alongside Russian/prereform Russian). They are retained
because they belong to the collected corpus; the `language` field exposes this.

## 3. Main-text preservation

An independent auditor selected the normalized/corrected TEI branches directly
from XML, excluded editorial note machinery and page markers, and compared the
remaining source words against the generated Markdown in document order.

Result:

- files checked: 16,573 / 16,573
- source body words checked: 10,721,002
- failed files: 0

This check is independent of the converter's own output logic and catches
missing or reordered meaningful body text.

## 4. Notes and footnotes

The source uses several note encodings, including nested notes and two legacy
marker forms. Nested notes are significant because an inner footnote definition
is generated before its containing outer note.

After accounting for the TEI nesting:

- source notes represented as Markdown footnotes: 59,205
- generated Markdown footnote definitions: 59,205
- generated footnote references: 59,205
- dangling or duplicate footnote IDs: 0
- source footnote words independently checked: 945,529
- footnote-content failures: 0

Direct `noteGrp` editorial notes were audited separately:

- note groups: 9,040
- direct editorial notes: 17,812
- source words in those direct notes: 750,664

There is one source anomaly in
`texts/letters/v69_161_V_I_ObedkovuiI_I_Ponomarevu.xml`: after a complete
Russian editorial-note paragraph, the XML contains a stray literal Latin `s`
outside the paragraph. The entire meaningful Russian note is preserved. The
orphan `s` is not emitted as visible corpus text.

A second source quirk occurs in one notebook: a `<note>` inside a `<figure>` is
represented as figure text rather than as a footnote. Its wording remains in
the Markdown.

## 5. Page references

- source `<pb>` elements: 51,162
- Markdown page comments: 51,162
- bare page markers lacking volume after the audit fixes: 0

Every retained marker therefore has the form `<!-- vol. N, p. N -->` (or the
source page label equivalent).

## 6. Structural/semantic audit

The corpus-wide TEI vocabulary was inventoried before conversion. Special
checks covered tables, verse, block quotations, manuscript additions and
deletions, gaps, unclear readings, nested choices, and legacy HTML-like tags.

A real semantic defect was found in
`works/v90_153_160_Kazaki_Varianty.xml`: four `<del>` elements occur as
block-level structures. The first converter preserved their words but lost the
fact that the paragraphs were deleted. The converter now handles standalone
`<del>` blocks explicitly, and those four paragraphs are rendered as deleted
text.

All 1,879 generated `<ins>` wrappers are balanced. Generated `<ins>`, `<sup>`,
`<sub>` and `<u>` tags were checked for balanced opening/closing tags.

The source contains 1,867 table elements. The only structurally odd table case
is source-side: one XML file contains an empty `<table/>` followed by a sibling
`<row>` outside it. The row text is preserved even though the source does not
actually place it inside the table.

Verse lineation was checked independently. An apparent one-line discrepancy
was traced to a page-break comment occupying its own line inside a poem rather
than to a lost or added verse line.

## 7. Markdown rendering hazards

The source contains characters that are harmless in XML but active syntax in
Markdown or HTML. The audit found and fixed several cases:

- literal source `<VIII>`-style manuscript text could be swallowed as an HTML
  tag; source `<`, `>` and `&` are now HTML-escaped;
- literal source `-->` could prematurely close an HTML comment; escaping source
  angle characters prevents this;
- 9,702 source asterisks are editorial/manuscript symbols and are escaped to
  prevent accidental emphasis or lists;
- 321 source underscores, often long manuscript divider runs, are escaped to
  prevent accidental emphasis or horizontal rules;
- six literal source `#` signs are escaped so they cannot become headings;
- source backticks are escaped;
- source backslashes are preserved safely.

No unexpected raw source-authored HTML tags remain in the generated Markdown.
No NUL characters or Unicode replacement characters were found.

## 8. Markdown parser pass

The release was parsed in four chunks with `markdown-it-py` in CommonMark mode.
All 16,573 Markdown documents parsed without exceptions. Structural wrapper
balance was checked during the same pass.

Chunking was deliberate so that a long audit job could not erase all progress
if one execution hit its time limit.

## 9. What this audit does not claim

Markdown is intentionally less expressive than TEI. It does not reproduce
every typographic measurement, manuscript coordinate, CSS class, or scholarly
encoding distinction present in the XML. The TEI remains authoritative for
those purposes.

The claim of this release is narrower and useful: Tolstoy's readable text,
normalized/corrected readings, bibliographic traceability, page locations,
notes, and the major textual structures survive in a simple reproducible form,
with the conversion failures found by this audit repaired or explicitly
documented.
