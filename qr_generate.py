#!/usr/bin/env python3
"""Generate a styled QR code as PNG, lossless WebP, or SVG."""

# Standard Library
import io
import re
import argparse
import base64
import pathlib
import xml.etree.ElementTree

# PIP3 modules
import segno
import PIL.Image
import PIL.ImageOps
import resvg_py
import segno.consts

# Local modules
import response_code_lib.lego_svg as lego_svg
import response_code_lib.lego_ldraw as lego_ldraw
import response_code_lib.lego_mosaic as lego_mosaic
import response_code_lib.lego_catalog as lego_catalog


QUIET_ZONE = 4
DEFAULT_BOX_SIZE = 16
MAX_RASTER_SIDE = 8192
LEGO_STYLES = ('lego-mondrian', 'lego-bubbles')
STYLES = ('square', 'rounded', 'circle', 'gapped-square', 'gapped-circle', 'spaced-square') + LEGO_STYLES
DATA_ROLES = (segno.consts.TYPE_DATA_LIGHT, segno.consts.TYPE_DATA_DARK)


#============================================
def hex_color(value: str) -> str:
	"""Parse an opaque RGB color."""
	if re.fullmatch(r'#[0-9a-fA-F]{6}', value) is None:
		raise argparse.ArgumentTypeError('use a hex color in #RRGGBB form')
	return value


#============================================
def background_color(value: str) -> str:
	"""Accept a solid RGB color or a transparent background."""
	return 'transparent' if value.lower() == 'transparent' else hex_color(value)


#============================================
def lego_color(value: str | None) -> str | None:
	"""Return the canonical LEGO color name when the user supplies one."""
	if value is None:
		return None
	for name in lego_catalog.COLORS:
		if name.casefold() == value.casefold():
			return name
	choices = ', '.join(lego_catalog.COLORS)
	raise argparse.ArgumentTypeError(f'unknown LEGO color {value!r}. Choose from {choices}')


#============================================
def parse_args() -> tuple[argparse.ArgumentParser, argparse.Namespace]:
	"""Parse the command line and check the output suffix and raster scale."""
	parser = argparse.ArgumentParser(description=__doc__,
		epilog='LEGO styles also write LDraw (.ldr) and parts list (.csv) files beside the image.')
	parser.add_argument('-u', '--url', dest='url', required=True, help='URL or text to encode')
	parser.add_argument('-o', '--output', dest='output', type=pathlib.Path, required=True,
		help='destination ending in .png, .webp, or .svg')
	parser.add_argument('-l', '--logo', dest='logo', type=pathlib.Path,
		help='single-frame local PNG, JPEG, or WebP to place in the center')
	parser.add_argument('-s', '--style', dest='style', choices=STYLES, default='square',
		help='shape for data modules or LEGO mosaic style (default: square)')
	parser.add_argument('-x', '--box-size', dest='box_size', type=int, default=DEFAULT_BOX_SIZE,
		help='raster pixels per module or LEGO stud (default: %(default)s)')
	parser.add_argument('-B', '--background', dest='background',
		help='background as #RRGGBB or transparent (default: white), or a named LEGO color for LEGO styles')
	foreground = parser.add_mutually_exclusive_group()
	foreground.add_argument('-f', '--foreground', dest='foreground',
		help='module color as #RRGGBB (default: black), or a named LEGO color for LEGO styles')
	foreground.add_argument('-g', '--gradient', dest='gradient', type=hex_color, nargs=2,
		metavar=('START', 'END'), help='diagonal gradient using two #RRGGBB colors')
	args = parser.parse_args()
	if not args.url:
		parser.error('the QR payload must not be empty')
	if args.output.suffix.lower() not in ('.png', '.webp', '.svg'):
		parser.error('the output filename must end in .png, .webp, or .svg')
	if args.box_size < 1:
		parser.error('--box-size must be a positive integer')
	lego = args.style in LEGO_STYLES
	if lego and (args.logo is not None or args.gradient is not None):
		parser.error('LEGO styles do not support --logo or --gradient')
	try:
		args.foreground = lego_color(args.foreground) if lego else hex_color(
			'#000000' if args.foreground is None else args.foreground)
	except argparse.ArgumentTypeError as error:
		parser.error(f'argument -f/--foreground: {error}')
	try:
		args.background = lego_color(args.background) if lego else background_color(
			'#ffffff' if args.background is None else args.background)
	except argparse.ArgumentTypeError as error:
		parser.error(f'argument -B/--background: {error}')
	return parser, args


