import { readFileSync, writeFileSync } from "node:fs";
import { PDFDocument } from "pdf-lib";
import { run, versionOf } from "./common.mjs";

const load = (path) => PDFDocument.load(readFileSync(path), { ignoreEncryption: true, updateMetadata: false });

async function count([path]) {
  return { pages: (await load(path)).getPageCount() };
}

async function merge(inputs, output) {
  const out = await PDFDocument.create();
  for (const path of inputs) {
    const src = await load(path);
    const pages = await out.copyPages(src, src.getPageIndices());
    for (const p of pages) out.addPage(p);
  }
  writeFileSync(output, await out.save());
  return { pages: out.getPageCount() };
}

await run({ count, merge }, versionOf("pdf-lib"));
