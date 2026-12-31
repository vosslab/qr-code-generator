"""Browser entry points called by the TypeScript worker."""

import io
import json
import shlex

import segno

import response_code_lib.design as design
import response_code_lib.lego_ldraw as lego_ldraw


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
	result = {
		'svg': svg.decode(), 'size': size, 'symbol': qr.designator,
		'grid': len(qr.matrix), 'count': len(pieces), 'limit': design.MAX_RASTER_SIDE,
	}
	if pieces:
		result['ldr'] = lego_ldraw.render_ldraw(pieces, 'qr.ldr').decode()
		result['csv'] = lego_ldraw.render_csv(pieces).decode()
	args = ['python3', 'qr_generate.py', '--url=' + options['text'], '--style', options['style']]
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
def webp(png: object, lossless: bool) -> bytes:
	"""Use the CLI image encoder for browser WebP downloads."""
	import response_code_lib.images as images
	return images.encode_webp(png.to_py(), lossless)
