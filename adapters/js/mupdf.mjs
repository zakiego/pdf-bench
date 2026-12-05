import { readFileSync, writeFileSync } from "node:fs";
import * as mupdf from "mupdf";
import { run, versionOf } from "./common.mjs";

const open = (path) => mupdf.Document.openDocument(readFileSync(path), "application/pdf");

async function count([path]) {
  const doc = open(path);
  const pages = doc.countPages();
  doc.destroy();
  return { pages };
}

async function extract([path]) {
  const doc = open(path);
  const n = doc.countPages();
  const parts = [];
  for (let i = 0; i < n; i++) {
    const page = doc.loadPage(i);
    const st = page.toStructuredText();
    parts.push(st.asText());
    st.destroy();
    page.destroy();
  }
  doc.destroy();
  return { pages: n, text: parts.join("\f") };
}

async function render([path]) {
  const doc = open(path);
  const n = Math.min(10, doc.countPages());
  const m = mupdf.Matrix.scale(150 / 72, 150 / 72);
  for (let i = 0; i < n; i++) {
    const page = doc.loadPage(i);
    const pix = page.toPixmap(m, mupdf.ColorSpace.DeviceRGB, false, true);
    pix.destroy();
    page.destroy();
  }
  doc.destroy();
  return { pages: n };
}

async function merge(inputs, output) {
  const out = new mupdf.PDFDocument();
  for (const path of inputs) {
    const src = open(path).asPDF();
    const n = src.countPages();
    for (let i = 0; i < n; i++) out.graftPage(-1, src, i);
    src.destroy();
  }
  const buf = out.saveToBuffer("compress");
  writeFileSync(output, buf.asUint8Array());
  const pages = out.countPages();
  buf.destroy();
  out.destroy();
  return { pages };
}

await run({ count, extract, render, merge }, versionOf("mupdf"));
