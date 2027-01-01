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
builds all larger shapes from these dots. Colors without 98138 retain
the standard packed starting layout.

The CLI defaults to six rounds of simulated annealing, then refines the
best layout from each round. Add `--rounds 120 --profile flow` for a longer
search favoring connected curves. A 1 x 1 tile can become a 2 x 2, 3 x 3 or 4 x 4
macaroni (27507 for the largest). The search can combine two diagonal
singles into a double arrow (3396). A splat (80677) reserves extra space
for its side extensions. These moves depend on part availability by color.
Before ranking layouts and after restoring dots, the CLI merges four singles
in a row or column into a 1 x 4 tile (2431) when available in that color.
It skips studs inside curved pieces. This also applies across QR function
patterns because all four studs stay covered.
The search can slide, rotate or resize arcs, build partial rings, rearrange
clusters, or restore groups of dots while changing tiles elsewhere.
The first round tries straight runs of four singles before overlapping
L shapes and squares. It points the macaroni opening toward the empty
corner of an L and tries a round 2 x 2 tile for four singles in a square.
Later rounds start with mostly random swaps so several changes can work
together before the search rebuilds groups. As each round cools, it
increasingly favors merging singles near the changed tiles.
The search can remove tiles freely, even if the QR becomes
unreadable. It keeps candidates in memory for decoding after the search.
The baseplate stays fixed. Local optimization can change any part of the
symbol, including finder, timing and alignment patterns. Choose a color such as Lime that
supports the bubble parts. The CLI counts each 1 x 1 tile as two points and
each other piece as one. The default `balanced` profile adds two points per
single with no orthogonal neighbor, five per unobstructed L of three singles
and eight per run of four singles. It subtracts two points each time two
macaroni ends meet smoothly, even if the curve reverses direction.
Overlapping patterns count separately. These weights guide the search and
never prevent a move.

| Profile | Change from balanced |
| --- | --- |
| `flow` | Subtract five points per smooth join |
| `bubbles` | Double the ring bonuses |
| `minimalist` | Add four per isolated single and subtract one per join |
| `geometric` | Add twelve per unmerged run and subtract two per double arrow |
| `organic` | Subtract three per join and two per splat |

The following ring bonuses apply in addition to the smooth join reward.
Only arcs of the same diameter
with a shared center count together. A single arc earns no bonus.

| Ring | Half | Three quarters | Complete |
| --- | ---: | ---: | ---: |
| 8 x 8 | 2 | 4 | 10 |
| 6 x 6 | 2 | 4 | 10 |
| 4 x 4 | 1 | 2 | 5 |

The CLI tries the lowest score first and breaks ties by fewer actual pieces.
The starting layout with straight runs merged remains a fallback. The parts list reports real
quantities. GitHub Pages scores by piece count alone.

ZXing and Apple Vision must both recover the exact text from a flat PNG at
the chosen box size before the CLI renders an angled LDraw view. If either
reader fails on the angle, the CLI restores missing 1 x 1 tiles on free
studs and checks both views again. It tries one tile first, then two, four
and so on. Once both views pass, the CLI tries replacing each remaining
unobstructed L of three singles with one macaroni. Its opening faces
the missing stud in each of the four orientations. If that fails, the CLI
tries a Lime facet (27263) or a corner (14719) in supported non-Lime colors.
It rechecks both views
after each swap and stops when no further individual swap passes.
WebP exports also have to pass both readers.
The CLI saves the passing render as `.angled.webp` alongside the usual files.
If all layouts fail, it writes nothing. Test the build with your phone, as
lighting and camera angle can affect decoding.

This CLI option requires macOS with Swift, BrickLink Studio 2.0, POV-Ray,
`cwebp` and the sibling renderer at `../LEGO/nilbc-web/devel/render_track_model.py`.
Install `zxing-cpp` with the other packages in `pip_requirements.txt`.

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
