"""Protect the QR footprint when module cells merge into LEGO parts."""

# PIP3 modules
import segno
import pytest

# local repo modules
import response_code_lib.lego_mosaic as lego_mosaic


#============================================
@pytest.mark.parametrize(('style', 'dark_colors', 'covers_light'), (
	('lego-bubbles', {'Lime'}, False),
	('lego-mondrian', {'Blue', 'Red'}, True),
))
def test_layout_preserves_qr_cells(style: str, dark_colors: set[str], covers_light: bool) -> None:
	"""Every oriented footprint stays within its own QR color class."""
	payload = 'https://niltc.org'
	_, pieces = lego_mosaic.make_layout(payload, style, None, None)
	board, *tiles = pieces
	assert (board.x, board.y, board.width, board.height) == (0, 0, 32, 32)
	qr = segno.make_qr(payload, error='L', boost_error=False)
	start = (board.width - len(qr.matrix)) // 2
	assert start >= 4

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
	assert actual == expected
