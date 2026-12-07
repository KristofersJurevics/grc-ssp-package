#!/usr/bin/env python3
"""Render the control coverage heatmap (docs/demo/coverage-heatmap.svg).

Reads data/controls.json and poam/POAM.csv. One column per control family,
one tile per control. Tile colour is the assessment outcome, the second line
is the status icon and origination, and the badge in the corner is the number
of POA&M items that cite the control. Every value in the SVG comes from
those two files; nothing is typed in by hand.

    python tools/render_heatmap.py           # write the SVG
    python tools/render_heatmap.py --check   # exit 1 if the committed SVG is stale

Standard library only.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "demo" / "coverage-heatmap.svg"

# status palette: fill, text ink, icon, legend label
OUTCOME = OrderedDict(
    [
        ("Satisfied", ("#0aac23", "#ffffff", "✓")),
        ("Partially satisfied", ("#fbb315", "#0b0b0b", "◐")),
        ("To be executed", ("#8b949e", "#ffffff", "○")),
    ]
)
ORIGIN = {"system-specific": "SYS", "shared": "SHR", "inherited": "INH"}
CRITICAL = "#dc3c3d"
INK = "#1f2328"
MUTED = "#59636e"
SURFACE = "#ffffff"

TILE_W, TILE_H, GAP = 70, 44, 4
COL_W = TILE_W + 8
LEFT, TOP = 24, 110


def family(cid: str) -> str:
    return cid.split("-")[0]


def sort_key(cid: str):
    fam, rest = cid.split("-", 1)
    m = re.match(r"(\d+)(?:\((\d+)\))?", rest)
    return (fam, int(m.group(1)), int(m.group(2) or 0))


def load():
    data = json.loads((ROOT / "data" / "controls.json").read_text(encoding="utf-8"))
    poam: Counter = Counter()
    poam_ids: dict[str, list[str]] = {}
    with open(ROOT / "poam" / "POAM.csv", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        for cid in [c.strip() for c in row["Controls"].split(";") if c.strip()]:
            poam[cid] += 1
            poam_ids.setdefault(cid, []).append(f'{row["POAM ID"]} ({row["Risk rating"]})')
    return data, rows, poam, poam_ids


def render() -> str:
    data, poam_rows, poam, poam_ids = load()
    controls = sorted(data["controls"], key=lambda c: sort_key(c["id"]))
    fams: "OrderedDict[str, list[dict]]" = OrderedDict()
    for c in controls:
        fams.setdefault(family(c["id"]), []).append(c)
    tallest = max(len(v) for v in fams.values())

    width = LEFT * 2 + COL_W * len(fams) - 8
    grid_h = tallest * (TILE_H + GAP)
    legend_y = TOP + grid_h + 22
    height = legend_y + 70

    outcomes = Counter(c["outcome"] for c in controls)
    origins = Counter(c["origination"] for c in controls)
    cited = sum(1 for c in controls if poam[c["id"]])
    lab_rows = sum(1 for c in controls if c["source"] == "lab-csv")

    o: list[str] = []
    a = o.append
    title = "Control coverage: Azure IAM Zero Trust Lab SSP"
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">')
    a(f"<title>{escape(title)}</title>")
    a('<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}'
      ' .id{font-size:12px;font-weight:600} .sm{font-size:10.5px} .hd{font-size:13px;font-weight:600}</style>')
    a(f'<rect width="{width}" height="{height}" rx="8" fill="{SURFACE}" stroke="#d1d9e0"/>')
    a(f'<text x="{LEFT}" y="34" fill="{INK}" style="font-size:18px;font-weight:600">{escape(title)}</text>')
    summary = (
        f'{len(controls)} controls ({lab_rows} from the lab mapping, {len(controls) - lab_rows} added by this package). '
        + ", ".join(f"{outcomes[k]} {k}" for k in OUTCOME if outcomes[k])
        + f". {len(poam_rows)} POA&amp;M items cite {cited} controls."
    )
    a(f'<text x="{LEFT}" y="58" fill="{MUTED}" style="font-size:13px">{summary}</text>')

    for i, (fam, items) in enumerate(fams.items()):
        x = LEFT + i * COL_W
        a(f'<text x="{x + TILE_W / 2}" y="{TOP - 14}" fill="{INK}" class="hd" text-anchor="middle">{fam}</text>')
        a(f'<text x="{x + TILE_W / 2}" y="{TOP - 2}" fill="{MUTED}" class="sm" text-anchor="middle">{len(items)}</text>')
        for j, c in enumerate(items):
            y = TOP + 6 + j * (TILE_H + GAP)
            fill, ink, icon = OUTCOME[c["outcome"]]
            tip = (
                f'{c["id"]} {c["name"]}\nOutcome: {c["outcome"]}\nOrigination: {c["origination"]}\n'
                f'Evidence: {", ".join(c["evidence"])}\nPOA&M: {", ".join(poam_ids.get(c["id"], [])) or "none"}'
            )
            a(f"<g><title>{escape(tip)}</title>")
            a(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" rx="4" fill="{fill}"/>')
            a(f'<text x="{x + 7}" y="{y + 18}" fill="{ink}" class="id">{escape(c["id"])}</text>')
            a(f'<text x="{x + 7}" y="{y + 35}" fill="{ink}" class="sm">{icon} {ORIGIN[c["origination"]]}</text>')
            n = poam[c["id"]]
            if n:
                cx, cy = x + TILE_W - 11, y + 30
                a(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{CRITICAL}" stroke="{SURFACE}" stroke-width="2"/>')
                a(f'<text x="{cx}" y="{cy + 3.5}" fill="#ffffff" class="sm" text-anchor="middle" style="font-weight:600">{n}</text>')
            a("</g>")

    # legend
    lx = LEFT
    for name, (fill, ink, icon) in OUTCOME.items():
        a(f'<rect x="{lx}" y="{legend_y}" width="16" height="16" rx="3" fill="{fill}"/>')
        a(f'<text x="{lx + 22}" y="{legend_y + 12.5}" fill="{INK}" style="font-size:12.5px">{icon} {name} ({outcomes[name]})</text>')
        lx += 44 + len(name) * 7 + 22
    a(f'<circle cx="{lx + 8}" cy="{legend_y + 8}" r="8" fill="{CRITICAL}"/>')
    a(f'<text x="{lx + 8}" y="{legend_y + 11.5}" fill="#ffffff" class="sm" text-anchor="middle" style="font-weight:600">n</text>')
    a(f'<text x="{lx + 22}" y="{legend_y + 12.5}" fill="{INK}" style="font-size:12.5px">POA&amp;M items citing the control</text>')
    orig = ", ".join(f"{ORIGIN[k]} {k} ({origins[k]})" for k in ORIGIN if origins[k])
    a(f'<text x="{LEFT}" y="{legend_y + 38}" fill="{MUTED}" style="font-size:12px">Origination: {escape(orig)}</text>')
    a(f'<text x="{LEFT}" y="{legend_y + 56}" fill="{MUTED}" style="font-size:12px">'
      f"Generated by tools/render_heatmap.py from data/controls.json and poam/POAM.csv. Self-assessment of a lab, not an ATO.</text>")
    a("</svg>")
    return "\n".join(o) + "\n"


def main() -> int:
    svg = render()
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != svg:
            print(f"{OUT.relative_to(ROOT).as_posix()} is stale: run python tools/render_heatmap.py")
            return 1
        print(f"unchanged {OUT.relative_to(ROOT).as_posix()}")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
