# Changelog

## 2026-12-31

### Additions and New Features

- Show two optimized NILTC mosaics in the README and document how to
  compare scores and check converted images.
- Add 16 Set I designs to the local NILTC picker after 960 refinement
  rounds per design, preserving existing votes.
- Score visual hierarchy, open space, rhythm, scale contrast and quadrant
  balance during local annealing and final ranking.
- Reward matching connected arcs, domes and circles across the board's
  reflection axes and under half turns.
- Charge two points per single plus one per neighboring single in all
  eight directions. Replace the former isolation and cluster adjustments.
- Allow scan-guided searches to budget refinement rounds separately from
  initial rounds. Set F uses 240 initial and 480 refinement rounds per encoding.
- Reward longer macaroni chains and charge two extra points for isolated
  arcs. Remove first-arc bonuses, reduce the 24599 preference to two points
  and count only connected arcs toward size and distribution rewards.
- Reward continuous curves, new large parts, varied arc sizes and spread
  across quadrants. Penalize dense singles and repetitive facets and arrows.
- Give isolated 1 x 1 tiles a one-point bonus in every local profile,
  reducing their individual cost from three points to two.
- Add the missing return annotation to the hybrid population constructor.
- Increase half-ring and three-quarter bonuses for all sizes.
  Reward complete 8 x 8 and 10 x 10 rings with 30 points in the Bubbles
  profile and 15 points in other profiles.
- Report the final weighted score for optimized CLI layouts, including
  any dot recovery after angled scanning.
- Exchange matching regions between readable layouts of the same encoding
  and anneal both offspring. Sample local savings across archived parents.
  Use eight random streams and eight temperatures for local optimization.
- Refine readable Bubbles layouts with four interleaved temperatures,
  replica exchanges, regional reconstruction and crossover. Keep a Pareto
  frontier for parent selection and adapt move frequencies to improvements.
- Feed both flat decoders into local annealing. Refine the best readable
  layout with chains of edits and save angled scans for final selection.
- Move grouped replacements into annealing. Try whole 4 x 4 rings, circles,
  diagonal pairs and matching corners together. Retain improving group moves
  for scanning and allow placements over originally empty modules.
- Export passing layouts without another round of aesthetic swaps.
- Charge three weighted pieces for each 1 x 1 in local Bubbles optimization.
- Limit each optimized design to six 1 x 4 tiles (2431) across both
  orientations, including final merges and scan recovery.
- Add `--seed` for repeatable searches with different random move sequences.
- Offer the Lime 4 x 4 dome (65138) and 5 x 5 round corner (24599).
  Give each 24599 a three-point bonus and leave its inner opening available.
- Limit POV-Ray to four worker threads per angled scan, and resolve Studio's
  unqualified dome primitives from its high-resolution library.
- Give corners and diagonals first choice of overlapping tiles and gradually
  increase the score cost of repeated 1 x 4 tiles during search and final ranking.
- Start local Bubbles optimization with one round 1 x 1 tile per dark QR
  module, including finder patterns, when the foreground color supports 98138.
  Offer a move to assemble editable finder frames in alternating rounds.
- Score smooth arc joins, isolated singles and unmerged lines and corners
  during local annealing. Add six aesthetic profiles and a configurable
  round count with `--profile` and `--rounds`.
- Add Lime 4 x 4 macaroni (27507), diagonal double arrows (3396) and
  splats (80677) to annealing. Reserve room for the splat extensions.
- Try a matching Lime facet (27263) or an available non-Lime corner
  (14719) when a macaroni swap fails to scan.
- Match each unobstructed L of three singles to its macaroni rotation.
  Keep each macaroni replacement that passes both readers on both views,
  then repeat until no further individual swap passes.

- Try 1 x 4 tiles before overlapping L shapes during local annealing. Keep
  one greedy round and favor random moves early in the other rounds to
  explore alternatives before rebuilding groups of singles.

- Mix random swaps with shape matching throughout local Bubbles annealing.
  Recheck changed squares for L-shaped groups and four single tiles.

- Allow the browser to try removing tiles anywhere in the QR symbol and
  check intermediate layouts with ZXing on both views.

- Allow local annealing and dot recovery across the whole QR symbol, including
  function patterns. Keep the baseplate fixed and verify the result with both readers.

- Merge straight runs of four free 1 x 1 tiles before ranking local Bubbles
  finalists and after restoring dots. Preserve coverage across QR function patterns.

- Allow horizontal and vertical 1 x 4 tiles (2431) in local LEGO Bubbles
  annealing when the selected color supports them.

- Check the flat PNG before rendering the angled view. If angled decoding
  fails, restore 1 x 1 dots on free data studs and recheck both views.

- Let local LEGO Bubbles annealing remove tiles without a predicted error
  limit. Try three singles in exchange for one macaroni and save intermediate
  layouts. Require ZXing and Apple Vision to read both flat and angled views.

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

- Prune fixed QR geometry, error budgets, duplicate scoring cases and repeated
  export combinations. Retain decoding, build consistency and file safety checks.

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
