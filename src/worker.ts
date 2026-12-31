import type { PyodideInterface } from "pyodide";

async function start(): Promise<PyodideInterface> {
  const runtime = new URL("pyodide.mjs", import.meta.url);
  const { loadPyodide }: typeof import("pyodide") = await import(runtime.href);
  const py = await loadPyodide({ indexURL: new URL(".", runtime).href });
  for (const name of ["segno.whl", "generator.zip" + new URL(import.meta.url).search]) {
    const response = await fetch(name);
    if (!response.ok) throw new Error("Unable to load " + name);
    py.unpackArchive(await response.arrayBuffer(), "zip");
  }
  py.runPython("from src.browser import preview, webp");
  return py;
}

async function processRequest(
  py: PyodideInterface,
  data: { settings: string; file?: Blob; lossless: boolean },
): Promise<unknown> {
  if (data.file && !py.loadedPackages["Pillow"]) await py.loadPackage("pillow");
  const bytes = data.file ? new Uint8Array(await data.file.arrayBuffer()) : undefined;
  const fn = py.globals.get(data.settings ? "preview" : "webp");
  try {
    if (data.settings) return JSON.parse(fn(data.settings, bytes));
    const result = fn(bytes, data.lossless);
    const output = result.toJs();
    result.destroy();
    return output;
  } finally {
    fn.destroy();
  }
}

const engine = start();
self.onmessage = async ({ data }): Promise<void> => {
  try {
    const result = await processRequest(await engine, data);
    self.postMessage({ id: data.id, result });
  } catch (error) {
    const message = String(error)
      .trim()
      .split("\n")
      .pop()
      ?.replace(/^\w+Error: /, "");
    self.postMessage({ id: data.id, error: message });
  }
};
