# LEGO QR styles

## Goal

Add two LEGO QR styles that export a scannable layout and usable build files.
The first real-device acceptance check is scanning the generated QR code with
the iPhone Camera app.

## Execution ledger

| Work | Owner | Status / evidence |
| --- | --- | --- |
| Brick color catalog | Catalog agent | Implemented. Includes the top 32 opaque colors by `num_parts` and supported parts. |
| Baseplate layout | Layout agent | Implemented. Tries a 32-stud plate, then a 48-stud plate, at H, Q, M, and L. |
| SVG preview | SVG agent | Implemented. Uses the same parts and positions as the LDraw export. |
| LDraw and CSV export | Export agent | Implemented. Writes the model and parts list beside the requested image without overwriting. |
| CLI | CLI agent | Implemented. Selects the LEGO style and named foreground and background colors. |
| Automated tests | Test agent | Layout tests and the CLI end-to-end runner passed. |
| Documentation | Docs agent | Complete. Usage covers export files and shows both NILTC renders. |
| Repository checks | Integrator | 910 passed and 1 skipped using a temporary Git index that included both WebP files. The CLI end-to-end check passed. |
| iPhone Camera scan | Human device check | Pending. Scan the generated physical LEGO code with the iPhone Camera app. |

## Render verification

Apple Vision and ZXing both decoded `https://niltc.org` from the two angled
2352-pixel-wide LDraw renders. The light-on-dark Bubbles model uses closed stud
centers on single-round pieces and totals 268 pieces including the baseplate.
The Mondrian model totals 384 pieces including the baseplate. The usage guide
shows reduced-size copies of these renders. An independent integration review
reproduced all four files per style; Apple Vision and ZXing passed on both
styles. [USAGE.md](../../USAGE.md)

The rounded finder prototype using part `25269` also decoded with Apple Vision
and ZXing. Bubbles now rounds both the frame and center of each finder.

## Target behavior

- `lego-bubbles` defaults to Lime pieces on a Bright Green baseplate. This
  inverted palette has not yet been verified with a phone camera.
- `lego-mondrian` defaults to Blue, Red, Yellow, and White. An explicit
  foreground selection requests a two-color Mondrian arrangement.
- Piece and baseplate colors accept case-insensitive Rebrickable names.
- Filled LEGO layouts need a plain surround beyond the board; ASCII payloads omit ECI, and
  non-ASCII text uses UTF-8 with ECI.
- LEGO styles support PNG and WebP previews, but no logo or gradient.
