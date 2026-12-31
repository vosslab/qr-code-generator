"""Pack QR modules into real, non-overlapping LEGO parts."""

import dataclasses

import segno
import segno.consts

import response_code_lib.lego_catalog as lego_catalog


QUIET_ZONE = 4
BASEPLATES = (('3811', 32), ('4186', 48))
ROUND_2X2 = (('15535', '14769', '4032'), 2, 2)
ROUND_PARTS = (
	ROUND_2X2,
	(('98138', '4073', '85861'), 1, 1),
)
RECTANGULAR_TILES = (
	(('87079',), 4, 2), (('4162',), 8, 1), (('26603',), 3, 2), (('6636',), 6, 1),
	(('3068b',), 2, 2), (('2431',), 4, 1), (('63864',), 3, 1), (('3069b',), 2, 1),
	(('3070b',), 1, 1),
)


@dataclasses.dataclass(frozen=True)
class Piece:
	"""A part and its oriented footprint in baseplate studs."""

	part: str
	color: str
	x: int
	y: int
	width: int
	height: int
	turns: int = 0


#============================================
def choose_symbol(payload: str, background: str) -> tuple[segno.QRCode, Piece]:
	"""Choose the smallest available board and strongest correction that fits."""
	boards = [(part, side) for part, side in BASEPLATES if background in lego_catalog.AVAILABLE[part]]
	if not boards:
		raise ValueError(f'no supported LEGO baseplate is available in {background}')
	symbols = []
	for error in ('H', 'Q', 'M', 'L'):
		try:
			qr = segno.make_qr(payload, error=error, encoding='utf-8', eci=not payload.isascii(), boost_error=False)
		except segno.DataOverflowError:
			continue
		symbols.append(qr)
	for part, side in boards:
		for qr in symbols:
			if len(qr.matrix) + 2 * QUIET_ZONE <= side:
				return qr, Piece(part, background, 0, 0, side, side)
	raise ValueError(f'the QR payload does not fit an available LEGO baseplate in {background}')


#============================================
def pack(
		cells: set[tuple[int, int]], colors: tuple[str, ...],
		parts: tuple[tuple[tuple[str, ...], int, int], ...],
) -> list[Piece]:
	"""Cover stud cells with the largest eligible pieces, rotating as needed."""
	pieces = []
	for variants, width, height in parts:
		eligible = [
			(part, color) for part in variants for color in colors if color in lego_catalog.AVAILABLE[part]
		]
		if not eligible:
			continue
		orientations = ((width, height),)
		if width != height:
			orientations += ((height, width),)
		for y, x in sorted(cells):
			if (y, x) not in cells:
				continue
			for piece_width, piece_height in orientations:
				footprint = {
					(y + dy, x + dx) for dy in range(piece_height) for dx in range(piece_width)
				}
				if footprint <= cells:
					part, color = eligible[(x + y) % len(eligible)]
					pieces.append(Piece(part, color, x, y, piece_width, piece_height))
					cells.difference_update(footprint)
					break
	if cells:
		color_names = ', '.join(colors)
		raise ValueError(f'available LEGO parts in {color_names} cannot cover the QR layout')
	return pieces


#============================================
def color_brightness(color: str) -> int:
	"""Rank LEGO colors using weighted RGB brightness."""
	red, green, blue = bytes.fromhex(lego_catalog.COLORS[color][1:])
	brightness = 2126 * red + 7152 * green + 722 * blue
	return brightness


#============================================
def finder_corners(cells: set[tuple[int, int]], start: int, side: int, color: str) -> list[Piece]:
	"""Round both the seven-stud frame and three-stud center of each finder."""
	part = '25269' if color in lego_catalog.AVAILABLE['25269'] else '4073'
	last = start + side - 7
	pieces = []
	for x, y in ((start, start), (last, start), (start, last)):
		for low, high in ((0, 6), (2, 4)):
			corners = ((low, low), (high, low), (high, high), (low, high))
			for turns, (dx, dy) in enumerate(corners):
				cells.remove((y + dy, x + dx))
				pieces.append(Piece(part, color, x + dx, y + dy, 1, 1, turns))
	return pieces


#============================================
def make_layout(
		payload: str, style: str, foreground: str | None, background: str | None,
) -> tuple[segno.QRCode, list[Piece]]:
	"""Build the baseplate and positioned parts for a LEGO QR style."""
	if not payload:
		raise ValueError('the QR payload must not be empty')
	if style not in ('lego-bubbles', 'lego-mondrian'):
		raise ValueError(f'unknown LEGO style {style}')
	bubbles = style == 'lego-bubbles'
	if background is None:
		background = 'Bright Green' if bubbles else 'White'
	if foreground is not None:
		dark_colors = (foreground,)
	elif bubbles:
		dark_colors = ('Lime',)
	else:
		dark_colors = ('Blue', 'Red')
	light_colors = (background,)
	if not bubbles and foreground is None:
		light_colors = ('Yellow', 'White')
	if background in dark_colors or any(color in dark_colors for color in light_colors):
		raise ValueError('LEGO foreground and background colors must differ')

	qr, board = choose_symbol(payload, background)
	start = (board.width - len(qr.matrix)) // 2
	data_dark = set()
	functional_dark = set()
	light = set()
	roles = qr.matrix_iter(border=0, verbose=True)
	for y, (row, role_row) in enumerate(zip(qr.matrix, roles), start=start):
		for x, (bit, role) in enumerate(zip(row, role_row), start=start):
			if not bit:
				light.add((y, x))
			elif role == segno.consts.TYPE_DATA_DARK or (bubbles and role != segno.consts.TYPE_FINDER_PATTERN_DARK):
				data_dark.add((y, x))
			else:
				functional_dark.add((y, x))

	pieces = [board]
	if bubbles:
		pieces.extend(finder_corners(functional_dark, start, len(qr.matrix), dark_colors[0]))
	pieces.extend(pack(functional_dark, dark_colors[:1], RECTANGULAR_TILES))
	data_parts = ROUND_PARTS if bubbles else RECTANGULAR_TILES
	if bubbles and color_brightness(dark_colors[0]) > color_brightness(background):
		# Closed singles keep the centers of light modules bright in angled views.
		data_parts = (ROUND_2X2, (('98138', '4073'), 1, 1))
	pieces.extend(pack(data_dark, dark_colors, data_parts))
	if not bubbles:
		pieces.extend(pack(light, light_colors, RECTANGULAR_TILES))
	return qr, pieces
