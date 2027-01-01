# Changelog

## 2026-12-31

### Additions and New Features

- Refine each local LEGO Bubbles finalist with additional part swaps, including
  replacing single tiles with macaroni, shifting arcs, rebuilding clusters and
  changing several regions together. Keep the original finalists for scan checks.

- Count every 1 x 1 tile twice during local LEGO Bubbles refinement. Keep
  the actual quantities in the build files and the browser scoring unchanged.

- Reward complete and partial rings in local LEGO Bubbles annealing and
  finalist selection. Keep GitHub Pages scoring and actual part counts unchanged.

- Add local ZXing preview checks and LEGO build ZIP downloads to GitHub Pages.
  Run six rounds of LEGO Bubbles annealing with **Use fewer pieces**, check
  flat and simulated angled views, and verify optimized PNG and WebP exports.

- Add six rounds of simulated annealing to the LEGO Bubbles CLI with
  `--optimize`. Require ZXing and Apple Vision to read the flat image and
  angled LDraw render before saving the smallest passing finalist.
- Merge diagonal dot pairs into macaroni tiles and fit quarter-round tiles
  against the inner edges of 6 x 6 rings to allow more large bubbles.
- Use tiles for every 1 x 1 piece. Allow 98138 round tiles inside 6 x 6 rings
  and keep the interiors of 4 x 4 rings empty.
- Match hollow 6 x 6 and 4 x 4 rings in filled LEGO Bubbles layouts on the CLI
  and Pages. Count each curved tile in LDraw and the parts list. At correction H,
  track changes by QR codeword so nearby dots can merge into larger bubbles.

- Fill LEGO baseplates by default. Uncheck Fill baseplate or use `--no-fill-baseplate`
  to keep the whole quiet zone on the board.
- Use macaroni corners, round 3 x 3 centers in supported colors and hollow rings
  for Bubbles. Favor larger circles and merge nearby dots at correction H.
- Use deployment revisions in Pages asset URLs to refresh cached worker code and layouts.

- Round the Bubbles finder frames and centers with quarter-round tiles and use
  circular parts throughout the rest of the QR code.

- Add a TypeScript QR designer for local preview and optional GitHub Pages hosting.
  Share Python generation, logo handling, LEGO layouts and build exports with the CLI.
- Default WebP to quality 95 in both interfaces. Use `--lossless` or the Lossless WebP
  checkbox to preserve exact colors.
- Generate Bubbles and Mondrian LEGO QR mosaics with PNG, WebP, or SVG
  previews, LDraw models, and parts lists with BrickLink color IDs.
- Choose the smallest available baseplate that fits and the strongest error
  correction it supports using an offline catalog of real LEGO parts and colors.
- Document the two styles, default palettes, color options, and build files with
  angled renders of both NILTC examples.

### Fixes and Maintenance

- Annotate the browser worker's logo and PNG inputs for the Python typing check.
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

- Check browser LEGO downloads and invalid input with Playwright. Map the `zxingcpp`
  import to its declared `zxing-cpp` distribution in the dependency check.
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
