# qr-code-generator

The browser designer and Python CLI turn links or text into QR codes for print,
screens, and LEGO builds. Designers can add gradients and logos. Builders get
an editable LDraw model and a parts list for each mosaic.

[Open QR Designer](https://vosslab.github.io/qr-code-generator/) to try it in your browser.

## From pixels to studs

The blue gradient opens [this repository](https://github.com/vosslab/qr-code-generator).
Both Lime mosaics open [NILTC](https://niltc.org). Compare the sweeping arcs
in I08 with the smaller curves in I06. Select any image to see it at full size.

<!-- screenshots:begin (managed by screenshot-docs) -->
<a href="docs/screenshots/repo_qr.webp"><img src="docs/screenshots/repo_qr.webp" width="240" alt="Repository QR code with rounded blue-to-green modules"></a>
<a href="docs/screenshots/niltc_i08.webp"><img src="docs/screenshots/niltc_i08.webp" width="240" alt="NILTC I08 with large Lime arcs sweeping across the lower left"></a>
<a href="docs/screenshots/niltc_i06.webp"><img src="docs/screenshots/niltc_i06.webp" width="240" alt="NILTC I06 with small curves and round tiles on a Green baseplate"></a>
<!-- screenshots:end -->

The browser can check a preview with ZXing. The optional macOS optimizer
checks flat and angled views with both ZXing and Apple Vision and needs
[additional rendering tools](docs/USAGE.md#choose-an-aesthetic-profile-on-macos).

## Quick start

Use Bash with Git and Python 3 available.

```bash
git clone https://github.com/vosslab/qr-code-generator.git
cd qr-code-generator
source source_me.sh && python3 -m venv output/venv
source source_me.sh && output/venv/bin/python3 -m pip install -r pip_requirements.txt
source source_me.sh && output/venv/bin/python3 qr_generate.py \
  -u 'https://github.com/vosslab/qr-code-generator' -o output/repo.png
```

Open `output/repo.png` to see the black-and-white code. If the file already
exists, choose a new output name.

## Style and export

To generate the styled QR code shown above, run this from the repository root.

```bash
source source_me.sh && output/venv/bin/python3 qr_generate.py \
  -u 'https://github.com/vosslab/qr-code-generator' \
  --style rounded --gradient '#14315B' '#24604D' --box-size 8 \
  -o output/repo_styled.png
```

- Choose `.png` or `.webp` for a raster image, or `.svg` for a scalable graphic.
- Pick from five data module styles and use a solid color or a two-color gradient.
- Add a local PNG, JPEG, or WebP as a center logo. SVG exports embed the logo.

## Build a LEGO mosaic

Generate a standard Bubbles layout for the same link as the two optimized examples.

```bash
source source_me.sh && output/venv/bin/python3 qr_generate.py \
  -u https://niltc.org --style lego-bubbles -o output/niltc-bubbles.svg
```

Preview the SVG, open `output/niltc-bubbles.ldr` in an LDraw editor, and use
`output/niltc-bubbles.csv` to count parts. Try `lego-mondrian` with a new
filename for a four-color design. Test the final build with a phone.

## Project documentation

- [Browser designer](docs/USAGE.md#browser-designer) covers preview checks and downloads.
- [CLI usage](docs/USAGE.md) covers output formats, colors, and logo constraints.
- [LEGO layouts](docs/USAGE.md#lego-baseplate-layouts) explains parts and baseplate sizes.
- [Compare optimized layouts](docs/USAGE.md#compare-optimized-layouts) explains weights and scan checks.
- [docs/E2E_TESTS.md](docs/E2E_TESTS.md) explains the end-to-end test workflow.
- [docs/CHANGELOG.md](docs/CHANGELOG.md) records changes to the generator.

## License

The source code is released under the MIT license ([LICENSE.MIT](LICENSE.MIT)).
