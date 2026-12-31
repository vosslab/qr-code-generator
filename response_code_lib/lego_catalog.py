"""Offline LEGO colors and supported-part availability.

Catalog source: Rebrickable colors.csv.gz and elements.csv.gz, ranked by
num_parts; the first 32 opaque colors are retained. RGB values and element
availability come from those files. LDraw and BrickLink color IDs come from
Studio's StudioColorDefinition.txt. Availability maps BrickLink 4073 to
Rebrickable 6141 and BrickLink 4032 to Rebrickable 4032a.
"""

import json
import pathlib

catalog_path = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'lego_catalog.json'
with catalog_path.open(encoding='utf-8') as catalog_file:
	_catalog = json.load(catalog_file)

COLORS = {color['name']: color['hex'] for color in _catalog['colors']}
CODES = {color['name']: color['code'] for color in _catalog['colors']}
BRICKLINK = {color['name']: color['bricklink'] for color in _catalog['colors']}
AVAILABLE = {part: frozenset(colors) for part, colors in _catalog['available'].items()}
