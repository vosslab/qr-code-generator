"""Search LEGO Bubbles layouts by exchanging whole tiles."""

import math
import dataclasses
import random
import itertools
import collections
import collections.abc

import segno

import response_code_lib.lego_catalog as lego_catalog
import response_code_lib.lego_mosaic as mosaic


# Index each diameter's bonuses by the number of quarter arcs present.
MACARONI = ('27925', '79393', '27507')
RING_BONUSES = {8: (0, 0, 2, 4, 10), 6: (0, 0, 2, 4, 10), 4: (0, 0, 1, 2, 5)}


@dataclasses.dataclass(frozen=True)
class Weights:
	"""Soft preferences in weighted piece units."""
	join: int = 2
	isolated: int = 2
	corner: int = 5
	line: int = 8
	ring: int = 1
	arrow: int = 0
	splat: int = 0


PROFILES = {
	'balanced': Weights(),
	'flow': Weights(join=5),
	'bubbles': Weights(ring=2),
	'minimalist': Weights(isolated=4, join=1),
	'geometric': Weights(arrow=2, line=12),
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
	return 0, reserved, visible, ends


#============================================
def pattern_cost(state: tuple[int, int, int, int], stride: int, weights: Weights) -> int:
	"""Count local patterns in parallel. Each row has a blank bit to prevent wraparound."""
	singles, blocked, visible, ends = state
	dots = singles & ~blocked
	neighbors = (visible << 1) | (visible >> 1) | (visible << stride) | (visible >> stride)
	isolated = (singles & ~neighbors).bit_count()
	pair = dots & (dots >> 1)
	column = dots & (dots >> stride)
	lines = (pair & (pair >> 2)).bit_count() + (column & (column >> (2 * stride))).bit_count()
	# One row of two and one row of exactly one, with the fourth cell free.
	one = (dots ^ (dots >> 1)) & ~(blocked | (blocked >> 1))
	corners = ((pair & (one >> stride)) | (one & (pair >> stride))).bit_count()
	return (weights.isolated * isolated + weights.corner * corners + weights.line * lines
		+ weights.join * (ends.bit_count() // 2))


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
	cx, cy = arc_center(piece)
	for y in range(piece.y, piece.y + piece.height):
		for x in range(piece.x, piece.x + piece.width):
			if piece.part == '3396' and (x - piece.x + y - piece.y) % 2 != piece.turns:
				continue
			if piece.part in MACARONI and not r - 1 <= math.hypot(x + .5 - cx, y + .5 - cy) < r:
				continue
			if piece.part in ('14719', '27263') and abs(x + .5 - cx) < 1 and abs(y + .5 - cy) < 1:
				continue
			cells.add((y - start, x - start))
	return cells


#============================================
def replacements(
		side: int, dark: set[tuple[int, int]], color: str, start: int,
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
				(2, 2, '27925'), (3, 3, '79393'), (4, 4, '27507')):
			if color not in lego_catalog.AVAILABLE[part]:
				continue
			box = {(y + j, x + i) for j in range(height) for i in range(width)}
			if y + height > side or x + width > side or not box & dark:
				continue
			if part in ('3396', '80677'):
				if part == '80677' and (min(x, y) == 0 or max(x, y) + 2 >= side):
					continue
				for turn in range(2 if part == '3396' else 4):
					patches.append((mosaic.Piece(part, color, x + start, y + start, 2, 2, turn),))
				continue
			if part in ('15535', '2431'):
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
def compact_singles(
		lines: dict, squares: dict, occupied: dict, boxes: list[tuple], anchored: dict,
) -> tuple[set[int], set[int]] | None:
	"""Try four in a line before using any of those singles in a square."""
	while lines:
		i, _ = lines.popitem()
		drop = set().union(*(occupied[cell] for cell in boxes[i]))
		if len(drop) == 4 and all(len(boxes[j]) == 1 for j in drop):
			return {i}, drop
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
	return None


#============================================
def merge_straights(pieces: list[mosaic.Piece]) -> list[mosaic.Piece]:
	"""Replace four singles without changing any covered stud, even in a function pattern."""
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
def corner_swaps(pieces: list[mosaic.Piece]) -> collections.abc.Iterator[list[mosaic.Piece]]:
	"""Try the matching macaroni before the color's corner fallback."""
	color = pieces[1].color
	parts = [part for part in ('27925', '14719', '27263') if color in lego_catalog.AVAILABLE[part]]
	singles = {(p.y, p.x): p for p in pieces[1:] if p.width == p.height == 1}
	blocked = {cell for p in pieces[1:] if p.width > 1 or p.height > 1 for cell in footprint(p)}
	# Every L has at least one occupied cell in its top row.
	anchors = {(y, x - dx) for y, x in singles for dx in (0, 1)}
	for y, x in sorted(anchors):
		corners = ((y + 1, x + 1), (y + 1, x), (y, x), (y, x + 1))
		if not blocked.isdisjoint(corners):
			continue
		drop = {singles[cell] for cell in corners if cell in singles}
		if len(drop) == 3:
			turn = next(k for k, cell in enumerate(corners) if cell not in singles)
			rest = [p for p in pieces if p not in drop]
			for part in parts:
				yield rest + [mosaic.Piece(part, color, x, y, 2, 2, turn)]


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
		*, prefer_rings: bool = False, single_cost: int = 1, rounds: int = 6,
		weights: Weights = PROFILES['balanced'],
) -> list[list[mosaic.Piece]]:
	"""Anneal whole-piece edits. The browser uses only the original tile toggles."""
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = mosaic.data_words(qr)
	dark = {(y, x) for y, row in enumerate(qr.matrix) for x, bit in enumerate(row) if bit}
	tiles = list(pieces)
	original = len(tiles)
	toggles = list(range(1, original))
	patches = []
	if prefer_rings and toggles:
		indices = {piece: i for i, piece in enumerate(tiles)}
		for patch in replacements(len(qr.matrix), dark, tiles[toggles[0]].color, start):
			for piece in patch:
				if piece not in indices:
					indices[piece] = len(tiles)
					tiles.append(piece)
			patches.append(tuple(indices[piece] for piece in patch))
	boxes = []
	rings = {}
	arcs_by_cell = collections.defaultdict(list)
	anchored = collections.defaultdict(list)
	costs = []
	stride = pieces[0].width + 1
	masks = []
	for i, piece in enumerate(tiles):
		boxes.append(footprint(piece) if i else ())
		costs.append(single_cost if piece.width == piece.height == 1 else 1)
		if prefer_rings:
			masks.append(features(piece, stride) if i else (0, 0, 0, 0))
			if piece.part == '3396':
				costs[i] -= weights.arrow
			elif piece.part == '80677':
				costs[i] -= weights.splat
		if prefer_rings and piece.part in MACARONI:
			# Subtract one per arc, then add half the unmatched end count in pattern_cost.
			costs[i] -= weights.join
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
	rng = random.Random(0)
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
	seeds = []
	for index in range(rounds * (2 if patches else 1)):
		explore = index >= rounds
		seed = seeds[index - rounds] if explore else initial
		steps = (120 if patches else 40) * len(toggles)
		active = set(seed)
		if prefer_rings:
			state = toggle_features((0, 0, 0, 0), (masks[i] for i in seed))
			penalty = pattern_cost(state, stride, weights)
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
		for step in range(steps):
			cooling = .02 ** (step / steps)
			match = None
			# Give disruptive moves time to interact before greedily rebuilding groups.
			if (pending_lines or pending_squares) and (index == 0 or rng.random() > cooling):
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
				trial = toggle_features(state, (masks[i] for i in add | drop))
				trial_penalty = pattern_cost(trial, stride, weights)
				improvement += penalty - trial_penalty
			temperature = (0.6 if explore else 2.0) * cooling
			if improvement < 0 and rng.random() >= math.exp(improvement / temperature):
				continue
			gain += improvement
			if prefer_rings:
				state, penalty = trial, trial_penalty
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
			if (gain, -len(active)) > (best_gain, -len(best)):
				best = frozenset(active)
				best_gain = gain
				# Save early improvements densely before deletions make the symbol unreadable.
				if gain >= next_snapshot:
					finalists[best] = gain
					next_snapshot = gain + max(1, gain // 3)
		finalists[best] = best_gain
		if patches and not explore:
			seeds.append(best)
	ranked = []
	for ids, gain in finalists.items():
		layout = [tiles[i] for i in sorted(ids)]
		if prefer_rings:
			layout = merge_straights(layout)
			merges = (len(ids) - len(layout)) // 3
			gain += merges * (4 * single_cost - 1)
			if merges:
				before = toggle_features((0, 0, 0, 0), (masks[i] for i in ids))
				after = toggle_features((0, 0, 0, 0), (features(p, stride) for p in layout[1:]))
				gain += pattern_cost(before, stride, weights) - pattern_cost(after, stride, weights)
		ranked.append((-gain, len(layout), sorted(ids), layout))
	return [layout for _, _, _, layout in sorted(ranked)]
