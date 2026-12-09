# Changelog

## 2026-12-09

### Additions and New Features

- Add a repo-local QR generator with PNG, lossless WebP, and SVG output, solid
  colors, diagonal gradients, five module styles, and center logos.
- Add a README quick start and a scannable, gradient-styled QR code for the
  GitHub repository.

### Behavior or Interface Changes

- Use the output filename to select the format and protect existing files
  from accidental overwrite.

### Developer Tests and Notes

- Add an offline CLI smoke check that decodes exported files with ZXing.
- Record the repo-local CLI blueprint and its verification.
