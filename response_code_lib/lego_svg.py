"""Render a LEGO mosaic from its physical piece placements."""

# Local modules
import response_code_lib.lego_mosaic as lego_mosaic
import response_code_lib.lego_catalog as lego_catalog


SVG_DEFS = """<defs>
	<linearGradient id="plastic" x1="0" y1="0" x2="0.55" y2="1">
		<stop stop-color="#fff" stop-opacity=".14"/>
		<stop offset=".42" stop-color="#fff" stop-opacity="0"/>
		<stop offset=".72" stop-color="#000" stop-opacity="0"/>
		<stop offset="1" stop-color="#000" stop-opacity="{face_shadow}"/>
	</linearGradient>
	<g id="stud">
		<circle cx=".528" cy=".546" r=".309" fill="#000" opacity=".19"/>
		<circle cx=".5" cy=".49" r=".302" stroke="#000" stroke-opacity="{stud_shadow}" stroke-width=".032"/>
		<circle cx=".5" cy=".476" r=".274" fill="url(#plastic)"/>
		<path d="M.309 .399 A.214 .214 0 0 1 .525 .264" fill="none"
			stroke="#fff" stroke-opacity=".12" stroke-width=".03" stroke-linecap="round"/>
	</g>
	<g id="open-stud">
		<use href="#stud"/>
		<circle cx=".5" cy=".49" r=".156" fill="#000" opacity="{open_shadow}"/>
		<path d="M.369 .551 A.145 .145 0 0 0 .608 .587" fill="none"
			stroke="#fff" stroke-opacity=".15" stroke-width=".025"/>
	</g>
	<mask id="round-hole" maskUnits="userSpaceOnUse" x="0" y="0" width="2" height="2">
		<rect width="2" height="2" fill="#fff"/>
		<circle cx="1" cy="1" r=".3" fill="#000"/>
	</mask>
	<mask id="axle-hole" maskUnits="userSpaceOnUse" x="0" y="0" width="2" height="2">
		<rect width="2" height="2" fill="#fff"/>
		<path d="M.92 .76 H1.08 V.92 H1.24 V1.08 H1.08 V1.24 H.92 V1.08 H.76 V.92 H.92Z"
			fill="#000"/>
	</mask>
</defs>"""

ROUND_PARTS = {'67095', '14769', '15535', '4032', '35480', '98138'}


#============================================
def bevel(width: int, height: int, rounded: bool, bubbles: bool) -> str:
	"""Draw the side, face, and reflected edge of a tile or plate."""
	inset = .012 if bubbles and not rounded else .033
	edge_radius = min(width, height) / 2 - .035 if rounded else .09
	face_radius = edge_radius - .048
	edge = (f'x="{inset:g}" y="{inset:g}" width="{width - 2 * inset:g}" height="{height - 2 * inset:g}" '
		f'rx="{edge_radius:g}"')
	face = (f'x=".072" y=".065" width="{width - .144:g}" height="{height - .16:g}" '
		f'rx="{face_radius:g}"')
	edge_detail = ('opacity=".055"' if bubbles else
		'fill-opacity=".18" stroke="#000" stroke-opacity=".23" stroke-width=".03"')
	svg = (
		f'<rect {edge}/>'
		f'<rect {edge} fill="#000" {edge_detail}/>'
		f'<rect {face} stroke="#fff" stroke-width=".032" stroke-opacity=".11"/>'
		f'<rect {face} fill="url(#plastic)"/>'
	)
	return svg


