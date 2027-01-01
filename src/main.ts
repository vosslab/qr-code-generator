import catalog from "../data/lego_catalog.json";
import { checkPreview, decodes, renderView } from "./scan";

function element(id: string): HTMLElement {
  return document.getElementById(id)!;
}
function input(id: string): HTMLInputElement {
  return element(id) as HTMLInputElement;
}
function select(id: string): HTMLSelectElement {
  return element(id) as HTMLSelectElement;
}
const editor = element("editor") as HTMLFormElement;
const photo = element("preview") as HTMLImageElement;
const status = element("status");
const format = select("format");
const scale = input("scale");
const download = element("download") as HTMLButtonElement;
const model = element("ldr") as HTMLButtonElement;
const list = element("csv") as HTMLButtonElement;
const bundle = element("bundle") as HTMLButtonElement;
const verify = element("verify") as HTMLButtonElement;
const scan = element("scan");
const payload = element("text") as HTMLTextAreaElement;
const copy = element("copy") as HTMLButtonElement;
const pieces = select("pieces");
const board = select("board");
const version = new URL(import.meta.url).search;
const worker = new Worker(new URL("worker.js" + version, import.meta.url), { type: "module" });

interface Layout {
  svg: string;
  count: number;
  saved: number;
  ldr: string;
  csv: string;
}
interface Settings {
  size: number;
  grid: number;
  limit: number;
  symbol: string;
  optimize: boolean;
  command: string;
}
type Design = Settings & Layout;
let design: Design | undefined;
let revision = 0;
let timer = 0;

const styles = {
  square: "Square",
  rounded: "Rounded",
  circle: "Circle",
  "gapped-square": "Gapped square",
  "gapped-circle": "Gapped circle",
  "lego-bubbles": "LEGO Bubbles",
  "lego-mondrian": "LEGO Mondrian",
};
for (const [value, name] of Object.entries(styles)) {
  const label = document.createElement("label");
  const radio = document.createElement("input");
  radio.type = "radio";
  radio.name = "style";
  radio.value = value;
  radio.checked = value === "square";
  const image = new Image(160, 160);
  image.alt = "";
  image.src = "styles/" + value + ".webp" + version;
  label.append(radio, image, name);
  element("gallery").append(label);
}
pieces.add(new Option("Four colors", ""));
for (const color of catalog.colors) {
  pieces.add(new Option(color.name));
  if ([...catalog.available["3811"], ...catalog.available["4186"]].includes(color.name))
    board.add(new Option(color.name));
}

