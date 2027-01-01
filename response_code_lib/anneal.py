"""Search LEGO Bubbles layouts by exchanging patches of data tiles."""

import math
import random
import collections

import segno
import segno.consts

import response_code_lib.lego_catalog as lego_catalog
import response_code_lib.lego_mosaic as mosaic


BUBBLE_PARTS = {'98138', '15535', '25269', '27925', '79393'}
# Index each diameter's bonuses by the number of quarter arcs present.
RING_BONUSES = {6: (0, 0, 2, 4, 10), 4: (0, 0, 1, 2, 5)}


#============================================
def arc_center(piece: mosaic.Piece) -> tuple[int, int]:
	"""Locate the center shared by matching quarters."""
	cx = piece.x + (piece.width if piece.turns in (0, 3) else 0)
	cy = piece.y + (piece.height if piece.turns in (0, 1) else 0)
	return cx, cy


#============================================
def coverage(piece: mosaic.Piece, start: int) -> set[tuple[int, int]]:
	"""Return QR cell centers under plastic, excluding the holes in macaroni arcs."""
	cells = set()
	r = piece.width
	cx, cy = arc_center(piece)
	for y in range(piece.y, piece.y + piece.height):
		for x in range(piece.x, piece.x + piece.width):
			if piece.part in ('27925', '79393') and not r - 1 <= math.hypot(x + .5 - cx, y + .5 - cy) < r:
				continue
			cells.add((y - start, x - start))
	return cells


#============================================
def correction_blocks(qr: segno.QRCode) -> tuple[list[int], int]:
	"""Map interleaved data and correction codewords to their QR blocks."""
	spec = segno.consts.ECC[qr.version][segno.consts.ERROR_MAPPING[qr.error]]
	lengths = [group.num_data for group in spec for _ in range(group.num_blocks)]
	parity = spec[0].num_total - spec[0].num_data
	blocks = [i for col in range(max(lengths)) for i, length in enumerate(lengths) if col < length]
	blocks.extend(list(range(len(lengths))) * parity)
	return blocks, parity // 2


