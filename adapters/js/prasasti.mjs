import { createRequire } from "node:module";
import { run, versionOf } from "./common.mjs";

// A native (napi-rs) addon published as CommonJS.
const { Document } = createRequire(import.meta.url)("prasasti");

async function count([path]) {
  return { pages: Document.open(path).pageCount };
}

// extractText() defaults to one thread.
async function extract([path]) {
  const pages = Document.open(path).extractText();
  return { pages: pages.length, text: pages.join("\f") };
}

await run({ count, extract }, versionOf("prasasti"));
