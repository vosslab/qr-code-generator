# Generate QR codes

Run these commands from the repository root. Install the dependencies once.

```bash
source source_me.sh && python3 -m pip install -r pip_requirements.txt
```

Create a black-and-white QR code for a URL.

```bash
source source_me.sh && python3 qr_generate.py -u 'https://example.org/show' -o show.png
```

For branding, combine a diagonal gradient with a logo you supply.

```bash
source source_me.sh && python3 qr_generate.py -u 'https://example.org/show' \
  --gradient '#14315B' '#24604D' --style rounded --logo mark.png -o show.svg
```

## Output and styling

- `-u` or `--url` accepts a URL or any nonempty UTF-8 text. Quote the value to
  preserve whitespace and shell punctuation.
- `-o` or `--output` requires a filename ending in `.png`, `.webp`, or `.svg`.
  WebP defaults to quality 95. Add `--lossless` for exact WebP colors.
  Choose a new name when the destination already exists.
- `--foreground` changes the solid module color. `--gradient START END` sets
  two colors from upper left to lower right. Use either with `--background`
  and quote hex colors as `'#RRGGBB'`. Use dark module colors on a light
  background for scanning.
- `--background transparent` lets the surface below show through the code,
  including the quiet zone and the space around a center logo. Place dark
  codes on a light, even surface and check that they scan in place.
- `--style` accepts `square`, `rounded`, `circle`, `gapped-square`, and
  `gapped-circle`. Use `circle` for legacy `large-circle`. `spaced-square`
  is an alias for `gapped-square`.
- `--logo` takes a local PNG, JPEG, or WebP image. SVG embeds the logo so the
  file can travel on its own. If the smallest symbol has an alignment pattern
  in the center, the generator picks the smallest larger symbol that gives
  the logo room and keeps the alignment pattern clear.
- `--box-size` sets pixels per module for PNG and WebP. The default is 16.
  Use SVG for images larger than 8192 pixels per side. Standard styles use a
  four-module quiet zone and error correction level H.

## LEGO baseplate layouts

Generate a Lime-on-Bright-Green Bubbles mosaic and a four-color Mondrian mosaic
for the NILTC website.

```bash
mkdir -p output
source source_me.sh && python3 qr_generate.py \
  -u https://niltc.org --style lego-bubbles -o output/niltc-bubbles.svg
source source_me.sh && python3 qr_generate.py \
  -u https://niltc.org --style lego-mondrian -o output/niltc-mondrian.svg
```

Each command writes the requested image and matching LDraw (`.ldr`) and parts
list (`.csv`) files with the same stem. The parts list includes the baseplate,
part numbers, descriptions, color names, quantities, and BrickLink color IDs.
Use an unused stem to protect existing files. Choose `.png` or `.webp` instead
of `.svg` for a raster preview. For LEGO raster previews, `--box-size` sets
pixels per stud.

### Bubbles

`lego-bubbles` favors circular pieces outside the three rounded finder patterns.
The 241-piece NILTC example has four 6 x 6 rings made from 16 tiles (79393)
and 22 small rings (15535). It uses 20 macaroni tiles (27925) to cover pairs
of diagonal dots and 12 more for the finder corners.

The 4 x 4 rings stay empty. Inside 6 x 6 rings, round tiles (98138) can sit
on the four central studs. Up to three quarter tiles (25269) can follow the
inner curve. All 1 x 1 pieces are tiles. Single dots use round tile 98138
or square tile 3070b when the round tile is unavailable.

Where available, one round 3 x 3 tile (67095) forms each finder center. Lime uses
quarter-round corners and flat tiles instead. Use `--background Green` for classic Green.

Filled Bubbles searches the eight QR masks for ring outlines, favoring more
6 x 6 rings and fewer single dots. Ring sizes depend on the payload and part colors.
At correction H the design can add or omit dots within a limited number of QR
codewords. This leaves less tolerance for glare and viewing angles. Test the
preview with your phone before building.

![Angled LDraw render of Lime Bubbles pieces on a Bright Green baseplate](screenshots/lego_bubbles.webp)