#============================================
def logo_plate(roles: list[tuple[int, ...]]) -> tuple[int, int] | None:
	"""Find a centered square covering only data modules, if one fits."""
	size = len(roles)
	side = size // 5
	if side % 2 == 0:
		side -= 1
	for width in range(side, 2, -2):
		start = (size - width) // 2
		if all(role in DATA_ROLES for row in roles[start:start + width] for role in row[start:start + width]):
			return start + QUIET_ZONE, width
	return None


#============================================
def make_symbol(payload: str, with_logo: bool) -> segno.QRCode:
	"""Choose the smallest symbol with room for the requested centered logo."""
	qr = segno.make_qr(payload, error='H', encoding='utf-8', eci=True)
	if not with_logo:
		return qr
	for version in range(qr.version, max(segno.consts.SYMBOL_CAPACITY) + 1):
		if qr.version != version:
			qr = segno.make_qr(payload, version=version, error='H', encoding='utf-8', eci=True)
		if logo_plate(list(qr.matrix_iter(border=0, verbose=True))) is not None:
			return qr
	raise ValueError('no QR version has room for a centered logo; use a shorter payload or omit the logo')


#============================================
def embed_logo(svg: xml.etree.ElementTree.Element, path: pathlib.Path,
		plate: tuple[int, int]) -> None:
	"""Embed the normalized PNG in the space reserved for it."""
	# Allow-list raster formats and re-encode pixels without source metadata.
	with PIL.Image.open(path, formats=('PNG', 'JPEG', 'WEBP')) as image:
		if getattr(image, 'is_animated', False):
			raise ValueError('the center logo must be a single-frame PNG, JPEG, or WebP')
		logo = PIL.ImageOps.exif_transpose(image).convert('RGBA')
	start, width = plate
	logo.thumbnail((512, 512), PIL.Image.Resampling.LANCZOS)
	logo.info.clear()
	with io.BytesIO() as png:
		logo.save(png, format='PNG')
		uri = 'data:image/png;base64,' + base64.b64encode(png.getvalue()).decode('ascii')
	position = str(start + 0.5)
	extent = str(width - 1)
	xml.etree.ElementTree.SubElement(svg, 'image', x=position, y=position, width=extent, height=extent,
		href=uri)


#============================================
def add_rectangle(parent: xml.etree.ElementTree.Element, x: float, y: float,
		width: float, **attributes: str) -> None:
	"""Draw a square with optional SVG attributes."""
	xml.etree.ElementTree.SubElement(parent, 'rect', x=str(x), y=str(y), width=str(width),
		height=str(width), **attributes)


#============================================
def add_module(parent: xml.etree.ElementTree.Element, x: int, y: int, style: str) -> None:
	"""Draw a selected module shape within its cell."""
	if style in ('circle', 'gapped-circle'):
		radius = '0.5' if style == 'circle' else '0.4'
		xml.etree.ElementTree.SubElement(parent, 'circle', cx=str(x + 0.5), cy=str(y + 0.5), r=radius)
	elif style == 'rounded':
		add_rectangle(parent, x, y, 1, rx='0.24')
	elif style in ('gapped-square', 'spaced-square'):
		add_rectangle(parent, x + 0.1, y + 0.1, 0.8)
	else:
		add_rectangle(parent, x, y, 1)


