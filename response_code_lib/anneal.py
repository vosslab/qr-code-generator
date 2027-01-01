"""Search LEGO Bubbles layouts by exchanging whole tiles."""

import math
import functools
import dataclasses
import random
import itertools
import collections
import collections.abc

import segno

import response_code_lib.hybrid as hybrid
import response_code_lib.lego_catalog as lego_catalog
import response_code_lib.lego_mosaic as mosaic


# Index each diameter's bonuses by the number of quarter arcs present.
MACARONI = ('27925', '79393', '27507', '24599')
MAX_BARS = 6
SINGLE_COST = 2
PATH_BONUS = (0, 0, 4, 9, 16, 25, 36)
RING_BONUSES = {10: (0, 0, 4, 8, 15), 8: (0, 0, 4, 8, 15), 6: (0, 0, 3, 6, 10), 4: (0, 0, 2, 3, 5)}


@dataclasses.dataclass(frozen=True)
class Weights:
	"""Soft preferences in weighted piece units."""
	join: int = 2
	corner: int = 5
	line: int = 1
	ring: int = 1
	arrow: int = 0
	splat: int = 0
	large_corner: int = 2


PROFILES = {
	'balanced': Weights(),
	'flow': Weights(join=5),
	'bubbles': Weights(ring=2),
	'minimalist': Weights(join=1),
	'geometric': Weights(arrow=2, line=2),
	'organic': Weights(join=3, splat=2),
}


#============================================
def arc_center(piece: mosaic.Piece) -> tuple[int, int]:
	"""Locate the center shared by matching quarters."""
	cx = piece.x + (piece.width if piece.turns in (0, 3) else 0)
	cy = piece.y + (piece.height if piece.turns in (0, 1) else 0)
	return cx, cy


#============================================
def features(piece: mosaic.Piece, stride: int) -> tuple[int, int, int, int]:
	"""Encode singles, reserved cells, visible centers and arc ends as bit sets."""
	if piece.width == piece.height == 1:
		bit = 1 << (piece.y * stride + piece.x)
		return bit, 0, bit, 0
	reserved = sum(1 << (y * stride + x) for y, x in footprint(piece))
	visible = sum(1 << (y * stride + x) for y, x in coverage(piece, 0))
	ends = 0
	if piece.part in MACARONI:
		# Each end lies on a stud edge. Separate horizontal and vertical edges.
		x, y = arc_center(piece)
		row = piece.y if y > piece.y else y + piece.height - 1
		col = piece.x if x > piece.x else x + piece.width - 1
		ends = (1 << (2 * (row * stride + x))) | (1 << (2 * (y * stride + col) + 1))
		if piece.part == '24599':
			# Two-stud-wide ends only join other wide ends.
			ends <<= 2 * stride * stride
	return 0, reserved, visible, ends