### Choose an aesthetic profile on macOS

```bash
source source_me.sh && python3 qr_generate.py -u https://niltc.org \
  --style lego-bubbles -B Green --optimize -o output/optimized.png
```

With `--optimize`, the CLI starts with one round 1 x 1 tile (98138) on
every dark QR module, including the three finder patterns. The optimizer
builds all larger shapes from these dots. Every other round tries merging
the finder dots into frames as the first move. Later moves can still
change or remove those pieces. Colors without 98138 retain
the standard packed starting layout.

The CLI defaults to eight initial rounds and eight refinement rounds shared
across eight independent random streams. Add `--rounds 120 --profile flow` for a longer
search favoring connected curves. Change `--seed` from its default of zero to
explore another sequence of moves for the same QR encoding.
A 1 x 1 tile can become a 2 x 2, 3 x 3 or 4 x 4
macaroni (27507 for the largest). The search can combine two diagonal
singles into a double arrow (3396). A splat (80677) reserves extra space
for its side extensions. These moves depend on part availability by color.
Lime also supports the 4 x 4 dome with a center hole (65138) and the
two-stud-wide 5 x 5 round corner (24599). Each 24599 earns two bonus
points. Four form a 10 x 10 ring, with room for parts inside the opening.
Annealing and dot recovery can merge four singles in a row or column into
a 1 x 4 tile (2431) when available in that color.
Each optimized design has a shared stock of six 2431 tiles for both
orientations. After all six are used, additional runs can remain as dots.
It skips studs inside curved pieces. This also applies across QR function
patterns because all four studs stay covered.
The search can slide, rotate or resize arcs, build partial rings, rearrange
clusters, or restore groups of dots while changing tiles elsewhere.
Group moves pack multiple disjoint 2 x 2 circles, diagonal pairs and
corners together. The search also trades smaller parts for a complete
4 x 4 ring in one move. The macaroni opening faces the empty corner of
an L. Other rounds try a Lime facet (27263) or a corner (14719) in
supported non-Lime colors. Placement can extend over empty modules.
The search tries chains of edits, including deletions, before checking
the best result of each chain with ZXing and Apple Vision. Intermediate
states can be unreadable. A failed scan leaves the current replica unchanged.
Each worker alternates between eight replicas and attempts exchanges between
neighboring temperatures. Hot replicas can accept larger setbacks.

The search keeps readable layouts that offer trade-offs in weighted score,
piece count, singles, complete rings, large pieces and part variety.
It can transplant a region from one of these layouts or rebuild around a
new part, then merge local singles before testing the whole change.
Methods that improve their replica get more attempts. Every method remains
eligible. The search remembers previously checked layouts to avoid repeat scans.

Every four refinement rounds the optimizer tries a reciprocal crossover
within the same QR encoding. It samples regions from readable parents,
including layouts with poor overall scores. Most exchanges favor weighted
piece savings in either direction. Others use a random region. Shapes include
8 x 8 blocks, other rectangles, straight cuts, quadrants, disks and pairs
of blocks. Each child receives whole pieces and restores exposed boundary
studs with original dots. Both children get further annealing before scanning.
The baseplate stays fixed. Local optimization can change any part of the
symbol, including finder, timing and alignment patterns. Choose a color such as Lime that
supports the bubble parts. The CLI charges two points per 1 x 1 tile plus
one for each other 1 x 1 in its eight neighboring studs, including diagonals.
An isolated single costs two, a neighboring pair costs six and four singles
in a 2 x 2 square cost twenty. Larger parts start at one point and do not
add to the neighbor count.
The default `balanced` profile adds five per unobstructed L of three singles
and one per run of four singles. It subtracts two points each time two
macaroni ends meet smoothly, even if the curve reverses direction.
Overlapping patterns count separately. These weights guide the search and
never prevent a move. The first two 1 x 4 tiles cost one point each.
The next pair costs two points each and the last pair costs three each.

