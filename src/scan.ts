import { prepareZXingModule, readBarcodes } from "zxing-wasm/reader";

const reader = new URL("zxing_reader.wasm" + new URL(import.meta.url).search, import.meta.url);
prepareZXingModule({ overrides: { locateFile: () => reader.href } });

export async function decodes(canvas: HTMLCanvasElement, text: string): Promise<boolean> {
  const pixels = canvas.getContext("2d")!.getImageData(0, 0, canvas.width, canvas.height);
  const results = await readBarcodes(pixels, { formats: ["QRCode"], textMode: "Plain" });
  return results.some((result) => result.text === text);
}

export async function renderView(
  source: string | Blob,
  side?: number,
  angled = false,
): Promise<HTMLCanvasElement> {
  const image = new Image();
  image.src = URL.createObjectURL(
    typeof source === "string" ? new Blob([source], { type: "image/svg+xml" }) : source,
  );
  try {
    await image.decode();
    side ??= image.naturalWidth;
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = side;
    const context = canvas.getContext("2d")!;
    context.fillStyle = "white";
    context.fillRect(0, 0, side, side);
    if (angled) {
      context.translate(side / 2, side / 2);
      context.scale(0.76, 0.62);
      context.rotate(Math.PI / 10);
      context.translate(-side / 2, -side / 2);
    }
    context.drawImage(image, 0, 0, side, side);
    return canvas;
  } finally {
    URL.revokeObjectURL(image.src);
  }
}

export async function checkPreview(
  svg: string,
  text: string,
  size: number,
  lego: boolean,
): Promise<boolean> {
  const side = size * 16;
  for (const angled of lego ? [false, true] : [false]) {
    const canvas = await renderView(svg, side, angled);
    if (!(await decodes(canvas, text))) return false;
  }
  return true;
}
