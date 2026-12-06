// Shared harness glue for the JS adapters. See bench/PROTOCOL.md.
// Runs unchanged on Node, Bun and Deno.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_ITER = 20;
const here = dirname(fileURLToPath(import.meta.url));
export const nodeModules = join(here, "node_modules");

export function versionOf(pkg) {
  return JSON.parse(readFileSync(join(nodeModules, pkg, "package.json"), "utf8")).version;
}

// Code points without building an array (a 100 MB text would blow the heap).
function codePoints(s) {
  let n = s.length;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff) n--;
  }
  return n;
}

export async function run(tasks, version) {
  const [task, budgetMs, output, ...inputs] = process.argv.slice(2);
  const budget = Number(budgetMs);
  const fn = tasks[task];
  if (!fn) {
    console.log(JSON.stringify({ error: "unsupported task " + task }));
    process.exit(3);
  }
  let result, first;
  const times = [];
  try {
    let t0 = performance.now();
    result = await fn(inputs, output);
    first = performance.now() - t0;
    const minIter = first * 3 > budget ? 1 : 3;
    let sum = 0;
    while (times.length < MAX_ITER && (times.length < minIter || sum < budget)) {
      t0 = performance.now();
      result = await fn(inputs, output);
      const ms = performance.now() - t0;
      times.push(ms);
      sum += ms;
    }
  } catch (e) {
    console.error(e?.stack ?? e);
    console.log(JSON.stringify({ error: String(e?.message ?? e).slice(0, 500), version }));
    process.exit(1);
  }
  const text = result.text ?? null;
  if (task === "extract" && text !== null) writeFileSync(output, text);
  console.log(
    JSON.stringify({
      first_ms: first,
      times_ms: times,
      pages: result.pages,
      chars: text === null ? null : codePoints(text),
      version,
    }),
  );
  process.exit(0);
}
