import { readFileSync } from "node:fs";
import { PDFParse } from "pdf-parse";
import { run, versionOf } from "./common.mjs";

async function count([path]) {
  const parser = new PDFParse({ data: readFileSync(path) });
  const info = await parser.getInfo();
  await parser.destroy();
  return { pages: info.total };
}

async function extract([path]) {
  const parser = new PDFParse({ data: readFileSync(path) });
  const r = await parser.getText();
  await parser.destroy();
  return { pages: r.total, text: r.pages.map((p) => p.text).join("\f") };
}

await run({ count, extract }, versionOf("pdf-parse"));
