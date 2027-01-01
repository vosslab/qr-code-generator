#!/usr/bin/env python3
"""Generate a styled QR code as PNG, WebP, or SVG."""

# Standard Library
import re
import argparse
import pathlib
import subprocess

# PIP3 modules
import segno
import PIL.Image
import resvg_py

# Local modules
import response_code_lib.anneal as anneal
import response_code_lib.scan as scan
import response_code_lib.lego_svg as lego_svg
import response_code_lib.design as design
import response_code_lib.images as images
import response_code_lib.lego_ldraw as lego_ldraw
import response_code_lib.lego_catalog as lego_catalog
import response_code_lib.lego_mosaic as mosaic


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
	parser.add_argument('-s', '--style', dest='style', choices=design.STYLES, default='square',
		help='shape for data modules or LEGO mosaic style (default: square)')
	parser.add_argument('-x', '--box-size', dest='box_size', type=int, default=design.DEFAULT_BOX_SIZE,
		help='raster pixels per module or LEGO stud (default: %(default)s)')
	parser.add_argument('-B', '--background', dest='background',
		help='background as #RRGGBB or transparent (default: white), or a named LEGO color for LEGO styles')
	foreground = parser.add_mutually_exclusive_group()
	foreground.add_argument('-f', '--foreground', dest='foreground',
		help='module color as #RRGGBB (default: black), or a named LEGO color for LEGO styles')
	foreground.add_argument('-g', '--gradient', dest='gradient', type=hex_color, nargs=2,
		metavar=('START', 'END'), help='diagonal gradient using two #RRGGBB colors')
	parser.add_argument('--lossless', action='store_true', help='encode WebP losslessly (default: quality 95)')
	parser.add_argument('--optimize', action='store_true',
		help='reduce LEGO Bubbles pieces while rewarding rings, with ZXing and Apple Vision checks on macOS')
	parser.add_argument('--profile', choices=anneal.PROFILES, default='balanced',
		help='aesthetic preferences for --optimize')
	parser.add_argument('--rounds', type=int, default=6, help='annealing rounds before refinement')
	parser.add_argument('--fill-baseplate', action=argparse.BooleanOptionalAction,
		help='fill the LEGO board by default. Disable for a full four-stud border')
	args = parser.parse_args()
	if args.rounds < 1:
		parser.error('--rounds must be positive')
	if args.optimize and args.style != 'lego-bubbles':
		parser.error('--optimize requires --style lego-bubbles')
	if args.lossless and args.output.suffix.lower() != '.webp':
		parser.error('--lossless requires a .webp output')
	if not args.url:
		parser.error('the QR payload must not be empty')
	if args.output.suffix.lower() not in ('.png', '.webp', '.svg'):
		parser.error('the output filename must end in .png, .webp, or .svg')
	if args.box_size < 1:
		parser.error('--box-size must be a positive integer')
	lego = args.style in design.LEGO_STYLES
	if args.fill_baseplate is not None and not lego:
		parser.error('--fill-baseplate requires a LEGO style')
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
def render_output(svg: bytes, suffix: str, size: int, box_size: int, lossless: bool) -> bytes:
	"""Encode an SVG design in the selected format."""
	if suffix == '.svg':
		return svg
	pixels = design.raster_size(size, box_size)
	png = resvg_py.svg_to_bytes(svg_string=svg.decode('utf-8'), width=pixels, height=pixels,
		skip_system_fonts=True)
	if suffix == '.png':
		return png
	return images.encode_webp(png, lossless)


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
def finish_layout(
		layout: list[mosaic.Piece], view: bytes, payload: str, box_size: int,
) -> tuple[list[mosaic.Piece], bytes]:
	"""Keep merging L shapes until no remaining swap passes both views."""
	while True:
		for trial in anneal.corner_swaps(layout):
			flat = render_output(lego_svg.render_svg(trial), '.png', trial[0].width, box_size, False)
			if not scan.verified(flat, payload):
				continue
			angled = scan.check_angle(trial, payload)
			if angled is not None:
				layout, view = trial, angled
				break
		else:
			return layout, view


#============================================
def verify_candidate(
		qr: segno.QRCode, candidate: list[mosaic.Piece], original: list[mosaic.Piece],
		payload: str, box_size: int,
) -> tuple[list[mosaic.Piece], bytes] | None:
	"""Try adding dots only when a readable flat PNG fails from an angle."""
	recoveries = anneal.recoveries(qr, candidate, original)
	layout = candidate
	while layout is not None:
		flat = render_output(lego_svg.render_svg(layout), '.png', layout[0].width, box_size, False)
		if scan.verified(flat, payload):
			view = scan.check_angle(layout, payload)
			if view is not None:
				return finish_layout(layout, view, payload, box_size)
		elif layout is candidate:
			return None
		layout = next(recoveries, None)
	return None


#============================================
def main() -> None:
	"""Generate one QR code from the supplied command-line options."""
	parser, args = parse_args()
	try:
		suffix = args.output.suffix.lower()
		logo = images.normalize_logo(args.logo) if args.logo is not None else None
		svg, size, qr, pieces = design.generate(args.url, args.style, args.foreground, args.background,
			args.gradient, logo, args.fill_baseplate is not False,
			round_start=args.optimize)
		outputs = {}
		if args.optimize:
			for candidate in anneal.candidates(qr, pieces, prefer_rings=True, single_cost=2,
					rounds=args.rounds, weights=anneal.PROFILES[args.profile]):
				print(f'Checking {len(candidate)} pieces with ZXing and Apple Vision...', flush=True)
				result = verify_candidate(qr, candidate, pieces, args.url, args.box_size)
				if result is None:
					continue
				layout, view = result
				svg = lego_svg.render_svg(layout)
				image = render_output(svg, suffix, size, args.box_size, args.lossless)
				if suffix == '.webp' and not scan.verified(image, args.url):
					continue
				outputs[args.output.with_suffix('.angled.webp')] = view
				pieces = layout
				break
			else:
				raise ValueError('no layout passed both readers on both views')
		else:
			image = render_output(svg, suffix, size, args.box_size, args.lossless)
		outputs[args.output] = image
		if pieces:
			ldr_path = args.output.with_suffix('.ldr')
			outputs[ldr_path] = lego_ldraw.render_ldraw(pieces, ldr_path.name)
			outputs[args.output.with_suffix('.csv')] = lego_ldraw.render_csv(pieces)
		write_new_files(outputs)
	except segno.DataOverflowError:
		parser.error('the text is too long for a single QR code at error correction H')
	except (subprocess.CalledProcessError, OSError, ValueError, PIL.Image.DecompressionBombError) as error:
		parser.error(str(error))


if __name__ == '__main__':
	main()
