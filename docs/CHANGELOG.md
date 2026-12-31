# Changelog

## 2026-12-31

### Additions and New Features

- Generate Bubbles and Mondrian LEGO QR mosaics with PNG, lossless WebP, or SVG
  previews, LDraw models, and parts lists with BrickLink color IDs.
- Choose the smallest available baseplate that fits and the strongest error
  correction it supports using an offline catalog of real LEGO parts and colors.
- Document the two styles, default palettes, color options, and build files with
  angled renders of both NILTC examples.

### Fixes and Maintenance

- Group the LEGO helpers in `response_code_lib/` and keep the CLI at the
  repository root. Resolve the parts catalog from the package location.
- Synchronized shared style guides, tests, and repository support files from the starter template.
- Synchronized shared style guides, tests, and repository support files from the starter template.

### Decisions and Failures

- Use closed stud centers for single-round pieces in light-on-dark Bubbles
  mosaics to keep their module centers bright in angled views.
- Use square finder patterns to save 24 pieces compared with the
  rounded `25269` finder prototype, which also decoded in both readers.

### Developer Tests and Notes

- Add checks for QR module coverage, CLI decoding with ZXing, model and parts
  list agreement, and protection against partial output on rejected requests.
- Verify that Apple Vision and ZXing decode the full-size angled LDraw renders.
  Track the pending iPhone Camera scan in the LEGO QR plan.

## 2026-12-09

### Additions and New Features

- Add a repo-local QR generator with PNG, lossless WebP, and SVG output, solid
  colors, diagonal gradients, five module styles, and center logos.
- Add a README quick start and a scannable, gradient-styled QR code for the
  GitHub repository.
- Support transparent backgrounds in PNG, lossless WebP, and SVG, including
  the space around a center logo.

### Behavior or Interface Changes

- Use the output filename to select the format and protect existing files
  from accidental overwrite.
- Pick the smallest QR version with room for a centered logo when an alignment
  pattern blocks the center of the smallest symbol.

### Developer Tests and Notes

- Add an offline CLI smoke check that decodes exported files with ZXing.
- Record the repo-local CLI blueprint and its verification.
