"""Run the benchmark: every library x task x file, one process per job, one job
at a time. Results append to results/<machine>/raw.jsonl; finished jobs are
skipped on a rerun unless --force.

A fixed control job (bench/control.py) is timed between jobs. Jobs that ran
while the machine was slower than its best are rerun at the end.

Usage:
  uv run bench/run.py                          # everything, into results/m4
  uv run bench/run.py --machine gha-linux      # another results folder
  uv run bench/run.py --libs pypdf lopdf       # some libraries
  uv run bench/run.py --langs Python Rust      # some languages (used by CI shards)
  uv run bench/run.py --tasks extract --docs prose unicode
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import control  # noqa: E402
from corpus import TASK_DOCS, expected_pages, inputs_for  # noqa: E402
from libraries import BY_ID, LIBS, PLATFORM, RUBY  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BIG_DOCS = {"bigtext", "bigscan"}


class Paths:
    def __init__(self, machine: str):
        self.results = ROOT / "results" / machine
        self.raw = self.results / "raw.jsonl"
        self.control = self.results / "control.jsonl"
        self.text = self.results / "text"
        self.out = self.results / "out"


def load_done(p: Paths) -> dict[tuple[str, str, str], dict]:
    done = {}
    if p.raw.exists():
        for line in p.raw.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[(r["lib"], r["task"], r["doc"])] = r
    return done


def time_cmd() -> list[str]:
    # BSD time on macOS reports bytes with -l; GNU time on Linux reports KB with -v.
    return ["/usr/bin/time", "-l"] if PLATFORM == "darwin" else ["/usr/bin/time", "-v"]


def parse_rss(stderr: str) -> int | None:
    m = re.search(r"^\s*(\d+)\s+maximum resident set size", stderr, re.M)
    if m:
        return int(m.group(1))
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", stderr)
    return int(m.group(1)) * 1024 if m else None


TIME_NOISE = re.compile(r"^\s*(\d+\s+[a-z]|Command being timed|Command exited with non-zero status|[A-Z][A-Za-z ()/%:-]+:\s|\d+\.\d+ (real|user|sys))")


def run_job(p: Paths, lib, task: str, doc: str, budget: int, timeout: int) -> dict:
    if task == "extract":
        out = p.text / lib.id.replace("/", "_") / f"{doc}.txt"
    else:
        out = p.out / f"{lib.id.replace('/', '_')}-{task}-{doc}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    cmd = [*time_cmd(), *lib.cmd, task, str(budget), str(out), *inputs_for(task, doc)]
    rec = {"lib": lib.id, "task": task, "doc": doc, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "t": round(time.time(), 1)}
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout,
                              env=lib.full_env(), cwd=ROOT)
    except subprocess.TimeoutExpired:
        rec.update(ok=False, error=f"timeout after {timeout}s", timed_out=True, wall_s=timeout)
        return rec
    finally:
        if task != "extract":
            out.unlink(missing_ok=True)  # merged PDFs are big and only needed for the page check
    rec["wall_s"] = round(time.perf_counter() - t0, 3)
    rec["peak_rss_bytes"] = parse_rss(proc.stderr)
    lines = [l for l in proc.stdout.splitlines() if l.startswith("{")]
    data = {}
    if lines:
        try:
            data = json.loads(lines[-1])
        except json.JSONDecodeError:
            data = {"error": "bad JSON from adapter"}
    if not data:
        tail = [l for l in proc.stderr.splitlines() if l.strip() and not TIME_NOISE.match(l)]
        sig = f"signal {-proc.returncode}" if proc.returncode < 0 else f"exit {proc.returncode}"
        if "Command terminated by signal" in proc.stderr:
            sig = proc.stderr.split("Command terminated by signal", 1)[1].split()[0]
            sig = f"signal {sig}"
        if re.search(r"heap out of memory|out of memory|MemoryError|OutOfMemory|Cannot allocate", proc.stderr):
            data = {"error": f"out of memory ({sig})"}
        else:
            data = {"error": f"crashed ({sig}): {(tail[-1] if tail else '')[:300]}"}
    if data.get("peak_rss_bytes"):  # the CLI adapter reports its child process's peak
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
    ap.add_argument("--machine", default=os.environ.get("PDFBENCH_MACHINE", "m4"))
    ap.add_argument("--libs", nargs="*")
    ap.add_argument("--langs", nargs="*")
    ap.add_argument("--tasks", nargs="*")
    ap.add_argument("--docs", nargs="*")
    ap.add_argument("--skip-docs", nargs="*", default=[])
    ap.add_argument("--budget", type=int, default=2000, help="ms of timed iterations per job")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--big-timeout", type=int, default=1800, help="timeout for the 100 MB and 200 MB files")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--shard", default="1/1", help="K/N: run only the K-th of N slices (for parallel CI jobs)")
    ap.add_argument("--shard-name", default=os.environ.get("PDFBENCH_SHARD", ""),
                    help="name of this CI shard; its rows and control readings carry it")
    ap.add_argument("--reruns", type=int, default=2, help="extra passes over jobs timed on a slowed-down machine")
    a = ap.parse_args()

    p = Paths(a.machine)
    libs = [BY_ID[i] for i in a.libs] if a.libs else LIBS
    libs = [l for l in libs if PLATFORM in l.platforms and (not a.langs or l.lang in a.langs)]
    missing = [l for l in libs if not (Path(l.cmd[0]).exists() or shutil.which(l.cmd[0]))
               or any(Path(x).suffix in {".dll", ".py", ".mjs", ".rb", ".php", ".pl"} and not Path(x).exists() for x in l.cmd[1:])]
    for l in missing:
        print(f"skip {l.id}: adapter not built on this machine", flush=True)
    libs = [l for l in libs if l not in missing]
    done = {} if a.force else load_done(p)
    jobs = [
        (lib, task, doc)
        for lib in libs
        for task in lib.tasks
        if not a.tasks or task in a.tasks
        for doc in TASK_DOCS[task]
        if (not a.docs or doc in a.docs) and doc not in a.skip_docs
    ]
    todo = [j for j in jobs if (j[0].id, j[1], j[2]) not in done]
    skipped = len(jobs) - len(todo)
    k, n = (int(x) for x in a.shard.split("/"))
    if n > 1:
        # Deal jobs out by file first, so the slow big-file jobs spread evenly across slices.
        order = {d: i for i, d in enumerate(dict.fromkeys(d for _, _, d in todo))}
        todo = sorted(todo, key=lambda j: (order[j[2]], j[1], j[0].id))[k - 1::n]
    print(f"{len(todo)} jobs to run ({skipped} already done, slice {a.shard}) -> {p.results}", flush=True)
    p.results.mkdir(parents=True, exist_ok=True)
    if not (p.results / "machine.json").exists():
        (p.results / "machine.json").write_text(json.dumps(machine_info(a.machine, a.shard_name), indent=2))
    readings = control.load(p.control)  # earlier runs on this machine count toward its best
    last_reading = float("-inf")

    def read_control() -> None:
        nonlocal last_reading
        reading = {"shard": a.shard_name, "t": round(time.time(), 1), "ms": control.measure()}
        with p.control.open("a") as f:
            f.write(json.dumps(reading) + "\n")
        readings.append(reading)
        last_reading = time.monotonic()

    for attempt in range(a.reruns + 1):
        ran = []
        for i, (lib, task, doc) in enumerate(todo, 1):
            if time.monotonic() - last_reading >= control.EVERY_S:
                read_control()
            timeout = a.big_timeout if doc in BIG_DOCS else a.timeout
            rec = run_job(p, lib, task, doc, a.budget, timeout)
            if a.shard_name:
                rec["shard"] = a.shard_name
            if a.force or attempt:
                drop_existing(p, lib.id, task, doc)
            with p.raw.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            ran.append((lib, task, doc, rec))
            status = f"{rec['median_ms']:.1f} ms" if rec.get("ok") else f"FAIL {rec.get('error', '')[:80]}"
            print(f"[{i}/{len(todo)}] {lib.id:22} {task:8} {doc:10} {status}", flush=True)
        if not todo:
            break
        read_control()
        near = control.Readings(readings)
        todo = [(lib, task, doc) for lib, task, doc, rec in ran
                if rec.get("ok") and (near.drift(rec) or 0) > control.LIMIT]
        if not todo:
            break
        slower = f"over {round((control.LIMIT - 1) * 100)}% slower than its best"
        if attempt == a.reruns:
            mark = "::warning::" if os.environ.get("GITHUB_ACTIONS") else ""
            print(f"{mark}{len(todo)} jobs were still timed while the machine ran {slower}. score.py flags them.", flush=True)
        else:
            print(f"rerunning {len(todo)} jobs timed while the machine ran {slower}", flush=True)


def drop_existing(p: Paths, lib: str, task: str, doc: str) -> None:
    if not p.raw.exists():
        return
    keep = [l for l in p.raw.read_text().splitlines()
            if l.strip() and (lambda r: (r["lib"], r["task"], r["doc"]) != (lib, task, doc))(json.loads(l))]
    p.raw.write_text("".join(k + "\n" for k in keep))


def machine_info(machine: str, shard: str = "") -> dict:
    def sh(cmd):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True)
            return (out.stdout or out.stderr).strip()
        except OSError:
            return ""

    def first_line(cmd):
        return (sh(cmd).splitlines() or [""])[0]

    if PLATFORM == "darwin":
        cpu = sh(["sysctl", "-n", "machdep.cpu.brand_string"])
        cores = sh(["sysctl", "-n", "hw.ncpu"])
        mem = round(int(sh(["sysctl", "-n", "hw.memsize"]) or 0) / 2**30)
        os_name = f"macOS {platform.mac_ver()[0]}"
    else:
        info = Path("/proc/cpuinfo").read_text() if Path("/proc/cpuinfo").exists() else ""
        m = re.search(r"model name\s*:\s*(.+)", info)
        cpu = m.group(1).strip() if m else platform.processor()
        cores = str(os.cpu_count())
        meminfo = Path("/proc/meminfo").read_text() if Path("/proc/meminfo").exists() else ""
        mm = re.search(r"MemTotal:\s*(\d+)", meminfo)
        mem = round(int(mm.group(1)) / 2**20) if mm else 0
        osr = Path("/etc/os-release").read_text() if Path("/etc/os-release").exists() else ""
        mo = re.search(r'PRETTY_NAME="([^"]+)"', osr)
        os_name = mo.group(1) if mo else platform.platform()
    rustc = shutil.which("rustc") or "/opt/homebrew/opt/rustup/bin/rustc"
    return {
        "id": machine,
        **({"shard": shard} if shard else {}),  # bench/merge.py lists every shard's CPU from this
        "label": os.environ.get("PDFBENCH_MACHINE_LABEL", ""),
        "cpu": cpu,
        "cores": cores,
        "memory_gb": mem,
        "os": os_name,
        "runtimes": {
            "python": sh([str(ROOT / ".venv/bin/python"), "--version"]),
            "node": sh(["node", "--version"]),
            "bun": sh(["bun", "--version"]),
            "deno": first_line(["deno", "--version"]),
            "go": sh(["go", "version"]),
            "rustc": sh([rustc, "--version"]),
            "java": first_line(["java", "-version"]),
            "dotnet": sh([str(ROOT / "vendor/dotnet/dotnet") if (ROOT / "vendor/dotnet/dotnet").exists() else "dotnet", "--version"]),
            "php": first_line(["php", "--version"]),
            "perl": sh(["perl", "-e", "print $^V"]),
            "ruby": sh([RUBY, "--version"]),
            "swift": first_line(["swift", "--version"]) if PLATFORM == "darwin" else "",
        },
        "date": time.strftime("%Y-%m-%d"),
    }


if __name__ == "__main__":
    main()
