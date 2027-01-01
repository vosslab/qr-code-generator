"""Shared QR design and SVG generation."""

import base64
import xml.etree.ElementTree

import segno
import segno.consts

import response_code_lib.lego_mosaic as lego_mosaic
import response_code_lib.lego_svg as lego_svg


QUIET_ZONE = 4
DEFAULT_BOX_SIZE = 16
MAX_RASTER_SIDE = 8192
LEGO_STYLES = ('lego-mondrian', 'lego-bubbles')
STYLES = ('square', 'rounded', 'circle', 'gapped-square', 'gapped-circle', 'spaced-square') + LEGO_STYLES
DATA_ROLES = (segno.consts.TYPE_DATA_LIGHT, segno.consts.TYPE_DATA_DARK)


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
def embed_logo(svg: xml.etree.ElementTree.Element, png: bytes,
		plate: tuple[int, int]) -> None:
	"""Embed the normalized PNG in the space reserved for it."""
	start, width = plate
	uri = 'data:image/png;base64,' + base64.b64encode(png).decode('ascii')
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
		gradient: list[str] | None, logo: bytes | None) -> tuple[bytes, int]:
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
def generate(payload: str, style: str, foreground: str | None, background: str | None,
		gradient: list[str] | None, logo: bytes | None, fill: bool = True,
		*, round_start: bool = False,
) -> tuple[bytes, int, segno.QRCode, list[lego_mosaic.Piece]]:
	"""Produce one design for the preview, image export and any build files."""
	if not payload:
		raise ValueError('the QR payload must not be empty')
	if style not in STYLES:
		raise ValueError('unknown QR style')
	if style in LEGO_STYLES:
		if logo is not None or gradient is not None:
			raise ValueError('LEGO styles do not support --logo or --gradient')
		qr, pieces = lego_mosaic.make_layout(payload, style, foreground, background, fill, round_start=round_start)
		return lego_svg.render_svg(pieces), pieces[0].width, qr, pieces
	qr = make_symbol(payload, logo is not None)
	svg, size = render_svg(qr, style, foreground or '#000000', background or '#ffffff', gradient, logo)
	return svg, size, qr, []


#============================================
def raster_size(size: int, box_size: int) -> int:
	"""Limit raster memory use before allocating an image."""
	if box_size < 1:
		raise ValueError('--box-size must be a positive integer')
	pixels = size * box_size
	if pixels > MAX_RASTER_SIDE:
		raise ValueError(f'raster output exceeds {MAX_RASTER_SIDE} pixels per side. '
			'Lower --box-size or use SVG.')
	return pixels
