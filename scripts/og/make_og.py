"""Write scripts/og/og.html from the M4 results. Capture it at 1200x630 as site/og.png.

Usage: uv run scripts/og/make_og.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / "results/m4/results.json").read_text())
libs = {l["id"]: l for l in d["libs"]}
primary = [l for l in d["libs"] if not l["variant_of"]]
runs = [r for r in d["runs"] if r["task"] == "extract" and r["doc"] == "huge" and r["ok"] and not libs[r["lib"]]["variant_of"]]
runs.sort(key=lambda r: r["median_ms"])
top = runs[:7]
color = {"Python": "#338ced", "Rust": "#e76624", "Go": "#00a888", "JavaScript": "#d28e05", "Java": "#e24d8b",
         "C#": "#0aac23", "Ruby": "#9887ef", "C/C++": "#eb6263"}
best = 2000 / (top[0]["median_ms"] / 1000)
bars = "".join(
    f'<div class="r"><span>{libs[r["lib"]]["name"]}</span><i style="width:{2000 / (r["median_ms"] / 1000) / best * 100:.1f}%;'
    f'background:{color.get(libs[r["lib"]]["lang"], "#8a8f98")}"></i></div>'
    for r in top
)
langs = len({l["lang"] for l in primary})
mark = (
    '<svg width="40" height="40" viewBox="0 0 32 32"><path d="M7 3h13l6 6v20H7z" fill="none" stroke="#f7f8f8" '
    'stroke-width="2" stroke-linejoin="round"/><path d="M20 3v6h6" fill="none" stroke="#f7f8f8" stroke-width="2" '
    'stroke-linejoin="round"/><rect x="11" y="13" width="11" height="2.6" rx="1.3" fill="#f7f8f8"/><rect x="11" y="18" '
    'width="7" height="2.6" rx="1.3" fill="#f7f8f8" opacity=".7"/><rect x="11" y="23" width="4" height="2.6" rx="1.3" '
    'fill="#f7f8f8" opacity=".45"/></svg>'
)
template = (ROOT / "scripts/og/og.html").read_text()
head = template.split("<body>", 1)[0]
body = (
    f'<body><div class="l"><div class="brand">{mark}pdf-bench</div>'
    f"<div><h1>{len(primary)} PDF libraries tested on the same files</h1></div>"
    f"<p>Speed, accuracy and hard files in {langs} languages</p><div class=\"dom\">pdf-bench.zakiego.com</div></div>"
    f'<div class="stage"><div class="cap">Pages per second, text extraction</div>{bars}</div></body></html>'
)
(ROOT / "scripts/og/og.html").write_text(head + body)
print(f"{len(primary)} libraries, {langs} languages")