All profiles charge two extra points for a macaroni with neither end
connected. A connected path of two, three, four, five or at least six arcs
earns 4, 9, 16, 25 or 36 points respectively. Closed paths also earn
their ring bonus. Using at least three sizes of connected arcs across
the board earns another 10 points. The first dome (65138) earns eight
points. Each additional quadrant containing the center of a dome or
a connected arc of size 3 x 3 or larger earns two points.

Matching pieces reflected across the board horizontally, vertically or
diagonally, or related by a half turn, earn a distance bonus. Their centers
must be separated by at least a quarter of the board width in either axis.
A pair of round 2 x 2 tiles earns two points. A pair of domes or matching
connected macaroni arcs earns four. Arc orientations must match the
transformation. A pair earns its bonus once even if several axes match.

All profiles also subtract five composition bonuses. Round 2 x 2 tiles,
domes and complete macaroni rings count as circles. A focal circle is a
dome or a complete ring. Its border is the one-stud strip around its
bounding square, clipped to the board. Overlapping borders count once.

| Bonus | Points earned |
| --- | --- |
| Visual hierarchy | Diameter of the largest focal circle when a small circle or isolated single is present |
| Negative space | Up to eight, proportional to the fraction of border studs with empty centers |
| Rhythm | Two per evenly spaced triple of equal circles in a row, column or diagonal, up to ten |
| Scale contrast | Two per isolated single or small circle touching a border, up to eight |
| Balance | Eight times the ratio of smallest to largest quadrant total, using circle diameters |

Fractional points round down. A board without circles earns no balance bonus.
These measurements affect ranking only. Decoding still requires both readers.

For facets and double arrows separately, every 32 pairs of the same part
anywhere on the board add one point. Matching orientations placed directly
side by side or stacked edge to edge add one point per pair.
These adjustments are soft preferences. Earlier scores use different weights.

| Profile | Change from balanced |
| --- | --- |
| `flow` | Subtract five points per smooth join |
| `bubbles` | Double the ring bonuses |
| `minimalist` | Subtract one per join |
| `geometric` | Add two per unmerged run and subtract two per double arrow |
| `organic` | Subtract three per join and two per splat |

The following ring bonuses apply in addition to the smooth join reward.
Only arcs of the same diameter
with a shared center count together. A single arc earns no bonus.

| Ring | Half | Three quarters | Complete |
| --- | ---: | ---: | ---: |
| 10 x 10 | 4 | 8 | 15 |
| 8 x 8 | 4 | 8 | 15 |
| 6 x 6 | 3 | 6 | 10 |
| 4 x 4 | 2 | 3 | 5 |

The CLI tries the lowest score first and breaks ties by fewer actual pieces.
It prints the final weighted score after scan recovery, including one point
for the baseplate. Compare scores using the same profile.
The starting layout remains a fallback. The parts list reports real
quantities. GitHub Pages scores by piece count alone.

POV-Ray uses four worker threads per angled render. ZXing and Apple Vision
must both recover the exact text from a flat PNG at
the chosen box size before the CLI renders an angled LDraw view. If either
reader fails on the angle, the CLI restores missing 1 x 1 tiles on free
studs and checks both views again. It tries one tile first, then two, four
and so on. Once both views pass, the CLI exports the layout as checked.
WebP exports also have to pass both readers.
The CLI saves the passing render as `.angled.webp` alongside the usual files.
If all layouts fail, it writes nothing. Test the build with your phone, as
lighting and camera angle can affect decoding.

This CLI option requires macOS with Swift, BrickLink Studio 2.0, POV-Ray,
`cwebp` and the sibling renderer at `../LEGO/nilbc-web/devel/render_track_model.py`.
Install `zxing-cpp` with the other packages in `pip_requirements.txt`.

### Compare optimized layouts

For a repeatable comparison, hold the payload, colors, profile, box size and
round count fixed. Run the optimization command above with different
`--seed` values and a fresh output name each time. Lower scores are better.
Use the CSV for shopping. A score includes bonuses and penalties, so two
designs with the same part count can score differently.

