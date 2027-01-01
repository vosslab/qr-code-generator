"""Pack QR modules into real, non-overlapping LEGO parts."""

import dataclasses
import math

import segno
import segno.consts

import response_code_lib.lego_catalog as lego_catalog


QUIET_ZONE = 4
BASEPLATES = (('3811', 32), ('4186', 48))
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
def choose_symbol(payload: str, background: str, fill: bool = True) -> tuple[segno.QRCode, Piece]:
	"""Choose the smallest available board and strongest correction that fits."""
	boards = [(part, side) for part, side in BASEPLATES if background in lego_catalog.AVAILABLE[part]]
	if not boards:
		raise ValueError(f'no supported LEGO baseplate is available in {background}')
	for part, side in boards:
		# Version v spans 17 + 4v studs. Fill leaves one and two blank studs.
		version = (side - 17) // 4 if fill else None
		for error in ('H', 'Q', 'M', 'L'):
			try:
				qr = segno.make_qr(payload, version=version, error=error, encoding='utf-8',
					eci=not payload.isascii(), boost_error=False)
			except segno.DataOverflowError:
				continue
			if fill or len(qr.matrix) + 2 * QUIET_ZONE <= side:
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
def finder_corners(cells: set[tuple[int, int]], start: int, side: int, color: str) -> list[Piece]:
	"""Round both the seven-stud frame and three-stud center of each finder."""
	part = next(tile for tile in ('25269', '98138', '3070b') if color in lego_catalog.AVAILABLE[tile])
	last = start + side - 7
	pieces = []
	for x, y in ((start, start), (last, start), (start, last)):
		for low, high in ((0, 6), (2, 4)):
			if low == 2 and color in lego_catalog.AVAILABLE['67095']:
				pieces.append(Piece('67095', color, x + 2, y + 2, 3, 3))
				cells.difference_update((y + j, x + i) for j in range(2, 5) for i in range(2, 5))
				continue
			macaroni = low == 0 and color in lego_catalog.AVAILABLE['27925']
			size = 2 if macaroni else 1
			end = high + 1 - size
			corners = ((low, low), (end, low), (end, end), (low, end))
			for turns, (dx, dy) in enumerate(corners):
				for row in range(y + dy, y + dy + size):
					for col in range(x + dx, x + dx + size):
						cells.discard((row, col))
				pieces.append(Piece('27925' if macaroni else part, color,
					x + dx, y + dy, size, size, turns))
	return pieces


#============================================
def data_words(qr: segno.QRCode) -> dict[tuple[int, int], int]:
	"""Map data cells to eight-bit codewords in QR zigzag order."""
	side = len(qr.matrix)
	roles = list(qr.matrix_iter(border=0, verbose=True))
	words = {}
	for stripe, right in enumerate(range(side - 1, 0, -2)):
		if right <= 6:
			right -= 1
		rows = range(side) if stripe % 2 else reversed(range(side))
		for y in rows:
			for x in (right, right - 1):
				# Segno includes the cell left of the upper-right format strip in that strip.
				if roles[y][x] in (segno.consts.TYPE_DATA_DARK, segno.consts.TYPE_DATA_LIGHT) or (y, x) == (8, side - 9):
					words[y, x] = len(words) // 8
	return words


#============================================
def merge_diagonals(
		dots: set[tuple[int, int]], free: set[tuple[int, int]], color: str, start: int,
) -> list[Piece]:
	"""Cover a diagonal pair with one arc when its other two studs are clear."""
	pieces = []
	if color not in lego_catalog.AVAILABLE['27925']:
		return pieces
	for y, x in sorted(free):
		block = {(y, x), (y + 1, x), (y, x + 1), (y + 1, x + 1)}
		if not block <= free:
			continue
		pair = block & dots
		if pair == {(y + 1, x), (y, x + 1)}:
			turn = 0
		elif pair == {(y, x), (y + 1, x + 1)}:
			turn = 1
		else:
			continue
		pieces.append(Piece('27925', color, start + x, start + y, 2, 2, turn))
		free.difference_update(block)
		dots.difference_update(pair)
	return pieces


