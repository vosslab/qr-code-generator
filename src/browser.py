"""Browser entry points called by the TypeScript worker."""

import io
import json
import shlex
import zipfile

import segno

import response_code_lib.anneal as anneal
import response_code_lib.design as design
import response_code_lib.lego_ldraw as lego_ldraw
import response_code_lib.lego_svg as lego_svg


#============================================
def preview(settings: str, logo_bytes: object | None) -> str:
	"""Return the visible image and downloads from the same design."""
	options = json.loads(settings)
	logo = None
	if options.get('logo'):
		import response_code_lib.images as images
		logo = images.normalize_logo(io.BytesIO(logo_bytes.to_py()))
	try:
		svg, size, qr, pieces = design.generate(options['text'], options['style'],
			options.get('foreground'), options.get('background'), options.get('gradient'), logo, options.get('fill', True))
	except segno.DataOverflowError as error:
		raise ValueError('Text is too long for one QR code at correction H.') from error
	optimize = options['style'] == 'lego-bubbles' and options.get('optimize')
	result = {
		'size': size, 'symbol': qr.designator, 'grid': len(qr.matrix),
		'limit': design.MAX_RASTER_SIDE, 'optimize': bool(optimize),
	}
	layouts = anneal.candidates(qr, pieces, reserves=(2,) * 6) if optimize else [pieces]
	finalists = []
	for layout in layouts:
		image = svg if layout == pieces else lego_svg.render_svg(layout)
		entry = {'svg': image.decode(), 'count': len(layout), 'saved': len(pieces) - len(layout)}
		if layout:
			entry['ldr'] = lego_ldraw.render_ldraw(layout, 'qr.ldr').decode()
			entry['csv'] = lego_ldraw.render_csv(layout).decode()
		finalists.append(entry)
	result['finalists'] = finalists
	args = ['python3', 'qr_generate.py', '--url=' + options['text'], '--style', options['style']]
	if optimize:
		args.append('--optimize')
	for key in ('foreground', 'background', 'logo'):
		if options.get(key):
			args.append('--' + key + '=' + options[key])
	if options.get('fill') is False:
		args.append('--no-fill-baseplate')
	if options.get('gradient'):
		args.extend(['--gradient', *options['gradient']])
	result['command'] = 'source source_me.sh && ' + shlex.join(args)
	return json.dumps(result)


#============================================
def build_zip(svg: str, ldr: str, csv: str, angled: object) -> bytes:
	"""Bundle the selected layout with its simulated angled view."""
	output = io.BytesIO()
	with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
		archive.writestr('qr.svg', svg)
		archive.writestr('qr.ldr', ldr)
		archive.writestr('qr.csv', csv)
		archive.writestr('qr.angled.png', angled.to_py())
	return output.getvalue()


#============================================
def webp(png: object, lossless: bool) -> bytes:
	"""Use the CLI image encoder for browser WebP downloads."""
	import response_code_lib.images as images
	return images.encode_webp(png.to_py(), lossless)
