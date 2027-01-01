"""Protect the QR footprint when module cells merge into LEGO parts."""

# Standard Library
import collections
import random

import pytest

# local repo modules
import response_code_lib.anneal as anneal
import response_code_lib.hybrid as hybrid
import response_code_lib.lego_mosaic as lego_mosaic


#============================================
def test_reciprocal_crossover() -> None:
	"""Two directions exchange the same block, including whole boundary pieces."""
	boxes = [(), ((0, 0),), ((0, 1),), ((0, 0), (0, 1)), ((1, 1),)]
	a, b = frozenset((0, 1, 2, 4)), frozenset((0, 3, 4))
	population = hybrid.Population(random.Random(1), {a: 0, b: 5}, [], {})
	population.replicas = [a]
	population.archive = [a, b]
	pair = hybrid.crossover(population, 0, 2, 0, boxes, [0, 3, 3, 1, 3], set(), 6, {(0, 1): 2})
	assert [parent - drop | add for parent, (add, drop) in pair] == [b, a]
	# Splitting a recipient bar restores the exposed dot outside the cut.
	assert hybrid.transplant(b, a, {(0, 0)}, boxes, {3}, 6, {(0, 1): 2}) == ({1, 2}, {3})


#============================================
def test_corner_fallbacks() -> None:
	"""Preserve the missing corner and offer only parts made in the tile color."""
	board = lego_mosaic.Piece('3811', 'Green', 0, 0, 32, 32)
	for color, fallback in (('Lime', '27263'), ('White', '14719')):
		for turn, missing in enumerate(((1, 1), (0, 1), (0, 0), (1, 0))):
			dots = [lego_mosaic.Piece('98138', color, x, y, 1, 1)
				for x in range(2) for y in range(2) if (x, y) != missing]
			arc = anneal.merge_groups([board] + dots, '27925')
			corner = anneal.merge_groups([board] + dots, fallback)
			assert arc[-1].part == '27925' and corner[-1].part == fallback
			assert arc[-1].turns == corner[-1].turns == turn
			assert anneal.coverage(corner[-1], 0) == {(p.y, p.x) for p in dots}


#============================================
def test_straight_tile_swaps() -> None:
	"""Allow either orientation at the edge of the symbol."""
	patches = anneal.replacements(4, 'Lime', 1)
	lines = [tile for patch in patches for tile in patch if tile.part == '2431']
	assert {frozenset(anneal.coverage(tile, 1)) for tile in lines if tile.x == tile.y == 1} == {
		frozenset((0, i) for i in range(4)), frozenset((i, 0) for i in range(4)),
	}
	board = lego_mosaic.Piece('3811', 'Green', 0, 0, 32, 32)
	for line in lines:
		dots = [lego_mosaic.Piece('98138', 'Lime', x, y, 1, 1) for y, x in anneal.coverage(line, 0)]
		assert anneal.merge_straights([board] + dots) == [board, line]
	dots = [lego_mosaic.Piece('98138', 'Lime', x, 0, 1, 1) for x in range(28)]
	merged = anneal.merge_straights([board] + dots)
	assert sum(p.part == '2431' for p in merged) == 6
	assert anneal.merge_straights(merged) == merged


#============================================
def test_restore_missing_data_tile() -> None:
	"""Restore a removed dot first and keep every added tile clear of other footprints."""
	qr, pieces = lego_mosaic.make_layout('https://niltc.org', 'lego-bubbles', None, 'Green')
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = lego_mosaic.data_words(qr)
	large = {(y, x) for p in pieces[1:] if p.width > 1 or p.height > 1
		for y in range(p.y, p.y + p.height) for x in range(p.x, p.x + p.width)}
	missing = next(p for p in pieces if p.part == '98138' and (p.y, p.x) not in large and
		(p.y - start, p.x - start) in words and qr.matrix[p.y - start][p.x - start])
	base = anneal.merge_straights([p for p in pieces if p != missing])
	layouts = list(anneal.recoveries(qr, base, pieces))
	assert layouts[0] == anneal.merge_straights(base + [missing])
	occupied = {(y, x) for p in base[1:] for y in range(p.y, p.y + p.height)
		for x in range(p.x, p.x + p.width)}
	for layout in layouts:
		assert anneal.merge_straights(layout) == layout
		added = set().union(*(anneal.coverage(t, 0) for t in layout[1:])) - occupied
		assert (missing.y, missing.x) in added
		for y, x in added:
			cell = y - start, x - start
			assert qr.matrix[cell[0]][cell[1]]


