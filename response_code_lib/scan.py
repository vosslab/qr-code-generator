"""Verify flat and angled Bubbles exports with ZXing and macOS Vision."""

import io
import sys
import pathlib
import tempfile
import subprocess

import PIL.Image
import zxingcpp

import response_code_lib.lego_ldraw as lego_ldraw
import response_code_lib.lego_mosaic as mosaic


VISION = """
import Vision
let expected = FileHandle.standardInput.readDataToEndOfFile()
for path in CommandLine.arguments.dropFirst() {
    let request = VNDetectBarcodesRequest()
    request.symbologies = [.qr]
    try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    guard request.results?.contains(where: { $0.payloadStringValue?.data(using: .utf8) == expected }) == true
        else { exit(0) }
}
print("passed")
"""


#============================================
def decodes(image: bytes, payload: str) -> bool:
	"""Require the original text from the rendered QR."""
	with PIL.Image.open(io.BytesIO(image)) as bitmap:
		results = zxingcpp.read_barcodes(bitmap, formats=zxingcpp.BarcodeFormat.QRCode)
	return any(result.text == payload for result in results)


#============================================
def verified(image: bytes, payload: str) -> bool:
	"""Require both readers to recover the exact payload from one image."""
	if not decodes(image, payload):
		return False
	suffix = '.webp' if image.startswith(b'RIFF') else '.png'
	with tempfile.NamedTemporaryFile(suffix=suffix) as file:
		file.write(image)
		file.flush()
		result = subprocess.run(['swift', '-e', VISION, file.name], input=payload.encode(),
			stdout=subprocess.PIPE, check=True)
		return result.stdout.strip() == b'passed'


#============================================
def check_angle(pieces: list[mosaic.Piece], payload: str) -> bytes | None:
	"""Render only after the flat image passes both readers."""
	renderer = pathlib.Path(__file__).resolve().parents[2] / 'LEGO/nilbc-web/devel/render_track_model.py'
	primitives = pathlib.Path('/Applications/Studio 2.0/ldraw/p/48')
	with tempfile.TemporaryDirectory() as folder:
		model = pathlib.Path(folder) / 'view.ldr'
		angled = model.with_suffix('.angled.webp')
		# Fit both board sizes into the renderer's fixed 32-stud camera frame.
		scale = 32 / pieces[0].width
		frame = f'0 FILE view.ldr\n1 16 0 0 0 {scale} 0 0 0 {scale} 0 0 0 {scale} qr.ldr\n'
		with model.open('wb') as stream:
			stream.write(frame.encode())
			stream.write(lego_ldraw.render_ldraw(pieces, 'qr.ldr'))
			# Studio's 79393 omits the 48/ prefix on these primitives.
			if any(piece.part == '79393' for piece in pieces):
				for name in ('1-12cyli.dat', '1-12edge.dat', '1-12ring39.dat', '1-16ring60.dat'):
					stream.write(f'\n0 FILE {name}\n'.encode())
					stream.write((primitives / name).read_bytes())
		render = subprocess.run([sys.executable, renderer, model, angled], capture_output=True)
		if render.returncode:
			raise ValueError('LDraw render failed: ' + render.stderr[-500:].decode(errors='replace'))
		view = angled.read_bytes()
		return view if verified(view, payload) else None
