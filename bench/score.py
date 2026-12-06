"""Score extracted text against ground truth, judge robustness, and write
results/results.json (the single file the website reads).

Usage: uv run bench/score.py
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

from rapidfuzz.distance import Levenshtein

sys.path.insert(0, str(Path(__file__).parent))
import control  # noqa: E402
from corpus import DOCS, MERGE_ID, MERGE_PAGES, MERGE_SET  # noqa: E402
from libraries import LIBS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results" / "m4"  # set by main() from --machine
ACCURACY_DOCS = ["prose", "unicode", "columns", "tables", "nospaces", "shuffled"]

# One token per CJK character or Hangul syllable, otherwise runs of non-space.
CJK = "぀-ヿ㐀-䶿一-鿿가-힯＀-￯"
TOKEN = re.compile(f"[{CJK}]|[^\\s{CJK}]+")


MARKDOWN = re.compile(r"\*\*|__|\|")
MARKUP_ONLY = re.compile(r"^(-{3,}|#{1,6}|:?-+:?)$")


def tokens(text: str) -> list[str]:
    """NFKC tokens. Markdown table pipes and bold markers count as spaces, so
    Markdown output (PyMuPDF4LLM) is scored on its words, not its markup."""
    text = unicodedata.normalize("NFKC", text).replace("\u00ad", "")
    text = MARKDOWN.sub(" ", text)
    return [t for t in TOKEN.findall(text) if not MARKUP_ONLY.match(t)]


def content_f1(got: list[str], want: list[str]) -> float:
    """Bag-of-tokens F1: did the right words come out, in any order."""
    if not got or not want:
        return 0.0
    overlap = sum((Counter(got) & Counter(want)).values())
    if overlap == 0:
        return 0.0
    p, r = overlap / len(got), overlap / len(want)
    return 2 * p * r / (p + r)


def order_score(got: list[str], want: list[str]) -> float:
    """Normalized token edit similarity: right words in the right order."""
    if not got or not want:
        return 0.0
    return Levenshtein.normalized_similarity(got, want)


def load_raw() -> list[dict]:
    path = RESULTS / "raw.jsonl"
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows[(r["lib"], r["task"], r["doc"])] = r  # last write wins
    return list(rows.values())


def text_of(lib_id: str, doc: str) -> str | None:
    p = RESULTS / "text" / lib_id.replace("/", "_") / f"{doc}.txt"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None


def main() -> None:
    import argparse

    global RESULTS
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", default="m4")
    machine_id = ap.parse_args().machine
    RESULTS = ROOT / "results" / machine_id
    raw = load_raw()
    by = {(r["lib"], r["task"], r["doc"]): r for r in raw}
    libs = [l for l in LIBS if any(r["lib"] == l.id for r in raw)]
    near = control.Readings(control.load(RESULTS / "control.jsonl"))

    runs = []
    for r in raw:
        row = {k: r.get(k) for k in ("lib", "task", "doc", "ok", "error", "median_ms", "min_ms", "first_ms",
                                     "pages", "expected_pages", "chars", "wall_s")}
        row["n"] = len(r.get("times_ms") or [])
        row["peak_rss_mb"] = round(r["peak_rss_bytes"] / 2**20, 1) if r.get("peak_rss_bytes") else None
        if r.get("ok") and r.get("pages") is not None and r.get("expected_pages") is not None:
            row["pages_ok"] = r["pages"] == r["expected_pages"]
        drift = near.drift(r) if r.get("ok") else None
        if drift and drift > control.LIMIT:
            row["drift"] = drift  # timed while the machine ran this much slower than its best
        runs.append(row)

    # Accuracy against ground truth.
    accuracy = []
    truth_tokens = {d: tokens(DOCS[d].truth.read_text(encoding="utf-8")) for d in ACCURACY_DOCS}
    for lib in libs:
        for d in ACCURACY_DOCS:
            r = by.get((lib.id, "extract", d))
            if not r:
                continue
            if not r.get("ok"):
                accuracy.append({"lib": lib.id, "doc": d, "content": 0.0, "order": 0.0, "failed": True})
                continue
            got = tokens(text_of(lib.id, d) or "")
            want = truth_tokens[d]
            accuracy.append({"lib": lib.id, "doc": d, "content": round(content_f1(got, want), 4),
                             "order": round(order_score(got, want), 4)})

    # Robustness.
    iso_chars = [r["chars"] for r in raw if r["task"] == "extract" and r["doc"] == "iso" and r.get("ok") and r.get("chars")]
    iso_median = statistics.median(iso_chars) if iso_chars else 0
    robustness = []
    for lib in libs:
        entry = {"lib": lib.id}
        for doc in ("iso", "aes256", "truncated"):
            ex, ct = by.get((lib.id, "extract", doc)), by.get((lib.id, "count", doc))
            entry[doc] = judge(lib.id, doc, ex, ct, by, iso_median)
        robustness.append(entry)

    versions = {}
    for r in raw:
        if r.get("version") and r["lib"] not in versions:
            versions[r["lib"]] = r["version"]

    docs = [{"id": d.id, "title": d.title, "pages": d.pages, "kind": d.kind, "note": d.note,
             "bytes": d.path.stat().st_size if d.path.exists() else None} for d in DOCS.values()]
    docs.append({"id": MERGE_ID, "title": "Merge: arXiv + IRS + 2,000 pages", "pages": MERGE_PAGES, "kind": "merge",
                 "note": "Inputs: " + ", ".join(MERGE_SET), "bytes": None})

    machine = json.loads((RESULTS / "machine.json").read_text()) if (RESULTS / "machine.json").exists() else {}
    # The control job's best time says how fast each runner is.
    if machine.get("shards"):
        machine["shards"] = [{**s, "control_ms": near.best(s["id"])} for s in machine["shards"]]
    elif len(near.by_shard) == 1:
        machine["control_ms"] = near.best(next(iter(near.by_shard)))

    out = {
        "generated": time.strftime("%Y-%m-%d"),
        "machine": machine,
        "docs": docs,
        "libs": [{"id": l.id, "name": l.name, "lang": l.lang, "engine": l.engine, "native": l.native,
                  "license": l.license, "url": l.url, "tasks": list(l.tasks), "runtime": l.runtime, "note": l.note,
                  "variant_of": l.variant_of, "version": versions.get(l.id)} for l in libs],
        "runs": runs,
        "accuracy": accuracy,
        "robustness": robustness,
    }
    (RESULTS / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    data = ROOT / "site" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / f"{machine_id}.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    index = []
    for d in sorted((ROOT / "results").iterdir()):
        mj = d / "machine.json"
        if (d / "raw.jsonl").exists() and mj.exists() and (data / f"{d.name}.json").exists():
            m = json.loads(mj.read_text())
            index.append({"id": d.name, "label": m.get("label") or d.name, "cpu": m.get("cpu"), "os": m.get("os"),
                          "date": m.get("date")})
    index.sort(key=lambda m: m["id"] != "m4")  # the reference machine first
    (data / "machines.json").write_text(json.dumps(index, indent=1))
    drifted = sum(1 for r in runs if r.get("drift"))
    print(f"{len(libs)} libs, {len(runs)} runs ({drifted} timed on a slowed-down machine), {len(accuracy)} accuracy rows"
          f" -> results/{machine_id}/results.json")


def judge(lib_id, doc, ex, ct, by, iso_median) -> dict:
    """pass / partial / fail / n/a for one robustness file."""
    want = DOCS[doc].pages
    if not ex and not ct:
        return {"status": "n/a"}
    detail = {}
    if ct:
        detail["pages"] = ct.get("pages") if ct.get("ok") else None
        if not ct.get("ok"):
            detail["error"] = (ct.get("error") or "")[:160]
    if ex:
        detail["chars"] = ex.get("chars") if ex.get("ok") else None
        if not ex.get("ok"):
            detail["error"] = (ex.get("error") or "")[:160]
    count_ok = ct is None or (ct.get("ok") and ct.get("pages") == want)
    if doc == "iso":
        text_ok = ex is None or (ex.get("ok") and (ex.get("chars") or 0) >= 0.5 * iso_median)
        text_some = ex is not None and ex.get("ok") and (ex.get("chars") or 0) > 0
    elif doc == "aes256":
        mine, plain = text_of(lib_id, "aes256"), text_of(lib_id, "irs")
        if ex is None:
            text_ok, text_some = True, False
        elif not ex.get("ok") or not mine:
            text_ok, text_some = False, False
        else:
            ref = tokens(plain) if plain else []
            sim = content_f1(tokens(mine), ref) if ref else 0.0
            detail["match_plain"] = round(sim, 3)
            text_ok, text_some = sim >= 0.95, sim > 0.1
    else:  # truncated: any recovered pages and text is a win
        recovered = (ct or {}).get("pages") or 0
        chars = (ex or {}).get("chars") or 0
        if ct is not None and ex is not None:
            text_ok = ct.get("ok") and ex.get("ok") and recovered >= 1 and chars > 1000
        elif ct is not None:
            text_ok = ct.get("ok") and recovered >= 1
        else:
            text_ok = ex.get("ok") and chars > 1000
        count_ok = True
        text_some = bool((ct and ct.get("ok")) or (ex and ex.get("ok")))
        detail["status"] = "pass" if text_ok else ("partial" if text_some else "fail")
        return detail
    if count_ok and text_ok:
        detail["status"] = "pass"
    elif (ct and ct.get("ok")) or text_some:
        detail["status"] = "partial"
    else:
        detail["status"] = "fail"
    return detail


if __name__ == "__main__":
    main()