#============================================
def bubble_pattern(
		payload: str, qr: segno.QRCode, color: str, start: int,
) -> tuple[segno.QRCode, list[Piece], set[tuple[int, int]]]:
	"""Match circular outlines before packing smaller bubbles into the remaining data."""
	words = data_words(qr)
	side = len(qr.matrix)
	# Version 3-H interleaves two equal blocks. Version 7-H can correct 13 words in any one block.
	groups = 2 if qr.version == 3 else 1
	limit = 9 if qr.error == 'H' else 0
	best = None
	for mask in range(8):
		candidate = segno.make_qr(payload, version=qr.version, error=qr.error, mask=mask,
			encoding='utf-8', eci=not payload.isascii(), boost_error=False)
		original = {(y, x) for y, x in words if candidate.matrix[y][x]}
		dots = original.copy()
		used = set()
		changed = set()
		rings = []
		inserts = []
		for size, part in ((6, '79393'), (4, '27925')):
			if color not in lego_catalog.AVAILABLE[part]:
				continue
			radius = size // 2
			outline = {(j, i) for j in range(size) for i in range(size)
				if radius - 1 <= math.hypot(i + .5 - radius, j + .5 - radius) < radius}
			# Full round tiles clear the inner curve only on the central four studs of a 6 x 6 ring.
			inner = ((2, 2), (2, 3), (3, 2), (3, 3)) if size == 6 and color in lego_catalog.AVAILABLE['98138'] else ()
			# Two positions in each quadrant touch the inner rim. Keep most of the hole open.
			edge = ()
			if size == 6 and color in lego_catalog.AVAILABLE['25269']:
				edge = ((1, 2), (2, 1), (1, 3), (2, 4), (3, 4), (4, 3), (3, 1), (4, 2))
			matches = []
			for y in range(side - size + 1):
				for x in range(side - size + 1):
					box = {(y + j, x + i) for j in range(size) for i in range(size)}
					if not box <= words.keys() or box & used:
						continue
					errors = (box & dots) ^ {(y + j, x + i) for j, i in outline}
					center = {(y + j, x + i) for j, i in inner} & dots
					quarters = [(i // 2, y + dy, x + dx) for i, (dy, dx) in enumerate(edge)
						if (y + dy, x + dx) in dots][:3]
					errors.difference_update((row, col) for _, row, col in quarters)
					errors.difference_update(center)
					if len(errors) <= (10 if size == 6 else 4):
						cost = {words[cell] for cell in errors}
						matches.append((len(cost), len(errors), y, x, cost, box, center, quarters))
			for _, _, y, x, cost, box, center, quarters in sorted(matches):
				if box & used or any(sum(w % groups == g for w in changed | cost) > limit for g in range(groups)):
					continue
				changed.update(cost)
				used.update(box)
				dots.difference_update(box)
				for turn, row, col in quarters:
					inserts.append(Piece('25269', color, start + col, start + row, 1, 1, turn))
				for row, col in sorted(center):
					inserts.append(Piece('98138', color, start + col, start + row, 1, 1))
				for turn, (dx, dy) in enumerate(((0, 0), (radius, 0), (radius, radius), (0, radius))):
					rings.append(Piece(part, color, start + x + dx, start + y + dy, radius, radius, turn))

		remaining = set()
		for required in (4, 3, 2):
			for y, x in sorted(dots):
				block = {(y, x), (y + 1, x), (y, x + 1), (y + 1, x + 1)}
				if not block <= words.keys() or block & used or len(block & dots) != required:
					continue
				cost = {words[cell] for cell in block - dots}
				if required == 2 and not cost <= changed:
					continue
				if any(sum(w % groups == g for w in changed | cost) > limit for g in range(groups)):
					continue
				changed.update(cost)
				used.update(block)
				remaining.update(block)
				dots.difference_update(block)
		rings.extend(merge_diagonals(dots, words.keys() - used, color, start))
		# Omit isolated dots only in codewords already changed by a bubble.
		singles = {cell for cell in dots if words[cell] not in changed}
		remaining.update(singles)
		score = (-sum(p.width == 3 for p in rings), len(singles) + len(inserts), len(changed))
		if best is None or score < best[0]:
			best = score, candidate, rings + inserts, original ^ remaining
	return best[1], best[2], best[3]


#============================================
def make_layout(
		payload: str, style: str, foreground: str | None, background: str | None, fill: bool = True,
		*, round_start: bool = False,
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

	qr, board = choose_symbol(payload, background, fill)
	start = (board.width - len(qr.matrix)) // 2
	pieces = [board]
	if bubbles and round_start and dark_colors[0] in lego_catalog.AVAILABLE['98138']:
		pieces.extend(Piece('98138', dark_colors[0], x, y, 1, 1)
			for y, row in enumerate(qr.matrix, start) for x, dark in enumerate(row, start) if dark)
		return qr, pieces
	flipped = set()
	if bubbles and fill:
		qr, rings, flipped = bubble_pattern(payload, qr, dark_colors[0], start)
		pieces.extend(rings)
	data_dark = set()
	functional_dark = set()
	light = set()
	roles = qr.matrix_iter(border=0, verbose=True)
	for y, (row, role_row) in enumerate(zip(qr.matrix, roles), start=start):
		for x, (bit, role) in enumerate(zip(row, role_row), start=start):
			if (y - start, x - start) in flipped:
				bit = not bit
			if not bit:
				light.add((y, x))
			elif role == segno.consts.TYPE_DATA_DARK or (bubbles and role != segno.consts.TYPE_FINDER_PATTERN_DARK):
				data_dark.add((y, x))
			else:
				functional_dark.add((y, x))

	if bubbles:
		pieces.extend(finder_corners(functional_dark, start, len(qr.matrix), dark_colors[0]))
	frame_parts = RECTANGULAR_TILES
	if bubbles and dark_colors[0] not in lego_catalog.AVAILABLE['3070b']:
		frame_parts += ((('98138',), 1, 1),)
	pieces.extend(pack(functional_dark, dark_colors[:1], frame_parts))
	data_parts = RECTANGULAR_TILES
	if bubbles:
		# Prefer hollow rings and round tiles when the selected color supports them.
		color = dark_colors[0]
		large = ('15535',) if color in lego_catalog.AVAILABLE['15535'] else ('14769', '4032')
		small = ('98138',) if color in lego_catalog.AVAILABLE['98138'] else ('3070b',)
		data_parts = ((large, 2, 2), (small, 1, 1))
	pieces.extend(pack(data_dark, dark_colors, data_parts))
	if not bubbles:
		pieces.extend(pack(light, light_colors, RECTANGULAR_TILES))
	return qr, pieces
