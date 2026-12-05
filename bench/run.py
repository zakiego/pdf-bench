"""Run the benchmark: every library x task x file, one process per job, one job
at a time. Results append to results/raw.jsonl; finished jobs are skipped on a
rerun unless --force.

Usage:
  uv run bench/run.py                     # everything
  uv run bench/run.py --libs pypdf lopdf  # some libraries
  uv run bench/run.py --tasks extract --docs prose unicode
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from corpus import DOCS, TASK_DOCS, expected_pages, inputs_for  # noqa: E402
from libraries import LIBS, BY_ID  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RAW = RESULTS / "raw.jsonl"
TEXT = RESULTS / "text"
OUT = RESULTS / "out"


def load_done() -> dict[tuple[str, str, str], dict]:
    done = {}
    if RAW.exists():
        for line in RAW.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[(r["lib"], r["task"], r["doc"])] = r
    return done


def parse_rss(stderr: str) -> int | None:
    m = re.search(r"^\s*(\d+)\s+maximum resident set size", stderr, re.M)
    return int(m.group(1)) if m else None


def run_job(lib, task: str, doc: str, budget: int, timeout: int) -> dict:
    if task == "extract":
        out = TEXT / lib.id.replace("/", "_") / f"{doc}.txt"
    else:
        out = OUT / f"{lib.id.replace('/', '_')}-{task}-{doc}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    cmd = ["/usr/bin/time", "-l", *lib.cmd, task, str(budget), str(out), *inputs_for(task, doc)]
    rec = {"lib": lib.id, "task": task, "doc": doc, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout,
                           env=lib.full_env(), cwd=ROOT)
    except subprocess.TimeoutExpired:
        rec.update(ok=False, error=f"timeout after {timeout}s", timed_out=True, wall_s=timeout)
        return rec
    rec["wall_s"] = round(time.perf_counter() - t0, 3)
    rec["peak_rss_bytes"] = parse_rss(p.stderr)
    lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
    data = {}
    if lines:
        try:
            data = json.loads(lines[-1])
        except json.JSONDecodeError:
            data = {"error": "bad JSON from adapter"}
    if not data:
        tail = [l for l in p.stderr.splitlines() if "maximum resident" not in l and l.strip()]
        crash = next((l for l in reversed(tail) if not re.match(r"^\s*\d+\s+[a-z]", l)), "")
        data = {"error": f"crashed (exit {p.returncode}): {crash[:300]}"}
    if data.get("peak_rss_bytes"):  # CLI adapter reports the child process's peak
        rec["peak_rss_bytes"] = data.pop("peak_rss_bytes")
    rec["version"] = data.get("version")
    if "error" in data:
        rec.update(ok=False, error=data["error"])
        return rec
    times = data["times_ms"]
    rec.update(
        ok=True,
        first_ms=round(data["first_ms"], 3),
        times_ms=[round(t, 3) for t in times],
        median_ms=round(statistics.median(times), 3),
        min_ms=round(min(times), 3),
        pages=data.get("pages"),
        chars=data.get("chars"),
        expected_pages=expected_pages(task, doc),
    )
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--libs", nargs="*")
    ap.add_argument("--tasks", nargs="*")
    ap.add_argument("--docs", nargs="*")
    ap.add_argument("--budget", type=int, default=3000, help="ms of timed iterations per job")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    libs = [BY_ID[i] for i in a.libs] if a.libs else LIBS
    done = {} if a.force else load_done()
    jobs = [
        (lib, task, doc)
        for lib in libs
        for task in lib.tasks
        if not a.tasks or task in a.tasks
        for doc in TASK_DOCS[task]
        if not a.docs or doc in a.docs
    ]
    todo = [j for j in jobs if (j[0].id, j[1], j[2]) not in done]
    print(f"{len(todo)} jobs to run ({len(jobs) - len(todo)} already done)", flush=True)
    RESULTS.mkdir(exist_ok=True)
    if not (RESULTS / "machine.json").exists():
        (RESULTS / "machine.json").write_text(json.dumps(machine_info(), indent=2))
    for n, (lib, task, doc) in enumerate(todo, 1):
        rec = run_job(lib, task, doc, a.budget, a.timeout)
        if a.force:
            drop_existing(lib.id, task, doc)
        with RAW.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        status = f"{rec['median_ms']:.1f} ms" if rec.get("ok") else f"FAIL {rec.get('error', '')[:80]}"
        print(f"[{n}/{len(todo)}] {lib.id:22} {task:8} {doc:10} {status}", flush=True)


def drop_existing(lib: str, task: str, doc: str) -> None:
    if not RAW.exists():
        return
    keep = [l for l in RAW.read_text().splitlines()
            if l.strip() and (lambda r: (r["lib"], r["task"], r["doc"]) != (lib, task, doc))(json.loads(l))]
    RAW.write_text("".join(k + "\n" for k in keep))


def machine_info() -> dict:
    def sh(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        except OSError:
            return ""

    return {
        "cpu": sh(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "cores": sh(["sysctl", "-n", "hw.ncpu"]),
        "memory_gb": round(int(sh(["sysctl", "-n", "hw.memsize"]) or 0) / 2**30),
        "os": f"macOS {platform.mac_ver()[0]}",
        "runtimes": {
            "python": sh([str(ROOT / ".venv/bin/python"), "--version"]),
            "node": sh(["node", "--version"]),
            "bun": sh(["bun", "--version"]),
            "deno": sh(["deno", "--version"]).splitlines()[0] if sh(["deno", "--version"]) else "",
            "go": sh(["go", "version"]),
            "rustc": sh(["/opt/homebrew/opt/rustup/bin/rustc", "--version"]),
            "java": (subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines() or [""])[0],
            "ruby": sh(["/opt/homebrew/opt/ruby/bin/ruby", "--version"]),
            "swift": sh(["swift", "--version"]).splitlines()[0] if sh(["swift", "--version"]) else "",
        },
        "date": time.strftime("%Y-%m-%d"),
    }


if __name__ == "__main__":
    main()
