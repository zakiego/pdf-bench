import PDFParser from "pdf2json";
import { run, versionOf } from "./common.mjs";

function parse(path) {
  return new Promise((resolve, reject) => {
    const p = new PDFParser(null, true);
    p.on("pdfParser_dataError", (e) => reject(e?.parserError ?? e));
    p.on("pdfParser_dataReady", (data) => resolve({ p, data }));
    p.loadPDF(path);
  });
}

async function count([path]) {
  const { data } = await parse(path);
  return { pages: data.Pages.length };
}

async function extract([path]) {
  const { p, data } = await parse(path);
  const raw = p.getRawTextContent();
  // pdf2json separates pages with a "----------------Page (N) Break----------------" line.
  const text = raw.replace(/\r\n/g, "\n").split(/-{16}Page \(\d+\) Break-{16}\n?/).join("\f");
  return { pages: data.Pages.length, text };
}

await run({ count, extract }, versionOf("pdf2json"));
