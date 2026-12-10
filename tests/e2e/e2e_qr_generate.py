"""Smoke-test actual QR files produced by the repo-local CLI."""

# Standard Library
import io
import sys
import pathlib
import tempfile
import subprocess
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
	"""Exercise plain images and branded gradient images in all formats."""
	payload = '  Caf\u00e9 \u03bb  '
	logo_pixel = (214, 34, 102)
	logo = directory / 'mark.png'
	PIL.Image.new('RGB', (30, 18), logo_pixel).save(logo)
	styled_options = ('--gradient', '#14315B', '#24604D', '--background', '#F4F5F6', '--logo', str(logo))
	styled_outputs = []
	for extension in ('png', 'webp', 'svg'):
		plain = directory / f'plain.{extension}'
		result = run_cli(payload, plain)
		assert result.returncode == 0, f'{plain.name}: {result.stderr}'
		plain_image = verify_payload(plain, payload)
		assert plain_image.getpixel((0, 0)) == (255, 255, 255), f'{plain.name}: expected white border'
		styled = directory / f'styled.{extension}'
		result = run_cli(payload, styled, '--style', 'rounded', *styled_options)
		assert result.returncode == 0, f'{styled.name}: {result.stderr}'
		styled_outputs.append(styled)
		transparent = directory / f'transparent.{extension}'
		options = ('--background', 'transparent', '--logo', str(logo))
		result = run_cli(payload, transparent, *options)
		assert result.returncode == 0, f'{transparent.name}: {result.stderr}'
		image = load_image(transparent)
		center = (image.width // 2, image.height // 2)
		assert image.getpixel((0, 0))[3] == 0, f'{transparent.name}: expected transparent border'
		assert image.getpixel(center) == (*logo_pixel, 255), f'{transparent.name}: logo missing'
		assert image.getpixel((center[0], center[1] - image.height // 16))[3] == 0, (
			f'{transparent.name}: background around the logo is opaque')
		verify_payload(transparent, payload)
	square = directory / 'square.png'
	result = run_cli(payload, square, *styled_options)
	assert result.returncode == 0, f'{square.name}: {result.stderr}'
	logo.rename(directory / 'moved.png')
	for styled in styled_outputs:
		image = verify_payload(styled, payload)
		assert image.getpixel((0, 0)) == (244, 245, 246), f'{styled.name}: wrong background'
		center = (image.width // 2, image.height // 2)
		assert image.getpixel(center) == logo_pixel, f'{styled.name}: logo missing after move'
	# This file was generated in our private temporary directory from fixed test inputs.
	svg = xml.etree.ElementTree.parse(styled_outputs[-1])  # nosec B314
	stops = svg.findall(f'.//{SVG}linearGradient/{SVG}stop')
	colors = [stop.get('stop-color', '').lower() for stop in stops]
	assert colors == ['#14315b', '#24604d'], 'SVG does not contain both requested gradient colors'
	assert load_image(square).tobytes() != load_image(styled_outputs[0]).tobytes(), 'Rounded style missing'

	long_url = 'https://example.org/course/tutorials/sample-peer-review-worksheet/edit?usp=sharing&week=14'
	dense = directory / 'long-link.webp'
	result = run_cli(long_url, dense, '--style', 'rounded', '--logo', str(directory / 'moved.png'))
	assert result.returncode == 0, result.stderr
	image = verify_payload(dense, long_url)
	assert image.getpixel((image.width // 2, image.height // 2)) == logo_pixel, 'Long link lost its logo'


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
		check_rejections(directory)
	print('QR CLI smoke checks passed')


if __name__ == '__main__':
	main()
