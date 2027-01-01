"""Export packed LEGO QR pieces as LDraw and a parts list."""

# Standard Library
import collections
import csv
import io

# Local modules
import response_code_lib.lego_mosaic as lego_mosaic
import response_code_lib.lego_catalog as lego_catalog


LDRAW_PARTS = {'4032': '4032a'}

PARTS = {
	'24599': ('Brick Round Corner 5 x 5 without Studs', 5, 5),
	'65138': ('Brick Round 4 x 4 x 2/3 Dome Top with Hole', 4, 4),
	'3396': ('Tile 2 x 2 with Two Curved Cutouts', 2, 2),
	'80677': ('Tile Round 2 x 2 Splat with Side Extensions', 2, 2),
	'27263': ('Tile Modified Facet 2 x 2', 2, 2),
	'14719': ('Tile 2 x 2 Corner', 2, 2),
	'27507': ('Tile Round Corner 4 x 4 Macaroni', 4, 4),
	'79393': ('Tile Round Corner 3 x 3 Macaroni', 3, 3),
	'67095': ('Tile Round 3 x 3', 3, 3),
	'27925': ('Tile Round Corner 2 x 2 Macaroni', 2, 2),
	'25269': ('Tile 1 x 1 Quarter Round', 1, 1),
	'3811': ('Baseplate 32 x 32', 32, 32),
	'4186': ('Baseplate 48 x 48', 48, 48),
	'3070b': ('Tile 1 x 1 with Groove', 1, 1),
	'3069b': ('Tile 1 x 2 with Groove', 2, 1),
	'63864': ('Tile 1 x 3', 3, 1),
	'2431': ('Tile 1 x 4 with Groove', 4, 1),
	'6636': ('Tile 1 x 6', 6, 1),
	'4162': ('Tile 1 x 8', 8, 1),
	'3068b': ('Tile 2 x 2 with Groove', 2, 2),
	'26603': ('Tile 2 x 3', 3, 2),
	'87079': ('Tile 2 x 4', 4, 2),
	'15535': ('Tile 2 x 2 Round with Hole', 2, 2),
	'14769': ('Tile 2 x 2 Round', 2, 2),
	'4032': ('Plate 2 x 2 Round with Axlehole', 2, 2),
	'35480': ('Plate 1 x 2 with Round Ends', 2, 1),
	'98138': ('Tile 1 x 1 Round with Groove', 1, 1),
}


#============================================
def render_ldraw(pieces: list[lego_mosaic.Piece], filename: str) -> bytes:
	"""Render the board and its tiles as an editable LDraw model."""
	if '\r' in filename or '\n' in filename:
		raise ValueError('the LDraw filename must not contain a line break')
	board = pieces[0]
	lines = [
		f'0 FILE {filename}',
		'0 LEGO QR mosaic',
		f'0 Name: {filename}',
		f'1 {lego_catalog.CODES[board.color]} 0 0 0 1 0 0 0 1 0 0 0 1 {board.part}.dat',
	]
	for piece in pieces[1:]:
		_, part_width, part_height = PARTS[piece.part]
		angle = piece.width != part_width and part_width != part_height
		size = board.width
		x = -size * 10 + 10 + piece.x * 20 + (piece.width - 1) * 10
		z = size * 10 - 10 - piece.y * 20 - (piece.height - 1) * 10
		if piece.part in ('27925', '79393', '27507', '24599', '14719', '27263'):
			# The corner origin is opposite the gap. Larger arcs use the circle center.
			offset = {'14719': -10, '27263': -10, '27925': 10, '79393': 30, '27507': 40, '24599': 50}[piece.part]
			x += (offset, -offset, -offset, offset)[piece.turns]
			z += (-offset, -offset, offset, offset)[piece.turns]
		if piece.part in ('3396', '80677', '25269', '27925', '79393', '27507', '24599', '14719', '27263'):
			turn = (piece.turns + {'14719': -1, '27263': -1, '80677': 2}.get(piece.part, 0)) % 4
			# The unrotated LDraw part curves toward the lower right in the board view.
			matrix = ('-1 0 0 0 1 0 0 0 -1', '0 0 -1 0 1 0 1 0 0',
				'1 0 0 0 1 0 0 0 1', '0 0 1 0 1 0 -1 0 0')[turn]
		elif angle:
			matrix = '0 0 1 0 1 0 -1 0 0'
		else:
			matrix = '1 0 0 0 1 0 0 0 1'
		height = {'24599': 24, '65138': 16}.get(piece.part, 8)
		lines.append(
			f'1 {lego_catalog.CODES[piece.color]} {x} -{height} {z} {matrix} '
			f'{LDRAW_PARTS.get(piece.part, piece.part)}.dat'
		)
	lines.append('0 NOFILE')
	return ('\r\n'.join(lines) + '\r\n').encode('utf-8')


#============================================
def render_csv(pieces: list[lego_mosaic.Piece]) -> bytes:
	"""Render a quantity summary including the baseplate."""
	quantities = collections.Counter(
		(piece.part, piece.color) for piece in pieces
	)
	output = io.StringIO(newline='')
	writer = csv.writer(output, lineterminator='\r\n')
	writer.writerow(('Part Number', 'Description', 'Color', 'Quantity', 'BrickLink Color ID'))
	for (part, color), quantity in sorted(quantities.items()):
		writer.writerow((part, PARTS[part][0], color, quantity, lego_catalog.BRICKLINK[color]))
	return output.getvalue().encode('utf-8')
