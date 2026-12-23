# Source record

This release was generated from the user-supplied archive `TEI-master.zip`, a
copy of the Tolstoy Digital TEI repository with audio and image assets removed
to reduce upload size. The conversion uses the archival XML under
`TEI-master/texts/`; audio and images are not needed for this text corpus.

- Upstream project: [tolstoydigital/TEI](https://github.com/tolstoydigital/TEI)
- Independent re-audit checkout: upstream commit
  `91b92a6b6fe77abbf2302e5654c02dc27ecfdb54` (audited 2026-08-23)
- Source archive SHA-256:
  `9262b562d88c3ab155bc18d31cd568562ab49bef8fef0cb9507e8c2ca8b30700`
- Core TEI documents under `texts/`: 16,573
- Malformed core XML documents found: 0
- Conversion mode: normalized TEI reading (`reg`), with corrected reading
  preferred over `sic` when present and nonempty
- License declared in TEI headers: CC BY-SA

The repository also contains a `texts_front/` tree intended for frontend use.
It was not used as the corpus master because `texts/` contains the richer
archival TEI structures.

The original release remains tied to the archived source hash above. The later
commit identifier records the live upstream checkout used to confirm that the
16,573 generated documents still regenerate exactly; it does not replace the
release archive as the provenance record.
