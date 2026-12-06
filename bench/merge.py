"""Merge the per-shard results folders from CI into results/<machine>.

Every shard runs on its own runner, and runners differ in CPU. The merged
machine.json keeps one entry per shard, so the site can say which is which.

Usage: uv run bench/merge.py --machine gha-linux shards/*
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def merge(shards: list[Path], out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for name in ("raw.jsonl", "control.jsonl"):
        parts = [(d / name).read_text() for d in shards if (d / name).exists()]
        if parts:
            (out / name).write_text("".join(p if p.endswith("\n") else p + "\n" for p in parts))
        else:
            (out / name).unlink(missing_ok=True)  # don't leave the last run's file next to new results
    machines = []
    for d in shards:
        if (d / "text").exists():
            shutil.copytree(d / "text", out / "text", dirs_exist_ok=True)
        if (d / "machine.json").exists():
            machines.append((d.name, json.loads((d / "machine.json").read_text())))
    if not machines:
        return {}
    machine = {k: v for k, v in machines[0][1].items() if k != "shard"}
    machine["shards"] = sorted(
        ({"id": m.get("shard") or folder, "cpu": m.get("cpu"), "cores": m.get("cores"), "memory_gb": m.get("memory_gb")}
         for folder, m in machines),
        key=lambda s: s["id"],
    )
    machine["cpu"] = " / ".join(sorted({s["cpu"] for s in machine["shards"] if s["cpu"]}))
    (out / "machine.json").write_text(json.dumps(machine, indent=2))
    return machine


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", required=True)
    ap.add_argument("shards", nargs="+", type=Path, help="one results folder per shard")
    a = ap.parse_args()
    shards = sorted(d for d in a.shards if d.is_dir())
    machine = merge(shards, ROOT / "results" / a.machine)
    cpus = {s["cpu"] for s in machine.get("shards", [])}
    print(f"{len(shards)} shards on {len(cpus)} CPU models -> results/{a.machine}")


if __name__ == "__main__":
    main()
