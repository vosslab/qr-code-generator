"""Protect the QR footprint when module cells merge into LEGO parts."""

# Standard Library
import math

# PIP3 modules
import pytest

# local repo modules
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