#============================================
def test_distant_symmetry() -> None:
	"""Count a distant pair once, and require matching curve orientations."""
	a = lego_mosaic.Piece('15535', 'Lime', 4, 4, 2, 2)
	b = lego_mosaic.Piece('15535', 'Lime', 26, 26, 2, 2)
	assert anneal.symmetry_bonus([a, b], 32) == 2
	left = lego_mosaic.Piece('27925', 'Lime', 4, 7, 2, 2, 0)
	right = lego_mosaic.Piece('27925', 'Lime', 26, 7, 2, 2, 1)
	wrong = lego_mosaic.Piece('27925', 'Lime', 26, 7, 2, 2, 0)
	assert anneal.symmetry_bonus([left, right], 32) == 4
	assert anneal.symmetry_bonus([left, wrong], 32) == 0
	parts = [(p, anneal.features(p, 33)[3]) for p in (left, right)]
	assert anneal.composition_cost(parts, 33, parts[0][1] | parts[1][1]) == 4


#============================================
def test_visual_bonuses() -> None:
	"""A prominent circle with space, contrasting detail and repeated smaller circles."""
	circles = ((8, 8, 4), (11, 8, 2), (17, 8, 2), (23, 8, 2), (8, 24, 2), (24, 24, 2))
	clear = anneal.visual_bonuses((0, 0, 0, 0), 33, circles)
	assert all(value > 0 for value in clear.values())
	crowded = anneal.visual_bonuses((0, 0, anneal.circle_border(8, 8, 4, 33), 0), 33, circles)
	assert crowded['space'] < clear['space']
	assert anneal.visual_bonuses((0, 0, 0, 0), 33, circles[:3])['rhythm'] == 0


#============================================
def test_aesthetic_preferences() -> None:
	"""A smooth reverse curve earns a join even when its arcs have different centers."""
	weights = anneal.PROFILES['balanced']

	def penalty(pieces: list[lego_mosaic.Piece]) -> int:
		state = anneal.toggle_features((0, 0, 0, 0), (anneal.features(p, 33) for p in pieces))
		return anneal.pattern_cost(state, 33, weights)

	left = lego_mosaic.Piece('27925', 'Lime', 0, 1, 2, 2, 0)
	right = lego_mosaic.Piece('27925', 'Lime', 2, 0, 2, 2, 2)
	gap = lego_mosaic.Piece('27925', 'Lime', 3, 0, 2, 2, 2)
	assert penalty([left, right]) < penalty([left, gap])

	def composition(pieces: list[lego_mosaic.Piece]) -> int:
		state = anneal.toggle_features((0, 0, 0, 0), (anneal.features(p, 33) for p in pieces))
		return anneal.composition_cost(((p, anneal.features(p, 33)[3]) for p in pieces), 33, state[3])

	assert composition([left, right]) == -4
	assert composition([left, gap]) == 4
	large = [lego_mosaic.Piece(part, 'Lime', x, y, size, size)
		for part, x, y, size in [('79393', 1, 1, 3), ('27507', 20, 1, 4), ('24599', 1, 20, 5)]]
	assert composition(large) == 6
	assert composition(large + [lego_mosaic.Piece('65138', 'Lime', 20, 20, 4, 4)]) == -2
	ring = [lego_mosaic.Piece('27925', 'Lime', x, y, 2, 2, i)
		for i, (x, y) in enumerate(((0, 0), (2, 0), (2, 2), (0, 2)))]
	assert composition(ring) == -16
	assert composition([ring[i] for i in (0, 2, 1, 3)]) == -16
	dots = [lego_mosaic.Piece('98138', 'Lime', x, 0, 1, 1) for x in range(4)]
	diagonal = lego_mosaic.Piece('98138', 'Lime', 1, 1, 1, 1)
	board = lego_mosaic.Piece('3811', 'Green', 0, 0, 32, 32)
	def singles_cost(tiles: list[lego_mosaic.Piece]) -> int:
		return anneal.layout_cost([board] + tiles, anneal.SINGLE_COST, weights) - 1

	assert singles_cost(dots[:1]) == 2
	assert singles_cost([dots[0], diagonal]) == singles_cost(dots[:2]) == 6
	assert singles_cost(dots[:2] + [diagonal, lego_mosaic.Piece('98138', 'Lime', 0, 1, 1, 1)]) == 20
	assert penalty([dots[0], left]) == penalty([left])
	assert penalty(dots) > penalty(dots[:3])
	assert penalty(dots[:2] + [lego_mosaic.Piece('98138', 'Lime', 0, 1, 1, 1)]) > penalty(dots[:3])


