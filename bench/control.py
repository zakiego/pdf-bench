"""A fixed CPU job the harness times between benchmark jobs.

The work never changes, so a slower reading means the machine got slower, not
the job. bench/run.py reruns jobs that were timed while the machine was slow,
and bench/score.py flags whatever is still slow after that.

Readings live in results/<machine>/control.jsonl, one per line:
  {"shard": "python-1", "t": 1796553727.4, "ms": 21.3}
"""

from __future__ import annotations

import bisect
import hashlib
import json
import statistics
import time
import zlib
from pathlib import Path

EVERY_S = 60  # take a new reading once the last one is this old
LIMIT = 1.15  # a job has drifted when the machine ran this much slower than its best reading
RUNS = 15
SLACK_S = 0.2  # job and reading times are rounded to 0.1 s

_payload: bytes | None = None


def measure() -> float:
    """Median ms to deflate and hash 1 MB of repeatable bytes."""
    global _payload
    if _payload is None:
        _payload = b"".join(hashlib.sha256(i.to_bytes(4, "big")).hexdigest().encode() for i in range(16384))
    times = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        hashlib.sha256(zlib.compress(_payload, 6)).digest()
        times.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(times), 3)


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class Readings:
    """Control readings grouped by shard, in time order."""

    def __init__(self, readings: list[dict]):
        self.by_shard: dict[str, list[tuple[float, float]]] = {}
        for r in readings:
            self.by_shard.setdefault(r.get("shard") or "", []).append((r["t"], r["ms"]))
        for rows in self.by_shard.values():
            rows.sort()

    def best(self, shard: str) -> float | None:
        """The fastest reading on a shard: that machine at its best."""
        rows = self.by_shard.get(shard or "")
        return min(ms for _, ms in rows) if rows else None

    def drift(self, row: dict) -> float | None:
        """How much slower than its best the machine was around one job.

        Takes the slower of the last reading before the job and the first one
        after it. None when the job has no start time or no reading near it.
        """
        rows = self.by_shard.get(row.get("shard") or "")
        if not rows or row.get("t") is None:
            return None
        start, end = row["t"], row["t"] + (row.get("wall_s") or 0)
        times = [t for t, _ in rows]
        before = bisect.bisect_right(times, start + SLACK_S) - 1
        after = bisect.bisect_left(times, end - SLACK_S)
        near = [rows[i][1] for i in (before, after) if 0 <= i < len(rows)]
        if not near:
            return None
        return round(max(near) / min(ms for _, ms in rows), 2)