#============================================
def render_piece(piece: lego_mosaic.Piece, bubbles: bool) -> str:
	"""Draw a placed tile or plate using its oriented dimensions."""
	color = lego_catalog.COLORS[piece.color]
	svg = f'<g transform="translate({piece.x} {piece.y})" fill="{color}">'
	part = piece.part
	if part == '15535':
		svg += '<g mask="url(#round-hole)">'
	elif part == '4032':
		svg += '<g mask="url(#axle-hole)">'

	if part == '65138':
		svg += (
			'<path fill-rule="evenodd" d="M.02 2a1.98 1.98 0 1 0 3.96 0a1.98 1.98 0 1 0 -3.96 0Z '
			'M1.7 2a.3 .3 0 1 0 .6 0a.3 .3 0 1 0 -.6 0Z"/>'
			'<circle cx="2" cy="2" r="1.96" fill="none" stroke="url(#plastic)" stroke-width=".08"/>'
			'<circle cx="2" cy="2" r=".32" fill="none" stroke="#000" stroke-opacity=".24" stroke-width=".05"/>'
		)
		for x in (1, 2):
			for y in (1, 2):
				svg += f'<use href="#stud" x="{x}" y="{y}"/>'
	elif part in ('27925', '79393', '27507', '24599'):
		band = 2 if part == '24599' else 1
		r = piece.width
		svg += f'<g transform="rotate({90 * piece.turns} {r / 2} {r / 2})">'
		for inset, style in ((.02, ''), (.07, ' fill="url(#plastic)" stroke="#fff" stroke-opacity=".16" stroke-width=".03"')):
			end = r - inset
			outer = r - 2 * inset
			svg += (f'<path d="M{inset} {end} A{outer} {outer} 0 0 1 {end} {inset} '
				f'V{band - inset} A{r - band} {r - band} 0 0 0 {band - inset} {end}Z"{style}/>')
		svg += '</g>'
	elif part == '3396':
		svg += (
			f'<g transform="rotate({90 * piece.turns} 1 1)">'
			'<path d="M.02 .02 H.98 A1 1 0 0 0 1.98 1.02 V1.98 H1.02 A1 1 0 0 0 .02 .98Z"/>'
			'<path d="M.07 .07 H.93 A1.05 1.05 0 0 0 1.93 1.07 V1.93 H1.07 A1.05 1.05 0 0 0 .07 .93Z" '
			'fill="url(#plastic)" stroke="#fff" stroke-opacity=".16" stroke-width=".03"/></g>'
		)
	elif part == '80677':
		# Outline relative to the center of the four attachment studs.
		svg += (
			f'<g transform="translate(1 1) rotate({90 * piece.turns})">'
			'<path d="M-1.25 -.99 Q-1.36 -1.5 -.79 -1.34 C-.45 -1 -.26 -.78 -.2 -1.18 '
			'C-.13 -1.75 .36 -1 .64 -1.2 C1.1 -1.6 1.48 -1.2 1.1 -.79 '
			'C.72 -.39 1.45 .19 .37 .99 C.28 1.49 -.28 1.49 -.37 .99 '
			'C-1.5 .12 -.56 -.3 -1.25 -.99Z" stroke="url(#plastic)" stroke-width=".04"/></g>'
		)
	elif part == '27263':
		svg += (
			f'<g transform="rotate({90 * piece.turns} 1 1)">'
			'<path d="M.02 1 L1 .02 H1.98 V.98 H.98 V1.98 H.02Z"/>'
			'<path d="M.07 1.02 L1.02 .07 H1.93 V.93 H.93 V1.93 H.07Z" fill="url(#plastic)" '
			'stroke="#fff" stroke-opacity=".16" stroke-width=".03"/></g>'
		)
	elif part == '14719':
		svg += (
			f'<g transform="rotate({90 * piece.turns} 1 1)">'
			'<path d="M.02 .02 H1.98 V.98 H.98 V1.98 H.02Z"/>'
			'<path d="M.07 .07 H1.93 V.93 H.93 V1.93 H.07Z" fill="url(#plastic)" '
			'stroke="#fff" stroke-opacity=".16" stroke-width=".03"/></g>'
		)
	elif part == '25269':
		svg += (
			f'<g transform="rotate({90 * piece.turns} .5 .5)">'
			'<path d="M.02 .98 A.96 .96 0 0 1 .98 .02 V.98Z"/>'
			'<path d="M.07 .93 A.86 .86 0 0 1 .93 .07 V.93Z" fill="url(#plastic)" '
			'stroke="#fff" stroke-opacity=".16" stroke-width=".03"/></g>'
		)
	else:
		svg += bevel(piece.width, piece.height, part in ROUND_PARTS, bubbles)
	if part in {'4032', '35480'}:
		stud = 'open-stud' if part == '35480' else 'stud'
		for y in range(piece.height):
			for x in range(piece.width):
				svg += f'<use href="#{stud}" x="{x}" y="{y}"/>'

	if part == '15535':
		svg += '<circle cx="1" cy="1" r=".326" fill="none" stroke="#000" stroke-opacity=".2" stroke-width=".06"/>'
	if part in {'15535', '4032'}:
		svg += '</g>'
	svg += '</g>'
	return svg


#============================================
def render_svg(pieces: list[lego_mosaic.Piece]) -> bytes:
	"""Draw the baseplate and its tiles at 16 pixels per stud."""
	board = pieces[0]
	color = lego_catalog.COLORS[board.color]
	width = board.width
	height = board.height
	bubbles = any(piece.part in ROUND_PARTS for piece in pieces)
	# Strong dark shading can make an inverted module blend into the baseplate.
	definitions = SVG_DEFS.format(face_shadow='0' if bubbles else '.09',
		stud_shadow='.055' if bubbles else '.15', open_shadow='.055' if bubbles else '.18')
	svg = [
		'<svg xmlns="http://www.w3.org/2000/svg" '
		f'viewBox="0 0 {width} {height}" width="{16 * width}" height="{16 * height}">',
		'<title>LEGO QR code mosaic</title>',
		definitions,
		'<defs><pattern id="base-studs" width="1" height="1" patternUnits="userSpaceOnUse">',
		f'<use href="#stud" fill="{color}"/></pattern></defs>',
		f'<rect width="{width}" height="{height}" fill="{color}"/>',
		f'<rect width="{width}" height="{height}" fill="url(#base-studs)"/>',
	]
	svg.extend(render_piece(piece, bubbles) for piece in pieces[1:])
	svg.append('</svg>')
	data = '\n'.join(svg).encode('utf-8')
	return data
