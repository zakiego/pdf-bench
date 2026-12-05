import { PdfReader } from "pdfreader";
import { run, versionOf } from "./common.mjs";

// pdfreader streams text items with x/y positions; we start a new line when y changes
// and join items on the same line with a space, as the pdfreader README does.
function read(path) {
  return new Promise((resolve, reject) => {
    const pages = [];
    let lines = null;
    let lastY = null;
    new PdfReader().parseFileItems(path, (err, item) => {
      if (err) return reject(err instanceof Error ? err : new Error(err?.parserError ?? JSON.stringify(err)));
      if (!item) return resolve(pages.map((p) => p.join("\n")));
      if (item.page) {
        lines = [];
        pages.push(lines);
        lastY = null;
      } else if (item.text !== undefined) {
        if (lastY !== null && item.y === lastY) lines[lines.length - 1] += " " + item.text;
        else lines.push(item.text);
        lastY = item.y;
      }
    });
  });
}

async function extract([path]) {
  const pages = await read(path);
  return { pages: pages.length, text: pages.join("\f") };
}

await run({ extract }, versionOf("pdfreader"));
