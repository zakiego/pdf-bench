import { readFileSync } from "node:fs";
import { PDFiumLibrary } from "@hyzyla/pdfium";
import { run, versionOf } from "./common.mjs";

const lib = await PDFiumLibrary.init();

async function count([path]) {
  const doc = await lib.loadDocument(new Uint8Array(readFileSync(path)));
  const pages = doc.getPageCount();
  doc.destroy();
  return { pages };
}

async function extract([path]) {
  const doc = await lib.loadDocument(new Uint8Array(readFileSync(path)));
  const parts = [];
  for (const page of doc.pages()) {
    parts.push(page.getText());
    page.close?.();
  }
  doc.destroy();
  return { pages: parts.length, text: parts.join("\f") };
}

async function render([path]) {
  const doc = await lib.loadDocument(new Uint8Array(readFileSync(path)));
  const n = Math.min(10, doc.getPageCount());
  for (let i = 0; i < n; i++) {
    const page = doc.getPage(i);
    const r = await page.render({ scale: 150 / 72, render: "bitmap" });
    if (!r.width) throw new Error("empty render");
    page.close?.();
  }
  doc.destroy();
  return { pages: n };
}

await run({ count, extract, render }, versionOf("@hyzyla/pdfium"));