function swatch(menu: HTMLSelectElement): void {
  const color = catalog.colors.find((c) => c.name === menu.value);
  menu.style.borderLeft = color ? "1.3rem solid " + color.hex : "";
}
function fail(message: string): void {
  status.className = "error";
  status.textContent = message;
}
function updateExport(): void {
  const svg = format.value === "SVG";
  const webp = format.value === "WebP";
  scale.disabled = svg;
  element("scaleLabel").hidden = svg;
  element("webp").hidden = !webp;
  download.textContent = "Download " + format.value;
  copy.textContent = "Copy command";
  copy.disabled = download.disabled = !design;
  bundle.disabled = list.disabled = model.disabled = !design?.count;
  verify.disabled = !design;
  const command = element("command");
  command.textContent = "";
  if (!design) return;
  const pixels = design.size * scale.valueAsNumber;
  status.className = "";
  status.textContent = design.count
    ? design.grid +
      " × " +
      design.grid +
      " grid on " +
      design.size +
      " × " +
      design.size +
      " studs · " +
      design.count +
      " pieces"
    : "";
  if (design.saved) status.textContent += " · " + design.saved + " saved";
  if (!svg && (!scale.validity.valid || pixels > design.limit)) {
    fail("Use 1 to " + Math.floor(design.limit / design.size) + " pixels per unit or choose SVG.");
    copy.disabled = download.disabled = true;
    return;
  }
  if (!svg) status.textContent += (design.count ? " · " : "") + pixels + " × " + pixels + " px";
  command.textContent =
    design.command +
    (svg ? "" : " --box-size " + scale.valueAsNumber) +
    (webp && input("lossless").checked ? " --lossless" : "") +
    " -o qr." +
    format.value.toLowerCase();
}
function refresh(event?: Event): void {
  const style: string = (editor.elements.namedItem("style") as RadioNodeList).value;
  const lego = style.startsWith("lego");
  const bubbles = style === "lego-bubbles";
  const optimize = bubbles && input("optimize").checked;
  element("optimization").hidden = !bubbles;
  element("scan-note").hidden = !optimize;
  verify.hidden = optimize;
  bundle.hidden = !lego;
  scan.textContent = "";
  scan.className = "";
  if ((event?.target as HTMLInputElement)?.name === "style" && lego) {
    pieces.options[0]!.hidden = bubbles;
    pieces.value = bubbles ? "Lime" : "";
    board.value = bubbles ? "Bright Green" : "White";
  }
  swatch(board);
  swatch(pieces);
  element("lego").hidden = element("build").hidden = !lego;
  element("standard").hidden = lego;
  element("unit").textContent = lego ? "Pixels per stud" : "Pixels per module";
  const file = lego ? undefined : input("logo").files?.[0];
  element("remove").hidden = !file;
  const gradient = input("gradient").checked;
  element("second").hidden = !gradient;
  input("paper").disabled = input("clear").checked;
  const text = payload.value;
  const fill = input("fill").checked;
  element("border").textContent = fill
    ? "Leave three more studs of plain background around the board for scanning."
    : "Keep all four border studs on the board.";
  const colors = lego
    ? { fill, foreground: pieces.value || undefined, background: board.value }
    : {
        foreground: gradient ? undefined : input("ink").value,
        gradient: gradient ? [input("ink").value, input("end").value] : undefined,
        background: input("clear").checked ? "transparent" : input("paper").value,
        logo: file?.name,
      };
  revision++;
  clearTimeout(timer);
  design = undefined;
  updateExport();
  status.className = "";
  status.textContent = photo.hidden
    ? "Loading QR generator..."
    : optimize
      ? "Optimizing pieces..."
      : "Updating...";
  element("meta").textContent = "";
  if (!text) {
    photo.hidden = true;
    fail("Enter text or a URL.");
    return;
  }
  const settings = JSON.stringify({ text, style, optimize, ...colors });
  timer = window.setTimeout(() => worker.postMessage({ settings, file, id: revision }), 120);
}
function save(blob: Blob, extension: string): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "qr." + extension;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
async function saveImage(file: Blob, extension: string, id: number): Promise<void> {
  if (design?.optimize && extension !== "zip") {
    if (!(await decodes(await renderView(file), payload.value))) {
      if (id === revision) {
        updateExport();
        fail("ZXing could not read this export. Increase pixels per stud or use SVG.");
      }
      return;
    }
  }
  if (id !== revision) return;
  save(file, extension);
  updateExport();
}

async function showPreview(data: Settings & { finalists: Layout[] }, id: number): Promise<void> {
  const { finalists, ...settings } = data;
  for (const layout of finalists) {
    if (settings.optimize) {
      status.textContent = "Checking " + layout.count + " pieces with ZXing...";
      const passed = await checkPreview(layout.svg, payload.value, settings.size, true);
      if (id !== revision) return;
      if (!passed) continue;
      scan.textContent = "ZXing read the flat and simulated angled previews.";
    }
    design = { ...settings, ...layout };
    if (photo.src) URL.revokeObjectURL(photo.src);
    photo.src = URL.createObjectURL(new Blob([layout.svg], { type: "image/svg+xml" }));
    photo.hidden = false;
    element("meta").textContent = "QR version " + settings.symbol;
    updateExport();
    return;
  }
  photo.hidden = true;
  fail("No layout passed both ZXing checks. Change colors or turn off Use fewer pieces.");
}

