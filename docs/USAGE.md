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
  WebP is lossless. Choose a new name when the destination already exists.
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
  Use SVG for images larger than 8192 pixels per side. Each format uses a
  four-module quiet zone and error correction level H.

## Check the CLI

The smoke runner uses ZXing to decode generated files and compares the decoded
text with the original input.

```bash
source source_me.sh && python3 -m pip install -r pip_requirements.txt -r pip_requirements-dev.txt
source source_me.sh && python3 tests/e2e/e2e_qr_generate.py
```
