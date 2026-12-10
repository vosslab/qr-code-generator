# Changelog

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