worker.onmessage = async ({ data }): Promise<void> => {
  if (data.id !== revision) return;
  if (data.error) {
    photo.hidden = !design;
    updateExport();
    fail(data.error);
    return;
  }
  try {
    if (data.result instanceof Uint8Array) {
      const type = data.zip ? "application/zip" : "image/webp";
      await saveImage(new Blob([data.result], { type }), data.zip ? "zip" : "webp", data.id);
    } else {
      await showPreview(data.result, data.id);
    }
  } catch {
    if (data.id !== revision) return;
    photo.hidden = !design;
    updateExport();
    fail("Could not check the image. Reload the page or turn off Use fewer pieces.");
  }
};
worker.onerror = (): void => fail("Generator failed to load. Reload this page to retry.");

async function exportImage(event: SubmitEvent): Promise<void> {
  event.preventDefault();
  if (!design || download.disabled) return;
  if (format.value === "SVG") {
    save(new Blob([design.svg], { type: "image/svg+xml" }), "svg");
    return;
  }
  const id = revision;
  const side = design.size * scale.valueAsNumber;
  download.disabled = true;
  try {
    await photo.decode();
    if (id !== revision) return;
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = side;
    canvas.getContext("2d")!.drawImage(photo, 0, 0, side, side);
    canvas.toBlob((file) => {
      if (id !== revision) return;
      if (!file) {
        download.disabled = false;
        fail("Image too large. Reduce pixel size or choose SVG.");
        return;
      }
      if (format.value === "WebP") {
        worker.postMessage({ file, lossless: input("lossless").checked, id });
      } else {
        void saveImage(file, "png", id).catch(() => {
          if (id !== revision) return;
          updateExport();
          fail("Could not verify the PNG. Try SVG.");
        });
      }
    });
  } catch {
    if (id === revision) {
      download.disabled = false;
      fail("Cannot render image. Try a smaller size or SVG.");
    }
  }
}
editor.oninput = refresh;
editor.onsubmit = exportImage;
for (const control of [format, scale, input("lossless")])
  control.oninput = (): void => {
    if (design) revision++;
    updateExport();
  };
model.onclick = (): void => save(new Blob([design!.ldr], { type: "text/plain" }), "ldr");
list.onclick = (): void => save(new Blob([design!.csv], { type: "text/csv" }), "csv");
bundle.onclick = async (): Promise<void> => {
  if (!design) return;
  const id = revision;
  const { svg, ldr, csv, size } = design;
  bundle.disabled = true;
  try {
    const view = await renderView(svg, size * 16, true);
    const file = await new Promise<Blob | null>((resolve) => view.toBlob(resolve));
    if (id !== revision) return;
    if (!file) throw new Error("No angled image");
    worker.postMessage({ id, file, bundle: { svg, ldr, csv } });
  } catch {
    if (id !== revision) return;
    bundle.disabled = false;
    fail("Could not prepare the ZIP. Download the individual files.");
  }
};
verify.onclick = async (): Promise<void> => {
  if (!design) return;
  const current = design;
  const { svg, size, count } = design;
  verify.disabled = true;
  scan.className = "";
  scan.textContent = "Checking preview...";
  try {
    const passed = await checkPreview(svg, payload.value, size, Boolean(count));
    if (design !== current) return;
    const views = count ? "the flat and simulated angled previews" : "the preview on white";
    scan.textContent = passed
      ? "ZXing read " + views + "."
      : "ZXing could not verify " + views + ".";
    if (!passed) scan.className = "error";
  } catch {
    if (design === current) scan.textContent = "ZXing unavailable. Test with a phone.";
  } finally {
    if (design === current) verify.disabled = false;
  }
};
element("remove").onclick = (): void => {
  input("logo").value = "";
  refresh();
};
copy.onclick = async (): Promise<void> => {
  try {
    await navigator.clipboard.writeText(element("command").textContent!);
    copy.textContent = "Copied";
  } catch {
    copy.textContent = "Select the command above to copy it";
  }
};
refresh();
