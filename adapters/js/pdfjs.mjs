import { readFileSync } from "node:fs";
import { join } from "node:path";
import { getDocument } from "pdfjs-dist/legacy/build/pdf.mjs";
import { createCanvas } from "@napi-rs/canvas";
import { run, versionOf, nodeModules } from "./common.mjs";

const base = join(nodeModules, "pdfjs-dist");
const open = (path) =>
  getDocument({
    data: new Uint8Array(readFileSync(path)),
    verbosity: 0,
    standardFontDataUrl: join(base, "standard_fonts") + "/",
    cMapUrl: join(base, "cmaps") + "/",
    cMapPacked: true,
    isEvalSupported: false,
  }).promise;

async function count([path]) {
  const doc = await open(path);
  const pages = doc.numPages;
  await doc.loadingTask.destroy();
  return { pages };
}

async function extract([path]) {
  const doc = await open(path);
  const parts = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const page = await doc.getPage(i);
    const tc = await page.getTextContent();
    parts.push(tc.items.map((it) => (it.str ?? "") + (it.hasEOL ? "\n" : "")).join(""));
    page.cleanup();
  }
  const pages = doc.numPages;
  await doc.loadingTask.destroy();
  return { pages, text: parts.join("\f") };
}

async function render([path]) {
  const doc = await open(path);
  const n = Math.min(10, doc.numPages);
  for (let i = 1; i <= n; i++) {
    const page = await doc.getPage(i);
    const viewport = page.getViewport({ scale: 150 / 72 });
    const canvas = createCanvas(Math.ceil(viewport.width), Math.ceil(viewport.height));
    await page.render({ canvas, canvasContext: canvas.getContext("2d"), viewport }).promise;
    page.cleanup();
  }
  await doc.loadingTask.destroy();
  return { pages: n };
}

await run({ count, extract, render }, versionOf("pdfjs-dist"));
