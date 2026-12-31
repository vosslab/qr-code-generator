"""Logo normalization and WebP encoding shared by both interfaces."""

import io
import pathlib

import PIL.Image
import PIL.ImageOps


#============================================
def normalize_logo(source: pathlib.Path | io.BytesIO) -> bytes:
	"""Read a single local raster image and strip its metadata."""
	# Allow-list raster formats and re-encode pixels without source metadata.
	with PIL.Image.open(source, formats=('PNG', 'JPEG', 'WEBP')) as image:
		if getattr(image, 'is_animated', False):
			raise ValueError('the center logo must be a single-frame PNG, JPEG, or WebP')
		logo = PIL.ImageOps.exif_transpose(image).convert('RGBA')
	logo.thumbnail((512, 512), PIL.Image.Resampling.LANCZOS)
	logo.info.clear()
	with io.BytesIO() as png:
		logo.save(png, format='PNG')
		return png.getvalue()


#============================================
def encode_webp(png: bytes, lossless: bool) -> bytes:
	"""Encode QR artwork at quality 95 or losslessly."""
	with PIL.Image.open(io.BytesIO(png)) as image, io.BytesIO() as output:
		image.save(output, format='WEBP', lossless=lossless, quality=95)
		return output.getvalue()
