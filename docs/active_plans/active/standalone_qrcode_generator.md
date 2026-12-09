# Plan: A repo-local QR code CLI

Status: Complete.

## Context

The local legacy script produced styled PNG and SVG QR codes and supported
center logos in PNG. Its output name could expose the payload, and it
overwrote existing destinations after a warning.

## Objectives

- Generate QR codes from the checkout with the existing shell bootstrap.
- Offer solid colors, diagonal gradients, five module styles, and center
  logos in PNG, lossless WebP, and SVG.

## Design philosophy

Keep one root script and one rendering path. Draw the design as SVG, then
rasterize the same design for PNG and WebP. Use an independent decoder to
verify the result.

## Scope

- Encode URLs and UTF-8 text with Segno using error correction H and a
  four-module quiet zone.
- Require an output filename, select the format by its suffix, and protect
  existing destinations.
- Keep shape and gradient effects on data modules, preserve functional
  patterns, and embed local raster logos in all three formats.
- Document the command and verify representative files offline.

## Milestone plan

Each milestone has an observable exit check.

| M | Title | Summary | Goal |
| --- | --- | --- | --- |
| 1 | Plain QR | Add `qr_generate.py` and encode a plain SVG. | Decode the exact input. |
| 2 | File export | Add PNG and lossless WebP via shared SVG rendering. | Decode all formats and preserve an existing destination. |
| 3 | Logos | Place a small centered logo in available data modules. | Scan the three formats and render SVG after removing the source logo. |
| 4 | Color | Add solid colors and a two-stop diagonal gradient. | Confirm the colors appear and a gradient with a logo decodes. |
| 5 | Shapes | Add square, rounded, circle, gapped-square, and gapped-circle. | Decode a representative rounded design and document the legacy style names. |
| 6 | Verify and document | Add one offline smoke runner and update usage and changelog. | Pass the runner, existing pytest suite, and independent agent review. |

After milestones 1 and 2 establish the rendering path, smoke tests and
documentation can proceed alongside styling.

## Execution ledger

| Work | Owner | Evidence |
| --- | --- | --- |
| CLI and runtime requirements | CLI implementer | Root command and all three formats exercised by the smoke runner. Specification review found two issues. The spaced-square alias and oversized raster handling were corrected. |
| Smoke runner and decoder dependency | Verification implementer | Offline ZXing smoke check passed after installing requirements in a fresh scratch environment. |
| Usage, changelog, and plan | Documentation implementer | README and Markdown checks passed, 34 tests. |
| Quality review | Independent reviewer | Decoded 96 PNG variations with zero failures. |
| Integration review | Independent reviewer | Passed the CLI smoke runner in a clean environment and verified the documented workflow. |

## Test and verification strategy

- `source source_me.sh && python3 tests/e2e/e2e_qr_generate.py` passed in a
  fresh scratch environment with the declared requirements installed.
- `source source_me.sh && python3 -m pytest tests/ -q -rs` reported 806 passed
  and one skipped case for package initialization. Including the new
  untracked files in the hygiene tests' in-memory inventory reported 837
  passed and one skipped without staging files.
- Direct Pyflakes, Bandit at medium severity and confidence, and
  `git diff --check` passed.
