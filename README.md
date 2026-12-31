# qr-code-generator

Create QR codes from the command line for signs, handouts, and websites. Turn a link
or text into a PNG, lossless WebP, or SVG with custom colors, diagonal gradients,
and optional center logos. Build LEGO QR mosaics with baseplate layouts, editable
LDraw models, and parts lists.

## Scan a generated QR code

The blue-to-green QR code below uses rounded data modules. Scan it to open the
[GitHub repository](https://github.com/vosslab/qr-code-generator).

<!-- screenshots:begin (managed by screenshot-docs) -->
![Rounded blue-to-green QR code for the GitHub repository](docs/screenshots/repo_qr.webp)
<!-- screenshots:end -->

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

## Project documentation

- [docs/USAGE.md](docs/USAGE.md) covers all CLI options, output formats, and logo constraints.
- [docs/E2E_TESTS.md](docs/E2E_TESTS.md) explains the end-to-end test workflow.
- [docs/CHANGELOG.md](docs/CHANGELOG.md) records changes to the generator.

## License

The source code is released under the MIT license ([LICENSE.MIT](LICENSE.MIT)).
