"""Search LEGO Bubbles layouts by removing and restoring data pieces."""

import math
import random
import collections

import segno
import segno.consts

import response_code_lib.lego_mosaic as mosaic


BUBBLE_PARTS = {'98138', '15535', '25269', '27925', '79393'}


#============================================
def coverage(piece: mosaic.Piece, start: int) -> set[tuple[int, int]]:
	"""Return QR cell centers under plastic, excluding the holes in macaroni arcs."""
	cells = set()
	r = piece.width
	cx = piece.x + (r if piece.turns in (0, 3) else 0)
	cy = piece.y + (r if piece.turns in (0, 1) else 0)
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
def candidates(qr: segno.QRCode, pieces: list[mosaic.Piece]) -> list[list[mosaic.Piece]]:
	"""Anneal independent rounds and return the smallest finalists first."""
	blocks, capacity = correction_blocks(qr)
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = mosaic.data_words(qr)
	dark = {cell for cell in words if qr.matrix[cell[0]][cell[1]]}
	visible = set()
	moves = {}
	for i, piece in enumerate(pieces[1:], 1):
		cells = coverage(piece, start)
		visible.update(cells & words.keys())
		if not cells <= words.keys():
			continue
		if piece.part not in BUBBLE_PARTS:
			raise ValueError(f'unsupported bubble part {piece.part} for optimization')
		# Removing a piece fixes surplus marks and erases the dark cells it covered.
		change = collections.Counter()
		for cell in cells:
			word = words[cell]
			if word < len(blocks):
				change[word] += 1 if cell in dark else -1
		moves[i] = change
	original = collections.Counter(words[cell] for cell in visible ^ dark if words[cell] < len(blocks))
	rng = random.Random(0)
	indices = list(moves)
	finalists = {frozenset()}
	steps = 40 * len(indices)
	# Try the full correction budget and two more conservative margins twice each.
	for reserve in (0, 1, 2, 0, 1, 2):
		errors = original.copy()
		removed = set()
		best = frozenset()
		limit = capacity - reserve
		counts = collections.Counter(blocks[word] for word in errors)
		for step in range(steps):
			i = rng.choice(indices)
			direction = -1 if i in removed else 1
			delta = collections.Counter()
			for word, change in moves[i].items():
				after = errors[word] + direction * change
				delta[blocks[word]] += int(after > 0) - int(errors[word] > 0)
			if any(counts[b] + diff > limit for b, diff in delta.items()):
				continue
			temperature = 2.0 * .02 ** (step / steps)
			if direction < 0 and rng.random() >= math.exp(-1 / temperature):
				continue
			removed.symmetric_difference_update((i,))
			counts.update(delta)
			for word, change in moves[i].items():
				errors[word] += direction * change
			if len(removed) > len(best):
				best = frozenset(removed)
		finalists.add(best)
	return [[piece for i, piece in enumerate(pieces) if i not in removed]
		for removed in sorted(finalists, key=lambda subset: (-len(subset), sorted(subset)))]