#============================================
def test_scan_guided_refinement() -> None:
	"""A failed chain cannot displace the readable layout used for refinement."""
	qr, pieces = lego_mosaic.make_layout("https://niltc.org", "lego-bubbles", None, "Green", round_start=True)
	checked = []

	def readable(layout: list[lego_mosaic.Piece]) -> bool:
		checked.append(layout)
		return len(checked) == 1

	layouts = anneal.candidates(qr, pieces, prefer_rings=True, readable=readable)
	assert len(checked) > 1
	assert layouts == [checked[0], pieces]


#============================================
@pytest.mark.parametrize('guided', (False, True))
def test_ring_scored_finalists(guided: bool) -> None:
	"""Check buildable placements and the weighted ordering used for local exports."""
	qr, pieces = lego_mosaic.make_layout("https://niltc.org", "lego-bubbles", None, "Green", round_start=True)
	start = (pieces[0].width - len(qr.matrix)) // 2
	assert all(tile.part == '98138' for tile in pieces[1:])
	assert {(p.y - start, p.x - start) for p in pieces[1:]} == {
		(y, x) for y, row in enumerate(qr.matrix) for x, dark in enumerate(row) if dark}
	checked = set()

	def readable(layout: list[lego_mosaic.Piece]) -> bool:
		key = frozenset(layout)
		assert key not in checked
		checked.add(key)
		return True

	layouts = anneal.candidates(qr, pieces, prefer_rings=True,
		rounds=120 if guided else 6, refinement_rounds=240 if guided else None,
		readable=readable if guided else None)
	ranks = []
	for layout in layouts:
		assert layout[0] == pieces[0]
		assert sum(p.part == '2431' for p in layout) <= 6
		reserved = [cell for tile in layout[1:] for cell in anneal.footprint(tile)]
		assert len(reserved) == len(set(reserved))
		visible = set()
		for tile in layout[1:]:
			cells = anneal.coverage(tile, start)
			assert visible.isdisjoint(cells)
			visible.update(cells)
		assert all(0 <= y < len(qr.matrix) and 0 <= x < len(qr.matrix) for y, x in visible)
		rings = collections.Counter()
		for tile in layout:
			if tile.part in anneal.MACARONI:
				x = tile.x + tile.width * (tile.turns in (0, 3))
				y = tile.y + tile.height * (tile.turns in (0, 1))
				rings[2 * tile.width, x, y] += 1
		bonus = sum(anneal.RING_BONUSES[size][count] for (size, x, y), count in rings.items())
		cost = sum(2 if p.width == p.height == 1 else 1 for p in layout)
		cost += anneal.bar_penalty(sum(p.part == '2431' for p in layout))
		stride = layout[0].width + 1
		state = anneal.toggle_features((0, 0, 0, 0), (anneal.features(p, stride) for p in layout[1:]))
		weights = anneal.PROFILES['balanced']
		cost -= weights.large_corner * sum(p.part == '24599' for p in layout)
		cost += anneal.pattern_cost(state, stride, weights) - weights.join * sum(rings.values())
		parts = ((p, anneal.features(p, stride)[3]) for p in layout[1:])
		cost += anneal.composition_cost(parts, stride, state[3])
		cost -= sum(anneal.visual_bonuses(state, stride, anneal.landmarks(layout)).values())
		ranks.append((cost - bonus, len(layout)))
		assert anneal.layout_cost(layout, anneal.SINGLE_COST, weights) == cost - bonus
	assert ranks == sorted(ranks)
	assert ranks[0] < ranks[-1]
