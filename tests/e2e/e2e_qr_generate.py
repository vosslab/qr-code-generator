"""Smoke-test actual QR files produced by the repo-local CLI."""

# Standard Library
import io
import csv
import sys
import pathlib
import tempfile
import subprocess
import collections
import xml.etree.ElementTree

# PIP3 modules
import PIL.Image
import resvg_py
import zxingcpp


CLI = pathlib.Path(__file__).resolve().parents[2] / 'qr_generate.py'
SVG = '{http://www.w3.org/2000/svg}'


#============================================
def run_cli(payload: str, output: pathlib.Path, *options: str) -> subprocess.CompletedProcess[str]:
	"""Generate an output using the public command."""
	command = [sys.executable, str(CLI), '-u', payload, '-o', str(output), *options]
	return subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)


#============================================
def load_image(output: pathlib.Path) -> PIL.Image.Image:
	"""Read an output and rasterize SVG for the independent decoder."""
	if output.suffix.lower() == '.svg':
		raster = resvg_py.svg_to_bytes(svg_string=output.read_text(), width=512)
		with PIL.Image.open(io.BytesIO(raster)) as image:
			return image.convert('RGBA')
	with PIL.Image.open(output) as image:
		assert image.format == output.suffix[1:].upper(), f'{output.name}: wrong image format'
		return image.convert('RGBA')


#============================================
def verify_payload(output: pathlib.Path, payload: str) -> PIL.Image.Image:
	"""Verify the file decodes to the exact text and return the rendered image."""
	source = load_image(output)
	image = PIL.Image.new('RGB', source.size, '#EEF3FA')
	image.paste(source, mask=source.getchannel('A'))
	code = zxingcpp.read_barcode(image, formats=zxingcpp.BarcodeFormat.QRCode)
	assert code is not None, f'{output.name}: ZXing could not decode QR code'
	assert code.text == payload, f'{output.name}: decoded {code.text!r}, expected {payload!r}'
	return image


