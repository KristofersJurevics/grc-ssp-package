#!/usr/bin/env python3
"""Render the control coverage heatmap (docs/demo/coverage-heatmap.svg).

Reads data/controls.json and poam/POAM.csv. One column per control family,
one tile per control. Tile fill is the assessment outcome (one accent colour at
three tint levels, also written on the tile), the second line gives the outcome
code, and Pn is the number of POA&M items that cite the control. Every value in the SVG comes from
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

# One accent, three tint levels. Status is also written as text on every tile.
ACCENT = "#2b8a3e"
OUTCOME = OrderedDict(
    [
        # outcome: (fill, ink, tile label, border)
        ("Satisfied", (ACCENT, "#ffffff", "SAT", ACCENT)),
        ("Partially satisfied", ("#cfe6d4", "#000000", "PART", ACCENT)),
        ("To be executed", ("#ffffff", "#000000", "TBE", "#000000")),
    ]
)
ORIGIN = {"system-specific": "SYS", "shared": "SHR", "inherited": "INH"}
INK = "#000000"
MUTED = "#4a4a4a"
RULE = "#000000"
HAIR = "#d9d9d9"
FONT = '"Arial Narrow","Roboto Condensed","Liberation Sans Narrow",Arial,sans-serif'

TILE_W, TILE_H, GAP = 88, 48, 5
COL_W = TILE_W + 8
LEFT = 24
BANDS = [["AC", "AU", "CA", "CM", "CP", "IA", "IR"], ["PL", "RA", "SA", "SC", "SI", "SR"]]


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
    bands = [[f for f in band if f in fams] for band in BANDS]
    missing = [f for f in fams if not any(f in band for band in bands)]
    if missing:  # a new family lands in the second band rather than disappearing
        bands[-1].extend(missing)

    outcomes = Counter(c["outcome"] for c in controls)
    origins = Counter(c["origination"] for c in controls)
    cited = sum(1 for c in controls if poam[c["id"]])
    lab_rows = sum(1 for c in controls if c["source"] == "lab-csv")

    ncols = max(len(b) for b in bands)
    width = LEFT * 2 + COL_W * ncols - (COL_W - TILE_W)
    o: list[str] = []
    a = o.append
    body: list[str] = []
    y = 104
    for band in bands:
        tallest = max(len(fams[f]) for f in band)
        band_top = y
        body.append(f'<line x1="{LEFT}" y1="{y}" x2="{width - LEFT}" y2="{y}" stroke="{RULE}" stroke-width="1"/>')
        for i, fam in enumerate(band):
            items = fams[fam]
            x = LEFT + i * COL_W
            body.append(f'<text x="{x}" y="{y + 20}" class="hd">{fam}</text>')
            body.append(f'<text x="{x + TILE_W}" y="{y + 20}" class="sm" fill="{MUTED}" text-anchor="end">{len(items)}</text>')
            for j, c in enumerate(items):
                ty = y + 30 + j * (TILE_H + GAP)
                fill, ink, label, border = OUTCOME[c["outcome"]]
                n = poam[c["id"]]
                tip = (
                    f'{c["id"]} {c["name"]}\nOutcome: {c["outcome"]}\nOrigination: {c["origination"]}\n'
                    f'Evidence: {", ".join(c["evidence"])}\nPOA&M: {", ".join(poam_ids.get(c["id"], [])) or "none"}'
                )
                body.append(f"<g><title>{escape(tip)}</title>")
                body.append(f'<rect x="{x + 0.5}" y="{ty + 0.5}" width="{TILE_W - 1}" height="{TILE_H - 1}" fill="{fill}" stroke="{border}" stroke-width="1"/>')
                body.append(f'<text x="{x + 6}" y="{ty + 20}" fill="{ink}" class="id">{escape(c["id"])}</text>')
                body.append(f'<text x="{x + 6}" y="{ty + 39}" fill="{ink}" class="sm">{label}</text>')
                if n:
                    body.append(f'<text x="{x + TILE_W - 6}" y="{ty + 39}" fill="{ink}" class="sm" text-anchor="end" style="font-weight:700">P{n}</text>')
                body.append("</g>")
        y = band_top + 30 + tallest * (TILE_H + GAP) + 14
    for i in range(1, ncols):  # hairline column grid
        gx = LEFT + i * COL_W - (COL_W - TILE_W) / 2
        body.insert(0, f'<line x1="{gx}" y1="104" x2="{gx}" y2="{y}" stroke="{HAIR}" stroke-width="1"/>')
    body.append(f'<line x1="{LEFT}" y1="{y}" x2="{width - LEFT}" y2="{y}" stroke="{RULE}" stroke-width="1"/>')

    # legend: one entry per line so it stays readable when the image is scaled down
    ly = y + 26
    legend = []
    for name, (fill, ink, label, border) in OUTCOME.items():
        legend.append(f'<rect x="{LEFT + 0.5}" y="{ly - 12.5}" width="26" height="16" fill="{fill}" stroke="{border}"/>')
        legend.append(f'<text x="{LEFT + 13}" y="{ly}" fill="{ink}" class="lg" text-anchor="middle" style="font-size:11px">{label}</text>')
        legend.append(f'<text x="{LEFT + 34}" y="{ly}" class="lg">{name}: {outcomes[name]}</text>')
        ly += 25
    legend.append(f'<text x="{LEFT}" y="{ly}" class="lg"><tspan style="font-weight:700">Pn</tspan>  number of POA&amp;M items citing the control ({len(poam_rows)} items cite {cited} controls)</text>')
    ly += 25
    orig = ", ".join(f"{ORIGIN[k]} {k} {origins[k]}" for k in ORIGIN if origins[k])
    legend.append(f'<text x="{LEFT}" y="{ly}" class="lg">Origination: {escape(orig)}</text>')
    ly += 28
    legend.append(f'<text x="{LEFT}" y="{ly}" class="sm" fill="{MUTED}">Source: data/controls.json, poam/POAM.csv. Rendered by tools/render_heatmap.py.</text>')
    ly += 19
    legend.append(f'<text x="{LEFT}" y="{ly}" class="sm" fill="{MUTED}">Self-assessment of a lab system. No ATO.</text>')
    height = ly + 20

    title = "Control coverage, Azure IAM Zero Trust Lab SSP"
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">')
    a(f"<title>{escape(title)}</title>")
    a(f"<style>text{{font-family:{FONT};font-stretch:condensed;fill:{INK}}}"
      " .id{font-size:17px;font-weight:700} .sm{font-size:14px} .hd{font-size:17px;font-weight:700}"
      " .lg{font-size:17px} .t{font-size:26px;font-weight:700}</style>")
    a(f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" fill="#ffffff" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{LEFT}" y="38" class="t">{escape(title)}</text>')
    a(f'<text x="{LEFT}" y="66" class="lg">{len(controls)} controls: {lab_rows} from the lab mapping, '
      f'{len(controls) - lab_rows} added by this package. NIST SP 800-53 Rev 5.</text>')
    a(f'<text x="{LEFT}" y="88" class="lg" fill="{MUTED}">Tiles grouped by family. Fill = assessment outcome.</text>')
    o += body + legend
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