The [README gallery](../README.md#from-pixels-to-studs) shows two results from
the 16-design NILTC Set I experiment. I08 scored 296 under `flow` and I06
scored 314 under `organic`. They use different weights, so compare them by
eye or rescore both with one profile. Under `balanced`, I08 scores 320
and I06 scores 326.
The batch varied QR encodings and used 240 initial and 960 refinement rounds.
The CLI uses the same `--rounds` value for both phases.

Check the exact image you plan to distribute. In this batch, I14 passed both
readers as a PNG but failed the two-reader check after conversion to WebP
at quality 90. Using `cwebp -q 90 -sharp_yuv I14.png -o niltc_i14.webp`
preserved enough detail for both readers in this case. Keep the original
PNG if a conversion fails.

<!-- screenshots:begin (managed by screenshot-docs) -->
![NILTC I14 with Lime circles and a diagonal chain of curves after sharp YUV conversion](screenshots/niltc_i14.webp)
<!-- screenshots:end -->

### Mondrian

`lego-mondrian` uses Blue, Red, Yellow, and White tiles on a White baseplate.
The example has 384 pieces including the 32-stud baseplate. Set `--foreground`
to select a single foreground color and use the baseplate color for the other
tiles.

![Angled LDraw render of a Mondrian mosaic in Blue, Red, Yellow, and White](screenshots/lego_mondrian.webp)

### Choose colors and size

For both LEGO styles, `--foreground` and `--background` accept case-insensitive
Rebrickable color names. Choose a background with an available baseplate and
colors with enough matching pieces to fill the design. Choose colors with a
clear difference in brightness and test the finished mosaic with your phone
camera in its display lighting. See the bundled color and part availability
data. [data/lego_catalog.json](../data/lego_catalog.json)

Both LEGO styles fill the baseplate by default, using 29 x 29 modules on 32 studs
or 45 x 45 on 48. Leave three additional studs of plain, matching background
around the board. Uncheck **Fill baseplate** or use `--no-fill-baseplate` to keep
the entire four-module border on the board.

The generator tries an available 32-stud
baseplate first, followed by a 48-stud baseplate. It tries error correction
levels H, Q, M, and L in that order for each size. It encodes non-ASCII text
with UTF-8 ECI and omits ECI for ASCII. Use a standard style for a center logo
or gradient.

## Browser designer

The optional TypeScript page runs the same Python generator locally in a Web Worker.
The first load fetches the Python runtime. Your text and logo stay in the browser.
Select a style, edit the colors, and download the preview as PNG, SVG, or WebP.
Open **Use the Python CLI** to copy a Bash command for your settings.

- **Check preview with ZXing** compares the decoded text with your input.
  Standard styles are checked on white. LEGO designs also get an angled check
  using a rotated, foreshortened copy of the artwork. The reader loads from
  the same site on demand.
- **Use fewer pieces** runs six rounds of LEGO Bubbles annealing in the worker.
  It can remove tiles anywhere in the symbol. Pages checks finalists in
  order of increasing piece count, including the original layout. It selects
  the first that passes both views and shows the savings. It also checks the
  final PNG or WebP before downloading. If a small image fails, increase the
  pixels per stud or choose SVG.
- **Build ZIP with angled view** downloads the LEGO artwork as SVG, the
  simulated angle as PNG, the editable LDraw model and the parts CSV. The
  model and CSV are also available separately.

Both interfaces skip predicted error counts during annealing. The macOS CLI rewards rings.
It checks both views with Apple Vision and ZXing using an actual LDraw render
for the angled view. Test your physical build with a phone.

To preview the page locally with Node.js installed, run the following from the repo root.

```bash
npm ci
./devel/run_web_server.sh
```

The Pages build downloads Segno and the Pillow wheel for Pyodide. The production files
are in `dist/`. Run `./devel/check_codebase.sh` and `./devel/run_playwright_tests.sh --build`
for local verification. See [GitHub Pages style](GITHUB_PAGES_STYLE.md) for activation.

## Check the CLI

The smoke runner uses ZXing to decode generated files and compares the decoded
text with the original input.

```bash
source source_me.sh && python3 -m pip install -r pip_requirements.txt -r pip_requirements-dev.txt
source source_me.sh && python3 tests/e2e/e2e_qr_generate.py
```
