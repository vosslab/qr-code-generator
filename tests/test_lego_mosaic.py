"""Protect the QR footprint when module cells merge into LEGO parts."""

# PIP3 modules
import pytest
import segno

# local repo modules
import response_code_lib.lego_mosaic as lego_mosaic


#============================================
@pytest.mark.parametrize(('style', 'dark_colors', 'covers_light'), (
	('lego-bubbles', {'Lime'}, False),
	('lego-mondrian', {'Blue', 'Red'}, True),
))
def test_layout_preserves_qr_cells(style: str, dark_colors: set[str], covers_light: bool) -> None:
	"""Check overlaps, required dark cells and intentional bubble extensions."""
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
	actual = {}
	for tile in tiles:
		for y in range(tile.y, tile.y + tile.height):
			for x in range(tile.x, tile.x + tile.width):
				assert (x, y) not in actual, f'Overlapping LEGO tiles at ({x}, {y})'
				actual[x, y] = tile.color in dark_colors
	if covers_light:
		assert actual == expected
		return
	assert expected.items() <= actual.items()
	roles = list(qr.matrix_iter(border=0, verbose=True))
	# A macaroni footprint includes one empty corner. Other changes are data dots.
	corners = {(tile.x + dx, tile.y + dy) for tile in tiles if tile.part == '27925'
		for dx in range(2) for dy in range(2)}
	added = actual.keys() - expected.keys() - corners
	assert len(added) <= 10
	assert all(roles[y - start][x - start] == segno.consts.TYPE_DATA_LIGHT for x, y in added)
