# pdf-bench

Benchmark of PDF libraries across languages. Read `README.md` for what it measures and `bench/PROTOCOL.md` for the adapter contract.

## Layout

- `corpus/`: `fetch.py` downloads the real PDFs (SHA-256 pinned), `generate.py` builds the synthetic ones with ground-truth text.
- `adapters/<lang>/`: one adapter per library. Each follows `bench/PROTOCOL.md` exactly.
- `bench/libraries.py`: the registry. Adding a library means an adapter plus one `Lib(...)` entry.
- `bench/run.py`: runs every job, appends to `results/raw.jsonl`, skips finished jobs on a rerun.
- `bench/control.py`: the fixed job timed between benchmark jobs. `run.py` reruns jobs timed on a slowed-down machine, `score.py` flags the rest.
- `bench/merge.py`: merges the CI shard folders and keeps each shard's CPU in `machine.json`.
- `bench/score.py`: scores text against ground truth and writes `results/results.json` and `site/results.json`.
- `site/`: the static results page (plain HTML, CSS and JS, no build step).

## Rules

- Run one benchmark job at a time on a quiet machine. Never run builds or other heavy work while `bench/run.py` is going.
- Never change an adapter to favor one library. Use the library's documented default for each task.
- Keep the site free of a build step and of npm dependencies.
- Code, comments and commits in English. Conventional Commits.

## Deploy

The site is a Worker named `pdf-bench` that serves `site/` as static assets (`wrangler.jsonc`), on the Zakiego Lab Cloudflare account, at pdf-bench.zakiego.com. Deploy with `npx wrangler deploy` logged in to that account. After changing results, run `uv run bench/score.py` first so `site/results.json` is fresh.
