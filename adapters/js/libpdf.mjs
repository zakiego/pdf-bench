import { readFileSync, writeFileSync } from "node:fs";
import { PDF } from "@libpdf/core";
import { run, versionOf } from "./common.mjs";

const load = (path) => PDF.load(new Uint8Array(readFileSync(path)));

async function count([path]) {
  return { pages: (await load(path)).getPageCount() };
}

async function extract([path]) {
  const pdf = await load(path);
  const parts = pdf.getPages().map((page) => page.extractText().text);
  return { pages: parts.length, text: parts.join("\f") };
}

async function merge(inputs, output) {
  const merged = await PDF.merge(inputs.map((p) => new Uint8Array(readFileSync(p))));
  writeFileSync(output, await merged.save());
  return { pages: merged.getPageCount() };
}

await run({ count, extract, merge }, versionOf("@libpdf/core"));