#============================================
def pattern_cost(state: tuple[int, int, int, int], stride: int, weights: Weights) -> int:
	"""Count local patterns in parallel. Each row has a blank bit to prevent wraparound."""
	singles, blocked, _, ends = state
	dots = singles & ~blocked
	# Count each pair once, then charge one point to each of its two singles.
	adjacent = sum((singles & (singles >> shift)).bit_count()
		for shift in (1, stride - 1, stride, stride + 1))
	pair = dots & (dots >> 1)
	column = dots & (dots >> stride)
	lines = (pair & (pair >> 2)).bit_count() + (column & (column >> (2 * stride))).bit_count()
	# One row of two and one row of exactly one, with the fourth cell free.
	one = (dots ^ (dots >> 1)) & ~(blocked | (blocked >> 1))
	corners = ((pair & (one >> stride)) | (one & (pair >> stride))).bit_count()
	return (2 * adjacent + weights.corner * corners + weights.line * lines
		+ weights.join * (ends.bit_count() // 2))


#============================================
def symmetry_bonus(pieces: list[mosaic.Piece], side: int) -> int:
	"""Reward distant counterparts across board axes, diagonals or a half turn."""
	seen = set()
	bonus = 0
	for piece in pieces:
		x, y = piece.x, piece.y
		mx, my = side - piece.width - x, side - piece.height - y
		arc = piece.part in MACARONI
		t = piece.turns if arc else 0
		# A pair on an axis can match more than one transformation.
		matches = {(mx, y, t ^ 1), (x, my, t ^ 3), (mx, my, t ^ 2),
			(y, x, -t % 4), (my, mx, (2 - t) % 4)}
		if not arc:
			matches = {(u, v, 0) for u, v, _ in matches}
		for u, v, turn in matches:
			if (piece.part, u, v, turn) in seen and 4 * max(abs(x - u), abs(y - v)) >= side:
				bonus += 2 if piece.part == '15535' else 4
		seen.add((piece.part, x, y, t))
	return bonus


#============================================
def landmarks(pieces: collections.abc.Iterable[mosaic.Piece]) -> tuple:
	"""Represent round tiles, domes and completed rings by center and diameter."""
	circles = []
	arcs = collections.Counter()
	for p in pieces:
		if p.part in ('15535', '65138'):
			circles.append((p.x + p.width // 2, p.y + p.height // 2, p.width))
		elif p.part in MACARONI:
			arcs[(*arc_center(p), 2 * p.width)] += 1
	return tuple(circles) + tuple(key for key, count in arcs.items() if count == 4)


#============================================
@functools.lru_cache(maxsize=4096)
def circle_border(x: int, y: int, diameter: int, stride: int) -> int:
	"""Mask the one-stud border outside the bounding square, clipped to the board."""
	r = diameter // 2
	return sum(1 << (row * stride + col)
		for row in range(max(0, y - r - 1), min(stride - 1, y + r + 1))
		for col in range(max(0, x - r - 1), min(stride - 1, x + r + 1))
		if not (x - r <= col < x + r and y - r <= row < y + r))


#============================================
def visual_bonuses(state: tuple, stride: int, circles: tuple) -> dict[str, int]:
	"""Bound each reward so a single repeated motif cannot dominate the score."""
	singles, _, visible, _ = state
	side = stride - 1
	quadrants = [0] * 4
	# Double the row pitch so a diagonal shift cannot wrap onto the next row.
	pitch = 2 * stride
	centers = {}
	rhythm = 0
	small = border = largest = 0
	for x, y, diameter in circles:
		quadrants[(2 * x >= side) + 2 * (2 * y >= side)] += diameter
		if diameter == 2:
			small |= 1 << ((y - 1) * stride + x - 1)
		else:
			largest = max(largest, diameter)
			border |= circle_border(x, y, diameter, stride)
		centers[diameter] = centers.get(diameter, 0) | (1 << (y * pitch + x))
	for diameter, bits in centers.items():
		if bits.bit_count() < 3:
			continue
		for direction in (1, pitch, pitch - 1, pitch + 1):
			for d in range(diameter, side // 2 + 1):
				pairs = bits & (bits >> (direction * d))
				if pairs:
					rhythm += (pairs & (pairs >> (direction * d))).bit_count()
	neighbors = 0
	for shift in (1, stride - 1, stride, stride + 1):
		neighbors |= (singles << shift) | (singles >> shift)
	isolated = singles & ~neighbors
	touching = border | (border >> 1)
	contrast = (border & isolated).bit_count() + (small & (touching | (touching >> stride))).bit_count()
	return {
		'hierarchy': largest if small or isolated else 0,
		'space': 8 * (border & ~visible).bit_count() // max(1, border.bit_count()),
		'rhythm': min(10, 2 * rhythm),
		'contrast': min(8, 2 * contrast),
		'balance': 8 * min(quadrants) // max(1, max(quadrants)),
	}


#============================================
def composition_cost(parts: collections.abc.Iterable[tuple[mosaic.Piece, int]], stride: int, unmatched: int) -> int:
	"""Score whole connected curves, size variety and repeated motifs."""
	paths = {}
	seen = set()
	zones = set()
	repeated = collections.Counter()
	anchors = set()
	curves = []
	cost = 0
	for piece, ends in parts:
		part = piece.part
		# An isolated arc has both ends in the layout's unmatched endpoint mask.
		if ends and ends & unmatched == ends:
			cost += 2
			continue
		seen.add(part)
		if ends or part in ('15535', '65138'):
			curves.append(piece)
		if ends:
			# Index open paths by both ends. Replace their bonuses as paths join.
			left = ends & -ends
			right = ends ^ left
			size = 1
			if left in paths:
				left, count = paths.pop(left)
				del paths[left]
				cost += PATH_BONUS[min(6, count)]
				size += count
			if right in paths:
				right, count = paths.pop(right)
				del paths[right]
				cost += PATH_BONUS[min(6, count)]
				size += count
			if left != right:
				paths[left] = (right, size)
				paths[right] = (left, size)
			cost -= PATH_BONUS[min(6, size)]
		if part == '65138' or (ends and piece.width >= 3):
			zones.add(((2 * piece.x + piece.width) // (stride - 1),
				(2 * piece.y + piece.height) // (stride - 1)))
		if part in ('27263', '3396'):
			repeated[part] += 1
			anchors.add((part, piece.turns, piece.x, piece.y))
	for part, turn, x, y in anchors:
		cost += ((part, turn, x + 2, y) in anchors) + ((part, turn, x, y + 2) in anchors)
	cost += sum(n * (n - 1) // 64 for n in repeated.values())
	if '65138' in seen:
		cost -= 8
	if len(seen.intersection(MACARONI)) >= 3:
		cost -= 10
	cost -= 2 * max(0, len(zones) - 1)
	return cost - symmetry_bonus(curves, stride - 1)


#============================================
def toggle_features(state: tuple, changes: collections.abc.Iterable[tuple]) -> tuple:
	"""Toggle changed tiles. Shared arc ends cancel, including reverse curves."""
	singles, blocked, visible, ends = state
	for a, b, c, d in changes:
		singles ^= a
		blocked ^= b
		visible ^= c
		ends ^= d
	return singles, blocked, visible, ends


#============================================
def footprint(piece: mosaic.Piece) -> tuple[tuple[int, int], ...]:
	"""Reserve the studs crossed by the splat's lobes as well as its 2 x 2 center."""
	cells = [(y, x) for y in range(piece.y, piece.y + piece.height)
		for x in range(piece.x, piece.x + piece.width)]
	if piece.part == '24599':
		cx, cy = arc_center(piece)
		cells = [(y, x) for y, x in cells if math.hypot(abs(x + .5 - cx) + .5, abs(y + .5 - cy) + .5) > 3]
	if piece.part == '80677':
		for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (-1, 2), (0, -1), (0, 2), (2, 0), (2, 1)):
			for _ in range(piece.turns):
				dy, dx = dx, 1 - dy
			cells.append((piece.y + dy, piece.x + dx))
	return tuple(cells)


#============================================
def coverage(piece: mosaic.Piece, start: int) -> set[tuple[int, int]]:
	"""Return QR cell centers under plastic, excluding the holes in macaroni arcs."""
	cells = set()
	r = piece.width
	inner = 3 if piece.part == '24599' else r - 1
	cx, cy = arc_center(piece)
	for y in range(piece.y, piece.y + piece.height):
		for x in range(piece.x, piece.x + piece.width):
			if piece.part == '65138' and math.hypot(x - piece.x - 1.5, y - piece.y - 1.5) > 2:
				continue
			if piece.part == '3396' and (x - piece.x + y - piece.y) % 2 != piece.turns:
				continue
			if piece.part in MACARONI and not inner <= math.hypot(x + .5 - cx, y + .5 - cy) < r:
				continue
			if piece.part in ('14719', '27263') and abs(x + .5 - cx) < 1 and abs(y + .5 - cy) < 1:
				continue
			cells.add((y - start, x - start))
	return cells


#============================================
def replacements(
		side: int, color: str, start: int,
) -> list[tuple[mosaic.Piece, ...]]:
	"""Offer whole patches, including expensive dots that can undo an earlier merge."""
	patches = []
	for y, x in itertools.product(range(side), repeat=2):
		if color in lego_catalog.AVAILABLE['98138']:
			patches.append((mosaic.Piece('98138', color, x + start, y + start, 1, 1),))
		if color in lego_catalog.AVAILABLE['25269']:
			turn = (x + y) % 4
			patches.append((mosaic.Piece('25269', color, x + start, y + start, 1, 1, turn),))
		for width, height, part in (
				(4, 1, '2431'), (1, 4, '2431'), (2, 2, '15535'), (2, 2, '3396'), (2, 2, '80677'),
				(2, 2, '14719'), (2, 2, '27263'), (2, 2, '27925'), (3, 3, '79393'),
				(4, 4, '27507'), (4, 4, '65138'), (5, 5, '24599')):
			if color not in lego_catalog.AVAILABLE[part]:
				continue
			if y + height > side or x + width > side:
				continue
			if part in ('3396', '80677', '14719', '27263'):
				if part == '80677' and (min(x, y) == 0 or max(x, y) + 2 >= side):
					continue
				for turn in range(2 if part == '3396' else 4):
					patches.append((mosaic.Piece(part, color, x + start, y + start, 2, 2, turn),))
				continue
			if part in ('15535', '2431', '65138'):
				patches.append((mosaic.Piece(part, color, x + start, y + start, width, height),))
				continue
			size = width
			for turn in range(4):
				patches.append((mosaic.Piece(part, color, x + start, y + start, size, size, turn),))
			if y + 2 * size <= side and x + 2 * size <= side:
				corners = ((0, 0), (size, 0), (size, size), (0, size))
				patches.append(tuple(mosaic.Piece(part, color, start + x + dx, start + y + dy,
					size, size, turn) for turn, (dx, dy) in enumerate(corners)))
	return patches


#============================================
MOVES = (
	"grow", "grow_repair", "pivot", "scatter", "pair", "burst", "trade", "trade_three",
	"repair", "row", "column", "diagonal", "adjacent", "opposite", "three", "ring",
	"rotate", "slide", "diagonal_slide", "resize", "round", "neighbor", "cluster",
)


#============================================
def scramble(
		rng: random.Random, patches: list[tuple[int, ...]], rings: list[tuple[int, ...]],
		boxes: list[tuple], occupied: dict, repairs: list, dots: dict,
		active: set[int], arcs_by_cell: dict, anchored: dict,
) -> tuple[set[int], set[int]]:
	"""Trade several regions atomically, then scan the combined result."""
	move = rng.choice(MOVES)
	patch = rng.choice(patches)
	if move in ("grow", "grow_repair", "pivot", "scatter"):
		# Grow a single tile into an arc, or pivot around a shared stud.
		current = tuple(active)
		for _ in range(12):
			source = boxes[rng.choice(current)]
			if not source or (move.startswith("grow") and len(source) != 1):
				continue
			options = arcs_by_cell.get(rng.choice(source))
			if options:
				patch = (rng.choice(options),)
				break
	elif move in ("adjacent", "opposite", "three", "ring") and rings:
		ring = rng.choice(rings)
		k = rng.randrange(4)
		if move == "opposite":
			patch = ring[k % 2::2]
		else:
			count = {"adjacent": 2, "three": 3, "ring": 4}[move]
			patch = (ring[k:] + ring[:k])[:count]
	elif move in ("rotate", "slide", "diagonal_slide", "resize", "round"):
		current = tuple(active)
		for _ in range(10):
			i = rng.choice(current)
			if len(boxes[i]) < 4:
				continue
			y, x = boxes[i][0]
			part = MACARONI[math.isqrt(len(boxes[i])) - 2]
			if len(boxes[i]) > 16:
				part = '24599'
				x = min(col for _, col in boxes[i])
			if move == "slide":
				dy, dx = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
				y, x = y + dy, x + dx
			elif move == "diagonal_slide":
				y += rng.choice((-1, 1))
				x += rng.choice((-1, 1))
			elif move == "resize":
				part = rng.choice([other for other in MACARONI if other != part])
			elif move == "round":
				part = '15535'
			options = anchored.get((y, x, part))
			if options:
				patch = (options[0] if move == "round" else rng.choice(options),)
				break
	add = set(patch)
	area = {cell for i in add for cell in boxes[i]}
	if move in ("neighbor", "cluster"):
		# Pack random arcs around the seed without crossing its footprint.
		y, x = boxes[patch[0]][0]
		for _ in range(12):
			cell = y + rng.randint(-2, 3), x + rng.randint(-2, 3)
			options = arcs_by_cell.get(cell)
			if options:
				i = rng.choice(options)
				if area.isdisjoint(boxes[i]):
					add.add(i)
					area.update(boxes[i])
					if move == "neighbor":
						break
	elif move in ("pair", "burst"):
		# Scatter unrelated patches across the board.
		for other in rng.choices(patches, k=1 if move == "pair" else 4):
			footprint = {cell for i in other for cell in boxes[i]}
			if area.isdisjoint(footprint):
				add.update(other)
				area.update(footprint)
	elif move in ("trade", "trade_three", "repair"):
		if move == "repair":
			add.clear()
			area.clear()
		count = 1 if move == "trade" else min(3, len(repairs))
		for group in rng.sample(repairs, count):
			area.update(group)
	elif move in ("row", "column", "diagonal"):
		# Cut a horizontal, vertical or diagonal strip through the current layout.
		y, x = boxes[patch[0]][0]
		dy, dx = {"row": (0, 1), "column": (1, 0), "diagonal": (1, rng.choice((-1, 1)))}[move]
		area.update((y + n * dy, x + n * dx) for n in range(-3, 4))
	drop = {j for cell in area for j in occupied.get(cell, ())}
	if move != "grow":
		# Rebuild displaced dark cells outside the new pieces, sometimes leaving holes.
		area.update(cell for i in drop for cell in boxes[i])
		for i in add:
			area.difference_update(boxes[i])
		for cell in area:
			if cell in dots and (move != "scatter" or rng.random() < .5):
				add.add(dots[cell])
	return add, drop


#============================================
def proposal(
		rng: random.Random, active: set[int], toggles: list[int], patches: list[tuple[int, ...]],
		boxes: list[tuple], occupied: dict[tuple[int, int], set[int]],
		repairs: list[list[tuple[int, int]]], dots: dict[tuple[int, int], int],
) -> tuple[set[int], set[int]]:
	"""Remove the full footprint of conflicting pieces before testing a patch."""
	kind = rng.randrange(12) if patches else 0
	if kind < 3:
		i = rng.choice(toggles)
		if i in active:
			return set(), {i}
		if not patches:
			return {i}, set()
		patch = (i,)
	else:
		patch = rng.choice(patches)
	area = {cell for i in patch for cell in boxes[i]}
	if kind == 3 and repairs:
		# Restore one whole codeword, including its empty cells.
		area = set(rng.choice(repairs))
	drop = {j for cell in area for j in occupied[cell]}
	if kind == 4:
		# Erase an entire footprint, even a perfectly good ring.
		return set(), drop
	if kind in (3, 5) and dots:
		# Split the displaced pieces back into the original pattern of dots.
		area.update(cell for i in drop for cell in boxes[i])
		add = {dots[cell] for cell in area if cell in dots}
		drop.update(j for cell in area if cell in dots for j in occupied[cell])
	else:
		add = set(patch)
		if kind == 6:
			# Sacrifice an unrelated tile in the same move.
			drop.add(rng.choice(toggles))
	return add - active, (drop & active) - add


#============================================
def bar_penalty(count: int) -> int:
	"""Each additional pair of bars costs one more per bar."""
	pairs = count // 2
	return pairs * (pairs - 1) + (count - 2 * pairs) * pairs


#============================================
def piece_cost(piece: mosaic.Piece, single_cost: int, weights: Weights) -> int:
	"""Include the arc credit balanced by unmatched ends in pattern_cost."""
	if piece.width == piece.height == 1:
		return single_cost
	cost = 1 - weights.join if piece.part in MACARONI else 1
	if piece.part == '24599':
		cost -= weights.large_corner
	elif piece.part == '3396':
		cost -= weights.arrow
	elif piece.part == '80677':
		cost -= weights.splat
	return cost


#============================================
def layout_cost(layout: list[mosaic.Piece], single_cost: int, weights: Weights) -> int:
	"""Compute the absolute local optimizer objective, including the baseplate."""
	stride = layout[0].width + 1
	state = toggle_features((0, 0, 0, 0), (features(p, stride) for p in layout[1:]))
	cost = sum(piece_cost(p, single_cost, weights) for p in layout)
	cost += bar_penalty(sum(p.part == '2431' for p in layout))
	cost += composition_cost(((p, features(p, stride)[3]) for p in layout[1:]), stride, state[3])
	cost -= sum(visual_bonuses(state, stride, landmarks(layout)).values())
	arcs = collections.Counter((2 * p.width, arc_center(p)) for p in layout if p.part in MACARONI)
	bonus = sum(RING_BONUSES[d][n] for (d, center), n in arcs.items())
	return cost + pattern_cost(state, stride, weights) - weights.ring * bonus


#============================================
def compact_singles(
		lines: dict, squares: dict, occupied: dict, boxes: list[tuple], anchored: dict,
) -> tuple[set[int], set[int]] | None:
	"""Give corners and diagonals first choice of shared singles."""
	while squares:
		(y, x), _ = squares.popitem()
		# A macaroni's inner corner in each of its four rotations.
		corners = ((y + 1, x + 1), (y + 1, x), (y, x), (y, x + 1))
		drop = set().union(*(occupied[cell] for cell in corners))
		if len(drop) < 2 or any(len(boxes[i]) != 1 for i in drop):
			continue
		if len(drop) == 2:
			options = anchored.get((y, x, '3396'))
			if options:
				for turn in (0, 1):
					if occupied[corners[turn]] and occupied[corners[turn + 2]]:
						return {options[turn]}, drop
		elif len(drop) == 4:
			options = anchored.get((y, x, '15535'))
			if options:
				return {options[0]}, drop
		else:
			options = anchored.get((y, x, '27925'))
			if options:
				turn = next(k for k, cell in enumerate(corners) if not occupied[cell])
				return {options[turn]}, drop
	while lines:
		i, _ = lines.popitem()
		drop = set().union(*(occupied[cell] for cell in boxes[i]))
		if len(drop) == 4 and all(len(boxes[j]) == 1 for j in drop):
			return {i}, drop
	return None


#============================================
def merge_straights(pieces: list[mosaic.Piece]) -> list[mosaic.Piece]:
	"""Replace four singles while part 2431 is still in stock."""
	remaining = MAX_BARS - sum(p.part == '2431' for p in pieces)
	if remaining <= 0:
		return pieces.copy()
	singles = {(p.y, p.x): p for p in pieces if p.width == p.height == 1
		and p.color in lego_catalog.AVAILABLE['2431']}
	# A dot inside an arc can fit where a rectangular tile cannot.
	for p in pieces[1:]:
		if p.part in MACARONI or p.part == '80677':
			for cell in footprint(p):
				singles.pop(cell, None)
	removed = set()
	lines = []
	for y, x in sorted(singles):
		if len(lines) == remaining:
			break
		if (y, x) not in singles:
			continue
		color = singles[y, x].color
		for dy, dx in ((0, 1), (1, 0)):
			run = [(y + dy * i, x + dx * i) for i in range(4)]
			if all(cell in singles and singles[cell].color == color for cell in run):
				removed.update(singles.pop(cell) for cell in run)
				lines.append(mosaic.Piece('2431', color, x, y, 1 + 3 * dx, 1 + 3 * dy))
				break
	return [p for p in pieces if p not in removed] + lines


#============================================
def merge_groups(pieces: list[mosaic.Piece], corner: str, rng: random.Random | None = None) -> list[mosaic.Piece]:
	"""Pack disjoint groups of round singles together before trying individual swaps."""
	dots = {(p.y, p.x): p for p in pieces[1:] if p.part == '98138'}
	blocked = {cell for p in pieces[1:] if p.part != '98138' for cell in footprint(p)}
	groups = []
	for y, x in sorted({(y, x - dx) for y, x in dots for dx in (0, 1)}):
		cells = ((y + 1, x + 1), (y + 1, x), (y, x), (y, x + 1))
		if not blocked.isdisjoint(cells):
			continue
		filled = [k for k, cell in enumerate(cells) if cell in dots]
		if len(filled) == 4:
			part, turn = '15535', 0
		elif len(filled) == 3 and corner:
			part, turn = corner, next(k for k in range(4) if k not in filled)
		elif filled in ([0, 2], [1, 3]):
			part, turn = '3396', filled[0]
		else:
			continue
		color = dots[cells[filled[0]]].color
		if color in lego_catalog.AVAILABLE[part] and all(dots[cells[k]].color == color for k in filled):
			groups.append((len(filled), cells, mosaic.Piece(part, color, x, y, 2, 2, turn)))
	removed = set()
	added = []
	if rng is not None:
		rng.shuffle(groups)
	for _, cells, tile in sorted(groups, key=lambda group: -group[0]):
		if blocked.isdisjoint(cells):
			blocked.update(cells)
			removed.update(dots[cell] for cell in cells if cell in dots)
			added.append(tile)
	return [p for p in pieces if p not in removed] + added


#============================================
def recoveries(
		qr: segno.QRCode, pieces: list[mosaic.Piece], original: list[mosaic.Piece],
) -> collections.abc.Iterator[list[mosaic.Piece]]:
	"""Restore missing dark studs, starting with singles removed during the search."""
	start = (pieces[0].width - len(qr.matrix)) // 2
	color = original[1].color
	if color not in lego_catalog.AVAILABLE['98138']:
		return
	# Reserve whole footprints, including the gaps inside arcs.
	occupied = {cell for p in pieces[1:] for cell in footprint(p)}
	missing = {(y, x) for y, row in enumerate(qr.matrix, start)
		for x, bit in enumerate(row, start) if bit} - occupied
	singles = {(p.y, p.x) for p in original[1:] if p.width == p.height == 1}
	restored = list(pieces)
	for count, (y, x) in enumerate(sorted(missing & singles) + sorted(missing - singles), 1):
		restored.append(mosaic.Piece('98138', color, x, y, 1, 1))
		# Try one dot first, then double the batch to limit expensive renders.
		if count == len(missing) or count.bit_count() == 1:
			yield merge_straights(restored)


#============================================
def candidates(
		qr: segno.QRCode, pieces: list[mosaic.Piece],
		*, prefer_rings: bool = False, single_cost: int | None = None, rounds: int = 6,
		weights: Weights = PROFILES['balanced'], random_seed: int = 0,
		readable: collections.abc.Callable[[list[mosaic.Piece]], bool] | None = None,
		refinement_rounds: int | None = None,
) -> list[list[mosaic.Piece]]:
	"""Anneal whole-piece edits. The browser uses only the original tile toggles."""
	if single_cost is None:
		single_cost = SINGLE_COST if prefer_rings else 1
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = mosaic.data_words(qr)
	dark = {(y, x) for y, row in enumerate(qr.matrix) for x, bit in enumerate(row) if bit}
	tiles = list(pieces)
	original = len(tiles)
	toggles = list(range(1, original))
	patches = []
	finder_move = None
	group_moves = []
	rng = random.Random(random_seed)
	streams = [random.Random(rng.getrandbits(64)) for _ in hybrid.TEMPERATURES] if readable else []
	if prefer_rings and toggles:
		if all(p.part == '98138' for p in pieces[1:]):
			color = pieces[1].color
			roles = qr.matrix_iter(border=0, verbose=True)
			cells = {(y, x) for y, row in enumerate(roles, start) for x, role in enumerate(row, start)
				if role == segno.consts.TYPE_FINDER_PATTERN_DARK}
			drop = {i for i in toggles if (tiles[i].y, tiles[i].x) in cells}
			frames = mosaic.finder_corners(cells, start, len(qr.matrix), color)
			frames.extend(mosaic.pack(cells, (color,), mosaic.RECTANGULAR_TILES + ((('98138',), 1, 1),)))
			tiles.extend(frames)
			finder_move = set(range(original, len(tiles))), drop
		indices = {piece: i for i, piece in enumerate(tiles)}
		for patch in replacements(len(qr.matrix), tiles[toggles[0]].color, start):
			for piece in patch:
				if piece not in indices:
					indices[piece] = len(tiles)
					tiles.append(piece)
			patches.append(tuple(indices[piece] for piece in patch))
		if finder_move:
			framed = [tile for i, tile in enumerate(tiles[:original]) if i not in finder_move[1]] + frames
			# Offer complete groups early, before destructive moves erase the dots.
			corners = [''] + [part for part in ('27925', '27263', '14719') if color in lego_catalog.AVAILABLE[part]]
			for n in range(rounds if readable else (rounds + 1) // 2):
				stream = streams[n % len(streams)] if readable else rng
				packed = merge_groups(framed, corners[n % len(corners)], stream)
				if stream.randrange(2):
					packed = merge_straights(packed)
				for tile in packed:
					if tile not in indices:
						indices[tile] = len(tiles)
						tiles.append(tile)
				move = ({indices[t] for t in set(packed) - set(framed)},
					{indices[t] for t in set(framed) - set(packed)})
				group_moves.append(move)
	boxes = []
	rings = {}
	arcs_by_cell = collections.defaultdict(list)
	anchored = collections.defaultdict(list)
	costs = []
	stride = pieces[0].width + 1
	masks = []
	for i, piece in enumerate(tiles):
		boxes.append(footprint(piece) if i else ())
		if prefer_rings:
			costs.append(piece_cost(piece, single_cost, weights))
			masks.append(features(piece, stride) if i else (0, 0, 0, 0))
		else:
			costs.append(single_cost if piece.width == piece.height == 1 else 1)
		if prefer_rings and piece.part in MACARONI:
			rings[i] = (2 * piece.width, arc_center(piece))
			for y, x in coverage(piece, start):
				arcs_by_cell[y + start, x + start].append(i)
	repairs = collections.defaultdict(list)
	dots = {}
	if patches:
		for cell, word in words.items():
			repairs[word].append((cell[0] + start, cell[1] + start))
		for i, tile in enumerate(tiles):
			if tile.part == '98138' and (tile.y - start, tile.x - start) in dark:
				dots[tile.y, tile.x] = i
	repair_groups = [repairs[i] for i in range(len(repairs))]
	full_rings = [patch for patch in patches if len(patch) == 4]
	initial = frozenset(range(original))
	finalists = {initial: 0}
	original_patches = []
	lines_by_cell = collections.defaultdict(list)
	lines = []
	for patch in patches:
		i = patch[0]
		if tiles[i].part == '2431':
			lines.append(i)
			for cell in boxes[i]:
				lines_by_cell[cell].append(i)
		if len(patch) == 1 and len(boxes[i]) > 1:
			anchored[tiles[i].y, tiles[i].x, tiles[i].part].append(i)
		if tiles[i].part != "25269":
			original_patches.append(patch)
	squares = list(dict.fromkeys((y, x) for y, x, part in anchored if part in ('15535', '27925', '3396')))
	bars = {i for i, tile in enumerate(tiles) if tile.part == '2431'}
	motifs = {i: (tiles[i], mask[3]) for i, mask in enumerate(masks)
		if mask[3] or tiles[i].part in ('27263', '3396', '65138', '15535')}
	# Give large parts a chance before smaller merges consume the dense patches.
	large = [i for i, tile in enumerate(tiles) if tile.part in ('24599', '65138', '27507')]
	small_rings = [patch for patch in full_rings if tiles[patch[0]].part == '27925']
	if finder_move:
		data = sum(masks[i][0] for i in toggles if i not in finder_move[1])
		large.sort(key=lambda i: (masks[i][2] & data).bit_count() / masks[i][2].bit_count(), reverse=True)
		small_rings.sort(key=lambda patch: sum((masks[i][2] & data).bit_count() for i in patch),
			reverse=True)
	seeds = []
	population = hybrid.Population(rng, finalists, tiles, rings)
	checked = set()
	refinements = rounds if refinement_rounds is None else refinement_rounds
	work = collections.deque((i, None) for i in range(rounds + (refinements if patches else 0)))
	while work:
		index, child = work.popleft()
		explore = index >= rounds
		method = None
		seed = initial
		if child:
			slot, seed, exchange = child
			heat = hybrid.TEMPERATURES[slot]
			method = 'cross'
		elif explore and readable:
			slot, seed, heat, method = population.start(index - rounds)
			if (index - rounds) % 4 == 0:
				first = ((index - rounds) // 4) % len(streams)
				pair = hybrid.crossover(population, first, len(qr.matrix), start, boxes, costs, bars, MAX_BARS, dots)
				for offset, (parent, move) in enumerate(pair):
					target = (first + offset) % len(streams)
					work.appendleft((index, (target, parent, move)))
		elif explore:
			seed = seeds[(index - rounds) % len(seeds)]
		elif readable:
			slot = index % len(streams)
		if readable:
			rng = streams[slot]
		# Scan a variable-length chain so interacting edits can pass together.
		remaining = rng.choice((1, 1, 2, 3, 5, 8)) if readable else None
		if readable and not explore and finder_move:
			remaining = 1 if index == 0 else rng.choice((2, 3, 3, 4, 6))
		steps = (120 if patches else 40) * len(toggles)
		active = set(seed)
		if prefer_rings:
			bar_count = len(bars & active)
			state = toggle_features((0, 0, 0, 0), (masks[i] for i in seed))
			penalty = pattern_cost(state, stride, weights)
			design = {i for i in seed if i in motifs}
			composition = composition_cost(map(motifs.__getitem__, design), stride, state[3])
			circles = landmarks(tiles[i] for i in design)
			visual = sum(visual_bonuses(state, stride, circles).values())
		best = seed
		next_snapshot = 1
		arcs = collections.Counter(rings[i] for i in seed if i in rings)
		occupied = collections.defaultdict(set)
		for i in seed:
			for cell in boxes[i]:
				occupied[cell].add(i)
		gain = best_gain = finalists[seed]
		rng.shuffle(lines)
		pending_lines = dict.fromkeys(lines)
		rng.shuffle(squares)
		pending_squares = dict.fromkeys(squares)
		hop = method == 'rebuild'
		if child:
			remaining += 1
		for step in range(steps):
			progress = step / steps
			if readable:
				progress = (index - rounds + progress) / refinements if explore else (index + progress) / rounds
			cooling = .02 ** progress
			match = None
			# Give disruptive moves time to interact before greedily rebuilding groups.
			if child and step == 0:
				match = exchange
			elif hop and step == 0:
				patch = (rng.choice(large),) if large and rng.randrange(2) else rng.choice(patches)
				match = hybrid.region(rng, patch, boxes, occupied, dots, active)
				area = {cell for i in match[0] | match[1] for cell in boxes[i]}
				pending_lines = {i: None for i in lines if not area.isdisjoint(boxes[i])}
				pending_squares = {p: None for p in squares if p in area}
			elif hop:
				match = compact_singles(pending_lines, pending_squares, occupied, boxes, anchored)
				if not match:
					break
			elif step == 0 and not explore and finder_move and (readable or index % 2 == 0):
				match = finder_move
			elif step == 1 and not explore and group_moves and finder_move[0] <= active:
				match = group_moves[index if readable else index // 2]
				if readable and index % 2 and match[0]:
					add = set(rng.sample(sorted(match[0]), rng.randint(1, len(match[0]))))
					match = add, {j for i in add for cell in boxes[i] for j in occupied[cell]}
			elif small_rings and ((step == 2 and not explore and index % 4 == 0)
					or (method == 'ring' and step == 0)):
				# Trade the whole area in one move, including earlier small merges.
				ring = set(small_rings[(index // 4) % len(small_rings)])
				covered = {j for i in ring for cell in boxes[i] for j in occupied[cell]}
				match = ring - active, covered - ring
			elif finder_move and large and ((step == 2 and not explore and index % 4 == 2)
					or (method == 'large' and step == 0)):
				i = large[(index // 4) % len(large)]
				if i not in active:
					match = {i}, {j for cell in boxes[i] for j in occupied[cell]}
			elif (pending_lines or pending_squares) and (method == 'compact' or
					(method != 'swap' and (index == 0 or rng.random() > cooling))):
				match = compact_singles(pending_lines, pending_squares, occupied, boxes, anchored)
			if match:
				add, drop = match
			elif explore and rng.randrange(4):
				add, drop = scramble(rng, patches, full_rings, boxes, occupied, repair_groups,
					dots, active, arcs_by_cell, anchored)
				add, drop = add - active, drop - add
			else:
				add, drop = proposal(rng, active, toggles, original_patches, boxes, occupied,
					repair_groups, dots)
			if not (add or drop):
				continue
			improvement = sum(costs[i] for i in drop) - sum(costs[i] for i in add)
			delta = collections.Counter(rings[i] for i in add if i in rings)
			delta.subtract(rings[i] for i in drop if i in rings)
			for ring, diff in delta.items():
				bonuses = RING_BONUSES[ring[0]]
				improvement += weights.ring * (bonuses[arcs[ring] + diff] - bonuses[arcs[ring]])
			if prefer_rings:
				trial_bars = bar_count + len(bars & add) - len(bars & drop)
				if trial_bars > MAX_BARS:
					continue
				improvement += bar_penalty(bar_count) - bar_penalty(trial_bars)
				trial = toggle_features(state, (masks[i] for i in add | drop))
				trial_penalty = pattern_cost(trial, stride, weights)
				improvement += penalty - trial_penalty
				trial_design = (design - drop) | {i for i in add if i in motifs}
				trial_composition = composition
				trial_circles = circles
				if trial_design != design:
					trial_composition = composition_cost(map(motifs.__getitem__, trial_design), stride, trial[3])
					improvement += composition - trial_composition
					trial_circles = landmarks(tiles[i] for i in trial_design)
				trial_visual = sum(visual_bonuses(trial, stride, trial_circles).values())
				improvement += trial_visual - visual
			temperature = (0.6 if explore else 2.0) * cooling
			if method:
				temperature = heat
			if hop and step and improvement < 0:
				continue
			if not hop and not (method and step == 0) and improvement < 0 and rng.random() >= math.exp(
					improvement / temperature):
				continue
			gain += improvement
			if prefer_rings:
				bar_count = trial_bars
				state, penalty = trial, trial_penalty
				design, composition = trial_design, trial_composition
				circles, visual = trial_circles, trial_visual
			arcs.update(delta)
			active.difference_update(drop)
			active.update(add)
			for i in drop:
				for cell in boxes[i]:
					occupied[cell].remove(i)
			for i in add:
				for cell in boxes[i]:
					occupied[cell].add(i)
			if (lines or squares) and not match:
				for i in add | drop:
					for y, x in boxes[i]:
						for line in lines_by_cell[y, x]:
							pending_lines[line] = None
						for corner in ((y, x), (y - 1, x), (y, x - 1), (y - 1, x - 1)):
							pending_squares[corner] = None
			if (method and best == seed) or (gain, -len(active)) > (best_gain, -len(best)):
				best = frozenset(active)
				best_gain = gain
				# Save early improvements densely before deletions make the symbol unreadable.
				if not readable and (match or gain >= next_snapshot):
					finalists[best] = gain
					# Always keep successful group moves, sample other improvements.
					next_snapshot = gain + max(1, (gain - finalists[seed]) // 3)
			if remaining is not None and not hop:
				remaining -= 1
				if not remaining:
					break
		if readable:
			if best in checked:
				continue
			checked.add(best)
			if not readable([tiles[i] for i in sorted(best)]):
				continue
			population.retain(best, best_gain)
			if method:
				population.accept(slot, method, best, best_gain)
			elif slot not in population.parents or best_gain > finalists[population.parents[slot]]:
				population.parents[slot] = best
		finalists[best] = best_gain
		if patches and not explore:
			seeds.append(best)
	ranked = []
	for ids, gain in finalists.items():
		layout = [tiles[i] for i in sorted(ids)]
		ranked.append((-gain, len(layout), sorted(ids), layout))
	return [layout for _, _, _, layout in sorted(ranked)]