#============================================
def replacements(
		words: dict[tuple[int, int], int], dark: set[tuple[int, int]], color: str, start: int,
) -> list[tuple[mosaic.Piece, ...]]:
	"""Offer whole patches, including expensive dots that can undo an earlier merge."""
	patches = []
	for y, x in words:
		if color in lego_catalog.AVAILABLE['98138']:
			patches.append((mosaic.Piece('98138', color, x + start, y + start, 1, 1),))
		for size, part in ((2, '15535'), (2, '27925'), (3, '79393')):
			if color not in lego_catalog.AVAILABLE[part]:
				continue
			box = {(y + j, x + i) for j in range(size) for i in range(size)}
			if not box <= words.keys() or not box & dark:
				continue
			if part == '15535':
				patches.append((mosaic.Piece(part, color, x + start, y + start, size, size),))
				continue
			for turn in range(4):
				patches.append((mosaic.Piece(part, color, x + start, y + start, size, size, turn),))
			if all((y + j, x + i) in words for j in range(2 * size) for i in range(2 * size)):
				corners = ((0, 0), (size, 0), (size, size), (0, size))
				patches.append(tuple(mosaic.Piece(part, color, start + x + dx, start + y + dy,
					size, size, turn) for turn, (dx, dy) in enumerate(corners)))
	return patches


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
def candidates(
		qr: segno.QRCode, pieces: list[mosaic.Piece], reserves: tuple[int, ...] = (0, 1, 2, 0, 1, 2),
		*, prefer_rings: bool = False, single_cost: int = 1,
) -> list[list[mosaic.Piece]]:
	"""Anneal whole-piece edits. The browser uses only the original tile toggles."""
	blocks, capacity = correction_blocks(qr)
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = mosaic.data_words(qr)
	dark = {cell for cell in words if qr.matrix[cell[0]][cell[1]]}
	# data_words inserts cells in scan order, eight consecutive bits per codeword.
	bits = {cell: 1 << i for i, cell in enumerate(words)}
	target = sum(bits[cell] for cell in dark)
	block_masks = [sum(1 << (8 * i) for i, b in enumerate(blocks) if b == block)
		for block in range(max(blocks) + 1)]
	tiles = list(pieces)
	original = len(tiles)
	protected = set()
	toggles = []
	for i, piece in enumerate(tiles[1:], 1):
		if not coverage(piece, start) <= words.keys():
			protected.add(i)
		elif piece.part not in BUBBLE_PARTS:
			raise ValueError(f'unsupported bubble part {piece.part} for optimization')
		else:
			toggles.append(i)
	patches = []
	if prefer_rings and toggles:
		indices = {piece: i for i, piece in enumerate(tiles)}
		for patch in replacements(words, dark, tiles[toggles[0]].color, start):
			for piece in patch:
				if piece not in indices:
					indices[piece] = len(tiles)
					tiles.append(piece)
			patches.append(tuple(indices[piece] for piece in patch))
	boxes = []
	marks = []
	rings = {}
	costs = []
	for i, piece in enumerate(tiles):
		boxes.append(tuple((y, x) for y in range(piece.y, piece.y + piece.height)
			for x in range(piece.x, piece.x + piece.width)) if i else ())
		marks.append(sum(bits[cell] for cell in coverage(piece, start) if cell in bits) if i else 0)
		costs.append(single_cost if piece.width == piece.height == 1 else 1)
		if prefer_rings and piece.part in ('27925', '79393'):
			rings[i] = (2 * piece.width, arc_center(piece))
	# A codeword reset can free correction capacity even when every block is full.
	repairs = collections.defaultdict(list)
	dots = {}
	if patches:
		for cell, word in words.items():
			repairs[word].append((cell[0] + start, cell[1] + start))
		for i, tile in enumerate(tiles):
			if tile.part == '98138' and (tile.y - start, tile.x - start) in dark:
				dots[tile.y, tile.x] = i
	repair_groups = list(repairs.values())
	rng = random.Random(0)
	initial = frozenset(range(original))
	finalists = {initial: 0}
	steps = (120 if patches else 40) * len(toggles)
	for reserve in reserves:
		active = set(initial)
		best = initial
		arcs = collections.Counter(rings[i] for i in initial if i in rings)
		occupied = collections.defaultdict(set)
		visible = 0
		for i in initial:
			visible |= marks[i]
			for cell in boxes[i]:
				occupied[cell].add(i)
		gain = best_gain = 0
		limit = capacity - reserve
		for step in range(steps):
			add, drop = proposal(rng, active, toggles, patches, boxes, occupied, repair_groups, dots)
			if not (add or drop) or drop & protected:
				continue
			trial = visible
			for i in drop:
				trial &= ~marks[i]
			for i in add:
				trial |= marks[i]
			errors = trial ^ target
			# Collapse each byte to its low bit before counting affected words per block.
			errors |= errors >> 4
			errors |= errors >> 2
			errors |= errors >> 1
			if any((errors & mask).bit_count() > limit for mask in block_masks):
				continue
			improvement = sum(costs[i] for i in drop) - sum(costs[i] for i in add)
			delta = collections.Counter(rings[i] for i in add if i in rings)
			delta.subtract(rings[i] for i in drop if i in rings)
			for ring, diff in delta.items():
				bonuses = RING_BONUSES[ring[0]]
				improvement += bonuses[arcs[ring] + diff] - bonuses[arcs[ring]]
			temperature = 2.0 * .02 ** (step / steps)
			if improvement < 0 and rng.random() >= math.exp(improvement / temperature):
				continue
			visible = trial
			gain += improvement
			arcs.update(delta)
			active.difference_update(drop)
			active.update(add)
			for i in drop:
				for cell in boxes[i]:
					occupied[cell].remove(i)
			for i in add:
				for cell in boxes[i]:
					occupied[cell].add(i)
			if (gain, -len(active)) > (best_gain, -len(best)):
				best = frozenset(active)
				best_gain = gain
		finalists[best] = best_gain
	return [[tiles[i] for i in sorted(layout)]
		for layout in sorted(finalists, key=lambda ids: (-finalists[ids], len(ids), sorted(ids)))]