#============================================
def check_exports(directory: pathlib.Path) -> None:
	"""Decode representative exports and check embedded artwork and transparency."""
	payload = '  Caf\u00e9 \u03bb  '
	logo_pixel = (214, 34, 102)
	logo = directory / 'mark.png'
	PIL.Image.new('RGB', (30, 18), logo_pixel).save(logo)
	styled_options = ('--gradient', '#14315B', '#24604D', '--background', '#F4F5F6', '--logo', str(logo))
	plain = directory / "plain.png"
	result = run_cli(payload, plain)
	assert result.returncode == 0, result.stderr
	verify_payload(plain, payload)

	styled = directory / "styled.svg"
	result = run_cli(payload, styled, "--style", "rounded", *styled_options)
	assert result.returncode == 0, result.stderr
	logo.rename(directory / "moved.png")
	image = verify_payload(styled, payload)
	assert image.getpixel((image.width // 2, image.height // 2)) == logo_pixel, "Logo missing after move"
	# This file was generated from fixed inputs in our private temporary directory.
	svg = xml.etree.ElementTree.parse(styled)  # nosec B314
	stops = svg.findall(f".//{SVG}linearGradient/{SVG}stop")
	assert [stop.get("stop-color", "").lower() for stop in stops] == ["#14315b", "#24604d"]

	transparent = directory / "transparent.webp"
	result = run_cli(payload, transparent, "--background", "transparent", "--lossless")
	assert result.returncode == 0, result.stderr
	assert load_image(transparent).getpixel((0, 0))[3] == 0, "Expected transparent border"
	verify_payload(transparent, payload)

	long_url = 'https://example.org/course/tutorials/sample-peer-review-worksheet/edit?usp=sharing&week=14'
	dense = directory / 'long-link.webp'
	result = run_cli(long_url, dense, '--style', 'rounded', '--logo', str(directory / 'moved.png'))
	assert result.returncode == 0, result.stderr
	image = verify_payload(dense, long_url)
	assert image.getpixel((image.width // 2, image.height // 2)) == logo_pixel, 'Long link lost its logo'


#============================================
def verify_lego_parts(output: pathlib.Path, board: str, colors: set[str]) -> None:
	"""Ensure the shopping list counts each instance from the digital model."""
	model = output.with_suffix('.ldr')
	placements = [line.split() for line in model.read_text().splitlines() if line.startswith('1 ')]
	assert placements and placements[0][-1] == f'{board}.dat', f'{model.name}: wrong baseplate'
	assert placements[0][3] == '0', f'{model.name}: baseplate must sit at y=0'
	assert all(piece[3] == '-8' for piece in placements[1:]), f'{model.name}: pieces intersect board'
	ldraw_to_bricklink_part = {'4032a': '4032'}
	ldraw_to_bricklink_color = {
		'0': ('Black', '11'), '1': ('Blue', '7'), '4': ('Red', '5'),
		'10': ('Bright Green', '36'), '14': ('Yellow', '3'), '15': ('White', '1'),
		'27': ('Lime', '34'),
	}
	placed = collections.Counter()
	for piece in placements:
		part = piece[-1].removesuffix('.dat')
		part = ldraw_to_bricklink_part.get(part, part)
		placed[(part, *ldraw_to_bricklink_color[piece[1]])] += 1
	with output.with_suffix('.csv').open(newline='', encoding='utf-8') as handle:
		parts = list(csv.DictReader(handle))
	board_rows = [part for part in parts if part['Part Number'] == board]
	assert len(board_rows) == 1 and board_rows[0]['Quantity'] == '1', (
		f'{model.name}: parts list does not count one baseplate')
	assert {part['Color'] for part in parts} == colors, f'{model.name}: wrong parts list colors'
	listed = {
		(part['Part Number'], part['Color'], part['BrickLink Color ID']): int(part['Quantity'])
		for part in parts
	}
	assert len(listed) == len(parts), f'{model.name}: duplicate parts list entries'
	assert listed == dict(placed), f'{model.name}: part/color quantities differ from LDraw placements'


#============================================
def check_lego_exports(directory: pathlib.Path) -> None:
	"""Decode both mosaics and confirm the exported model and parts list agree."""
	payload = 'https://niltc.org'
	for style, extension, colors in (
		("lego-bubbles", "png", {"Lime", "Bright Green"}),
		("lego-mondrian", "webp", {"Blue", "Red", "Yellow", "White"}),
	):
		output = directory / f"{style}.{extension}"
		result = run_cli(payload, output, "--style", style)
		assert result.returncode == 0, result.stderr
		verify_payload(output, payload)
		verify_lego_parts(output, "3811", colors)
	long_url = 'https://example.org/course/tutorials/sample-peer-review-worksheet/edit?usp=sharing&week=14'
	output = directory / 'lego-large.svg'
	result = run_cli(long_url, output, '--style', 'lego-mondrian', '--foreground', 'black',
		'--background', 'WHITE')
	assert result.returncode == 0, result.stderr
	verify_payload(output, long_url)
	verify_lego_parts(output, '4186', {'Black', 'White'})

	short_url = 'https://example.com'
	output = directory / 'lego-large-default.svg'
	result = run_cli(short_url, output, '--style', 'lego-mondrian', '--no-fill-baseplate')
	assert result.returncode == 0, result.stderr
	verify_payload(output, short_url)
	verify_lego_parts(output, '4186', {'Blue', 'Red', 'Yellow', 'White'})


#============================================
def check_lego_rejections(directory: pathlib.Path) -> None:
	"""Check that rejected mosaic commands leave destinations intact."""
	output = directory / 'lego-existing.png'
	parts = output.with_suffix('.csv')
	parts.write_bytes(b'keep existing contents')
	result = run_cli('https://niltc.org', output, '--style', 'lego-bubbles')
	assert result.returncode == 2, f'CLI did not reject existing parts list: {result.stderr}'
	assert parts.name in result.stderr, 'Existing parts list error does not name the file'
	assert parts.read_bytes() == b'keep existing contents', 'Existing parts list was changed'
	assert not output.exists() and not output.with_suffix('.ldr').exists(), (
		'CLI created new outputs beside the existing parts list')

	for name, payload, options, error_word in (
		('oversized', 'https://example.org/' + 'a' * 1000, (), 'baseplate'),
		('gradient', 'https://niltc.org', ('--gradient', '#101010', '#202020'), '--gradient'),
	):
		output = directory / f'lego-{name}.png'
		result = run_cli(payload, output, '--style', 'lego-mondrian', *options)
		assert result.returncode == 2, f'{output.name}: expected CLI error, got {result.returncode}'
		assert error_word in result.stderr.lower(), f'{output.name}: unclear error {result.stderr!r}'
		assert not list(directory.glob(f'{output.stem}.*')), f'{output.name}: CLI left a partial mosaic'


#============================================
def check_rejections(directory: pathlib.Path) -> None:
	"""Exercise errors that protect an output or catch a broken invocation."""
	payload = 'https://example.org/show'
	existing = directory / 'existing.png'
	existing.write_bytes(b'keep existing contents')
	result = run_cli(payload, existing)
	assert result.returncode != 0, 'CLI unexpectedly accepted existing destination'
	assert existing.read_bytes() == b'keep existing contents', 'Existing destination was changed'
	for filename, options, error_word in (
		('missing.png', ('--logo', str(directory / 'missing-logo.png')), 'logo'),
		('wrong.jpg', (), 'output'),
		('oversized.png', ('--box-size', '1000000000000000000'), 'lower --box-size or use svg'),
	):
		output = directory / filename
		result = run_cli(payload, output, *options)
		assert result.returncode == 2, f'{filename}: expected CLI error, got {result.returncode}'
		assert error_word in result.stderr.lower(), f'{filename}: unclear error {result.stderr!r}'
		assert not output.exists(), f'{filename}: CLI left an output on error'


#============================================
def main() -> None:
	"""Run the offline smoke checks using temporary files."""
	with tempfile.TemporaryDirectory(prefix='qr_smoke_') as temporary:
		directory = pathlib.Path(temporary)
		check_exports(directory)
		check_lego_exports(directory)
		check_lego_rejections(directory)
		check_rejections(directory)
	print('QR CLI smoke checks passed')


if __name__ == '__main__':
	main()
