"""Protect the QR footprint when module cells merge into LEGO parts."""

# Standard Library
import collections
import math

# PIP3 modules
import pytest
import resvg_py

# local repo modules
import response_code_lib.anneal as anneal
import response_code_lib.lego_svg as lego_svg
import response_code_lib.scan as scan
import response_code_lib.lego_mosaic as lego_mosaic


#============================================
@pytest.mark.parametrize(('style', 'dark_colors', 'covers_light'), (
	('lego-bubbles', {'Lime'}, False),
	('lego-mondrian', {'Blue', 'Red'}, True),
))
def test_layout_preserves_qr_cells(style: str, dark_colors: set[str], covers_light: bool) -> None:
	"""Check overlaps, ring geometry and the error budget of the NILTC layout."""
	payload = 'https://niltc.org'
	qr, pieces = lego_mosaic.make_layout(payload, style, None, None)
	board, *tiles = pieces
	assert (board.x, board.y, board.width, board.height) == (0, 0, 32, 32)
	assert qr.version == 3
	start = (board.width - len(qr.matrix)) // 2
	assert start == 1

	expected = {
		(x, y): bool(bit)
		for y, row in enumerate(qr.matrix, start=start)
		for x, bit in enumerate(row, start=start)
		if bit or covers_light
	}
	words = lego_mosaic.data_words(qr)
	actual = {}
	arcs = []
	centers = set()
	empty = set()
	for tile in tiles:
		if not covers_light and tile.width == tile.height == 1:
			assert tile.part in ('25269', '98138', '3070b')
		arc = tile.part in ('27925', '79393') and (tile.y - start, tile.x - start) in words
		if arc:
			arcs.append(tile.width)
			cx = tile.x + (tile.width if tile.turns in (0, 3) else 0)
			cy = tile.y + (tile.height if tile.turns in (0, 1) else 0)
		for y in range(tile.y, tile.y + tile.height):
			for x in range(tile.x, tile.x + tile.width):
				if arc:
					distance = math.hypot(x + .5 - cx, y + .5 - cy)
					if tile.width == 2 and distance < 1:
						empty.add((x, y))
					if tile.width == 3 and distance < 1:
						centers.add((x, y))
					if not tile.width - 1 <= distance < tile.width:
						continue
				assert (x, y) not in actual, f'Overlapping LEGO tiles at ({x}, {y})'
				actual[x, y] = tile.color in dark_colors
	if covers_light:
		assert actual == expected
		return
	assert arcs.count(3) >= 8 and 2 in arcs
	assert empty.isdisjoint(actual)
	assert any(tile.part == '98138' and (tile.x, tile.y) in centers for tile in tiles)
	changes = {(y - start, x - start) for x, y in actual.keys() ^ expected.keys()}
	# Finder curves are separate from data. Preserve timing, format and alignment cells.
	for y, x in changes - words.keys():
		assert (x < 7 and (y < 7 or y >= 22)) or (x >= 22 and y < 7)
	affected = {words[cell] for cell in changes & words.keys()}
	for block in (0, 1):
		assert sum(word % 2 == block for word in affected) <= 9


#============================================
def test_annealed_bubbles() -> None:
	"""Only data tiles can disappear, and a different payload must fail verification."""
	payload = 'https://niltc.org'
	qr, pieces = lego_mosaic.make_layout(payload, 'lego-bubbles', None, 'Green')
	layouts = anneal.candidates(qr, pieces)
	assert len(layouts[0]) < len(pieces)
	assert layouts[-1] == pieces
	assert layouts == sorted(layouts, key=len)
	words = lego_mosaic.data_words(qr)
	for layout in layouts:
		assert set(layout) <= set(pieces)
		for piece in set(pieces) - set(layout):
			assert piece.part in anneal.BUBBLE_PARTS
			assert anneal.coverage(piece, 1) <= words.keys()
	image = resvg_py.svg_to_bytes(svg_string=lego_svg.render_svg(layouts[0]).decode())
	assert scan.decodes(image, payload)
	assert scan.check_views(layouts[0], image, 'different') is None


#============================================
@pytest.mark.parametrize('single_cost', (1, 2))
def test_ring_scored_finalists(single_cost: int) -> None:
	"""Check incremental scores against the remaining single tiles and arcs."""
	qr, pieces = lego_mosaic.make_layout('https://niltc.org', 'lego-bubbles', None, 'Green')
	layouts = anneal.candidates(qr, pieces, prefer_rings=True, single_cost=single_cost)
	start = (pieces[0].width - len(qr.matrix)) // 2
	words = lego_mosaic.data_words(qr)
	blocks, capacity = anneal.correction_blocks(qr)
	dark = {cell for cell in words if qr.matrix[cell[0]][cell[1]]}
	fixed = {p for p in pieces[1:] if not anneal.coverage(p, start) <= words.keys()}
	bonuses = {6: (0, 0, 2, 4, 10), 4: (0, 0, 1, 2, 5)}
	ranks = []
	for layout in layouts:
		assert layout[0] == pieces[0] and fixed <= set(layout)
		visible = set()
		for tile in layout[1:]:
			cells = anneal.coverage(tile, start)
			assert visible.isdisjoint(cells)
			visible.update(cells)
			if tile not in fixed:
				assert cells <= words.keys()
		changed = {words[cell] for cell in (visible & words.keys()) ^ dark}
		errors = collections.Counter(blocks[word] for word in changed if word < len(blocks))
		assert all(count <= capacity for count in errors.values())
		rings = collections.Counter()
		for tile in layout:
			if tile.part in ('27925', '79393'):
				x = tile.x + tile.width * (tile.turns in (0, 3))
				y = tile.y + tile.height * (tile.turns in (0, 1))
				rings[2 * tile.width, x, y] += 1
		bonus = sum(bonuses[size][count] for (size, x, y), count in rings.items())
		cost = sum(single_cost if p.width == p.height == 1 else 1 for p in layout)
		ranks.append((cost - bonus, len(layout)))
	assert ranks == sorted(ranks)
	assert ranks[0] < ranks[-1]