#============================================
def render_svg(qr: segno.QRCode, style: str, foreground: str, background: str,
		gradient: list[str] | None, logo: pathlib.Path | None) -> tuple[bytes, int]:
	"""Render the symbol once with shared geometry for all output formats."""
	roles = list(qr.matrix_iter(border=0, verbose=True))
	plate = logo_plate(roles) if logo is not None else None
	if logo is not None and plate is None:
		raise ValueError('there is no room for a center logo without covering QR patterns')
	size = len(roles) + 2 * QUIET_ZONE
	intrinsic_size = str(size * DEFAULT_BOX_SIZE)
	svg = xml.etree.ElementTree.Element('svg', xmlns='http://www.w3.org/2000/svg',
		viewBox=f'0 0 {size} {size}', width=intrinsic_size, height=intrinsic_size)
	if background != 'transparent':
		add_rectangle(svg, 0, 0, size, fill=background)
	data_color = foreground
	if gradient is not None:
		end = str(size - QUIET_ZONE)
		start = str(QUIET_ZONE)
		definition = xml.etree.ElementTree.SubElement(svg, 'defs')
		fill = xml.etree.ElementTree.SubElement(definition, 'linearGradient', id='qr-gradient',
			gradientUnits='userSpaceOnUse', x1=start, y1=start, x2=end, y2=end)
		xml.etree.ElementTree.SubElement(fill, 'stop', offset='0', attrib={'stop-color': gradient[0]})
		xml.etree.ElementTree.SubElement(fill, 'stop', offset='1', attrib={'stop-color': gradient[1]})
		foreground = gradient[0]
		data_color = 'url(#qr-gradient)'
	patterns = xml.etree.ElementTree.SubElement(svg, 'g', fill=foreground)
	data = xml.etree.ElementTree.SubElement(svg, 'g', fill=data_color)
	logo_start, logo_width = plate if plate is not None else (0, 0)
	logo_end = logo_start + logo_width
	for y, row in enumerate(qr.matrix, start=QUIET_ZONE):
		for x, bit in enumerate(row, start=QUIET_ZONE):
			if not bit or (logo_start <= x < logo_end and logo_start <= y < logo_end):
				continue
			role = roles[y - QUIET_ZONE][x - QUIET_ZONE]
			if role == segno.consts.TYPE_DATA_DARK:
				add_module(data, x, y, style)
			else:
				add_rectangle(patterns, x, y, 1)
	if logo is not None and plate is not None:
		embed_logo(svg, logo, plate)
	payload = xml.etree.ElementTree.tostring(svg, encoding='utf-8', xml_declaration=True)
	return payload, size


#============================================
def render_output(svg: bytes, suffix: str, pixels: int) -> bytes:
	"""Encode an SVG design in the selected format."""
	if suffix == '.svg':
		return svg
	if pixels > MAX_RASTER_SIDE:
		raise ValueError(f'raster output exceeds {MAX_RASTER_SIDE} pixels per side. '
			'Lower --box-size or use SVG.')
	png = resvg_py.svg_to_bytes(svg_string=svg.decode('utf-8'), width=pixels, height=pixels,
		skip_system_fonts=True)
	if suffix == '.png':
		return png
	with PIL.Image.open(io.BytesIO(png)) as image, io.BytesIO() as webp:
		image.save(webp, format='WEBP', lossless=True)
		payload = webp.getvalue()
	return payload


#============================================
def write_new_files(outputs: dict[pathlib.Path, bytes]) -> None:
	"""Write the finished design and roll back this run's files on failure."""
	created = []
	try:
		for path, payload in outputs.items():
			with path.open('xb') as destination:
				created.append(path)
				destination.write(payload)
	except BaseException:
		for path in created:
			path.unlink(missing_ok=True)
		raise


#============================================
def main() -> None:
	"""Generate one QR code from the supplied command-line options."""
	parser, args = parse_args()
	try:
		suffix = args.output.suffix.lower()
		if args.style in LEGO_STYLES:
			pieces = lego_mosaic.make_layout(args.url, args.style, args.foreground, args.background)
			svg = lego_svg.render_svg(pieces)
			ldr_path = args.output.with_suffix('.ldr')
			outputs = {
				args.output: render_output(svg, suffix, pieces[0].width * args.box_size),
				ldr_path: lego_ldraw.render_ldraw(pieces, ldr_path.name),
				args.output.with_suffix('.csv'): lego_ldraw.render_csv(pieces),
			}
		else:
			qr = make_symbol(args.url, args.logo is not None)
			svg, size = render_svg(qr, args.style, args.foreground, args.background, args.gradient, args.logo)
			outputs = {args.output: render_output(svg, suffix, size * args.box_size)}
		write_new_files(outputs)
	except segno.DataOverflowError:
		parser.error('the text is too long for a single QR code at error correction H')
	except (OSError, ValueError, PIL.Image.DecompressionBombError) as error:
		parser.error(str(error))


if __name__ == '__main__':
	main()
