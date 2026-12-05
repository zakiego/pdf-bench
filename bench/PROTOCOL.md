# Adapter protocol

Every library gets one small program (an adapter) in its own language. The
harness (`bench/run.py`) starts one adapter process per job and reads one line
of JSON from its stdout.

## Command line

```
<adapter> <task> <budget_ms> <output> <input> [<input>...]
```

| Task | What the adapter does | `output` |
| --- | --- | --- |
| `count` | Open the file and read the page count | unused |
| `extract` | Open the file and get the text of every page, pages joined with `\f` | the text of the last run is written here, after timing |
| `render` | Rasterize pages 1 to 10 (or fewer) at 150 DPI into memory | unused (the CLI tools write PPM files or /dev/null) |
| `merge` | Open every input, append all pages to a new document, save it | the merged PDF |

Each timed run includes opening the file from disk. The file is already in the
OS page cache after the warm-up run.

## Timing loop

1. Run the task once and record it as `first_ms` (warm-up: JIT, lazy init, caches).
2. Repeat the task until the timed runs add up to `budget_ms`, with at least 3
   and at most 20 runs. If the warm-up alone took more than a third of the
   budget, one timed run is enough.

The harness reports the median of the timed runs.

## Output

```json
{"first_ms": 12.3, "times_ms": [9.1, 8.9, 9.0], "pages": 30, "chars": 58191, "version": "7.2.0"}
```

On failure: `{"error": "...", "version": "..."}` and a non-zero exit.

`chars` counts Unicode code points. The command-line adapter also reports
`peak_rss_bytes` for its child process; for everything else the harness reads
the peak from `/usr/bin/time -l`.

## Rules

- Use the library's default or documented way to do the task. No tuning, no
  multi-threading, no caching between runs.
- Encrypted files are opened with the empty user password, the way a viewer
  would. If a library needs a flag to ignore owner restrictions, the adapter
  says so in a comment (only iText does).
- A crash, a timeout (900 s) or an exception counts as a failure for that job.
