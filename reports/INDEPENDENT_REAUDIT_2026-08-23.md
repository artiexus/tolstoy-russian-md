# Independent full-corpus re-audit

Audit date: August 23, 2026 (Toronto time)

## Result

The released Markdown corpus was re-audited independently against a fresh
checkout of the Tolstoy Digital TEI repository. All 16,573 Markdown documents
regenerated exactly from the source XML. No body-text omission or reordering,
page-marker mismatch, manifest mismatch, or source-to-output mapping failure
was found.

This re-audit also found a release-integrity defect outside the corpus text:
the hashes recorded for `README.md` and `SOURCE.md` in `SHA256SUMS.txt` had not
been refreshed after those two documents were edited. The checksum list has
been rebuilt. No generated corpus or editorial-comment file required a change.

## Sources and versions

- Markdown repository commit audited:
  `86d6117972ab48e88311941523cbd29fef461d80`
- Upstream TEI repository:
  <https://github.com/tolstoydigital/TEI>
- Upstream TEI commit:
  `91b92a6b6fe77abbf2302e5654c02dc27ecfdb54`
- Upstream commit date: May 26, 2026
- Reading mode: normalized/corrected (`reg`/`corr`) TEI branches

## Full-corpus checks

| Check | Result |
|---|---:|
| TEI source documents | 16,573 |
| Markdown documents | 16,573 |
| Exact regenerations differing from repository | 0 |
| Independent source-token order failures | 0 |
| Independent body-source words checked | 10,703,195 |
| Source note elements inspected | 77,018 |
| Source note words inspected | 1,699,999 |
| Source page breaks | 51,162 |
| Markdown page markers | 51,162 |
| Manifest equal to independently rebuilt manifest | yes |

Category counts also agree exactly: 767 works, 9,087 letters, 4,584 diaries,
100 notes/notebooks, 784 *Azbuka* texts, 444 *Krug chtenija* texts, and 807
scholarly comments.

## Independence of the checks

`tools/verify_against_tei.py` performs two complementary checks.

1. It invokes the repository converter and requires byte-for-text equality
   after normal UTF-8 decoding, which detects any failure of reproducibility.
2. Separately, it walks the TEI itself, chooses normalized or corrected
   readings without using the converter's text-selection function, tokenizes
   the result, and requires every source token to occur in the Markdown in the
   same order. This detects dropped or reordered meaningful body text even if
   converter and output happened to share some unrelated formatting change.

It also counts `<pb>` page breaks against Markdown page comments, reconstructs
the release manifest from TEI metadata, and verifies `SHA256SUMS.txt`.

The source-word total differs slightly from the August 18 report because this
script has its own tokenization and TEI note-exclusion rules. The significant
result is corpus-wide coverage with zero failures, not equivalence between two
auditors' token counts.

## What this does not claim

This is a preservation and reproducibility audit of the Russian Markdown
derivative. It does not declare Markdown equivalent to every TEI feature, and
it is not a linguistic audit of English or other translations made from the
Russian. The TEI remains the authoritative archival source.

## Reproduction

From the repository root, with a checkout whose `texts/` directory is the TEI
source tree:

```bash
python tools/verify_against_tei.py /path/to/TEI/texts . \
  --report reports/independent-reaudit-results.json
```
