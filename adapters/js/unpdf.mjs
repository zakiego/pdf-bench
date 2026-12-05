import { readFileSync } from "node:fs";
import { extractText, getDocumentProxy } from "unpdf";
import { run, versionOf } from "./common.mjs";

async function count([path]) {
  const pdf = await getDocumentProxy(new Uint8Array(readFileSync(path)));
  const pages = pdf.numPages;
  await pdf.loadingTask.destroy();
  return { pages };
}

async function extract([path]) {
  const pdf = await getDocumentProxy(new Uint8Array(readFileSync(path)));
  const { totalPages, text } = await extractText(pdf, { mergePages: false });
  await pdf.loadingTask.destroy();
  return { pages: totalPages, text: text.join("\f") };
}

await run({ count, extract }, versionOf("unpdf"));
