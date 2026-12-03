# Manuscript publications on GitHub

A `publication-YYYY-MM-DD` tag identifies a dated manuscript and tooling edition
at a specific repository commit. The date comes from
[`edition.json`](../manuscript/output/manuscript/edition.json).
For example, `publication-2026-12-03` identifies the December 3, 2026 edition.

Vocabulary versions and dates are recorded in [`releases.json`](../../releases.json).
The [2023 GitHub release](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/releases/tag/2023)
and the [v5 DOI](https://doi.org/10.5281/zenodo.7972289) identify the May 25, 2023
content release. Use the [content release workflow](workflow.md) for changes to
that release line.

## Download and verify

Open [GitHub Releases](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/releases)
and select the `publication-` tag for the edition you want. Download the PDF,
standalone HTML, DOCX, EPUB, or SVG cover. Download all the named assets and
`SHA256SUMS` into the same directory to verify the release downloads.

```bash
sha256sum -c SHA256SUMS
```

On macOS, use `shasum -a 256 -c SHA256SUMS` in the download directory.

The uploaded manuscript manifest records the editions and their digests. The
tagged source ZIP and tarball contain the complete set of recorded inputs,
generated artifacts, and per-format receipts. From that checkout, follow
the [local setup](../development/build-and-validation.md#local-setup) and run
`./run.sh ontology manuscript` to verify the source release and manuscript
provenance against the stored edition date.

Cite the publication tag or commit when referring to a manuscript edition.
For the vocabulary, use the content version and DOI in [`CITATION.cff`](../../CITATION.cff).

## Prepare a publication release

1. Use the [render workflow](../manuscript/README.md#rendering-from-a-disposable-checkout)
   and [publication checks](../manuscript/README.md#review-a-rendered-edition) for
   the edition you are publishing.
2. Tag the validated commit containing the source, generated artifacts, manifest,
   and receipts. Use `publication-YYYY-MM-DD` with the edition date.
3. Upload the four rendered editions, `cover.svg`, the manuscript artifact
   manifest, and a `SHA256SUMS` file with the exact uploaded filenames. Include
   the edition date, vocabulary version, and the changes in the release notes.
4. Publish the release for that tag with the `Latest` option disabled
   (`--latest=false` with the GitHub CLI). Vocabulary releases use their
   existing content version and release history.
