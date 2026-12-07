#!/usr/bin/env python3
"""Render the generated sections of ssp/SSP.md and assessment/SAP-and-SAR.md from data/controls.json.

Only text between the markers below is replaced; everything else in those files is hand-written.
    <!-- BEGIN GENERATED:<name> -->  ...  <!-- END GENERATED:<name> -->

Usage: python3 tools/render_docs.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STATUS_LABEL = {"implemented": "Implemented", "partial": "Partially implemented", "planned": "Planned"}
ORIG_LABEL = {"system-specific": "System-specific", "shared": "Shared (provider + system)",
              "inherited": "Inherited (provider)"}


def family_order(cid):
    m = re.fullmatch(r"([A-Z]{2})-(\d+)(?:\((\d+)\))?", cid)
    return (m.group(1), int(m.group(2)), int(m.group(3) or 0))


def evidence_md(data, evd):
    info = data["evidence"][evd]
    lab = data["lab"]
    links = []
    for p in info["paths"]:
        if info.get("local"):
            links.append(f"[`{p}`](../{p})")
        else:
            links.append(f"[`{p}`]({lab['repo']}/blob/{lab['commit']}/{p})")
    return f"**{evd}**: " + ", ".join(links)


def role_title(data, rid):
    return next(r["title"] for r in data["roles"] if r["id"] == rid)


def comp_title(data, key):
    return next(c["title"] for c in data["components"] if c["key"] == key)


def render_ssp_controls(data):
    ctrls = sorted(data["controls"], key=lambda c: family_order(c["id"]))
    out = []
    out.append("| Control | Name | Status | Origination | Responsible role | Source |")
    out.append("|---|---|---|---|---|---|")
    for c in ctrls:
        src = "lab CSV" if c["source"] == "lab-csv" else "this package"
        out.append(f"| [{c['id']}](#{anchor(c)}) | {c['name']} | {STATUS_LABEL[c['status']]} | "
                   f"{ORIG_LABEL[c['origination']]} | {role_title(data, c['role'])} | {src} |")
    out.append("")
    for c in ctrls:
        out.append(f"### {c['id']} {c['name']}")
        out.append("")
        out.append(f"- **Implementation status:** {STATUS_LABEL[c['status']]}"
                   + (f" (lab CSV: {c['csv_status']})" if c.get("csv_status") else ""))
        out.append(f"- **Control origination:** {ORIG_LABEL[c['origination']]}")
        out.append(f"- **Responsible role:** {role_title(data, c['role'])}")
        if c.get("threats"):
            out.append(f"- **Threats addressed:** {', '.join(c['threats'])}")
        out.append("")
        out.append(c["statement"])
        out.append("")
        if c.get("by_component"):
            out.append("| Component | Implementation |")
            out.append("|---|---|")
            for key, text in c["by_component"].items():
                out.append(f"| {comp_title(data, key)} | {text} |")
            out.append("")
        out.append(f"**Validation:** {c['validation']}")
        out.append("")
        out.append("**Evidence:** " + "; ".join(evidence_md(data, e) for e in c["evidence"]))
        out.append("")
    return "\n".join(out)


def anchor(c):
    text = f"{c['id']} {c['name']}".lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def render_origination(data):
    meaning = {
        "inherited": "Provided entirely by the cloud provider; the system only consumes the service",
        "shared": "Provider supplies the mechanism; the system configures, scopes or reviews it",
        "system-specific": "Implemented and operated by the system",
    }
    out = ["| Origination | Meaning in this plan | Count | Controls |", "|---|---|---|---|"]
    for key in ("inherited", "shared", "system-specific"):
        ids = [c["id"] for c in sorted(data["controls"], key=lambda c: family_order(c["id"])) if c["origination"] == key]
        out.append(f"| {ORIG_LABEL[key]} | {meaning[key]} | {len(ids)} | {', '.join(ids)} |")
    return "\n".join(out)


def render_sar_table(data):
    ctrls = sorted(data["controls"], key=lambda c: family_order(c["id"]))
    out = ["| Control | Method | Evidence | Outcome | Result and notes |", "|---|---|---|---|---|"]
    for c in ctrls:
        out.append(f"| {c['id']} | {', '.join(c['method'])} | {', '.join(c['evidence'])} | "
                   f"{c['outcome']} | {c['result']} |")
    counts = {}
    for c in ctrls:
        counts[c["outcome"]] = counts.get(c["outcome"], 0) + 1
    out.append("")
    out.append("Totals: " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + f" (of {len(ctrls)}).")
    return "\n".join(out)


def replace_block(path, name, body):
    text = path.read_text(encoding="utf-8")
    begin, end = f"<!-- BEGIN GENERATED:{name} -->", f"<!-- END GENERATED:{name} -->"
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise SystemExit(f"{path}: markers for {name} not found")
    body = body.replace("<suffix>", "&lt;suffix&gt;")  # GitHub would treat <suffix> as an HTML tag
    new = pattern.sub(lambda _: f"{begin}\n<!-- Do not edit: rendered by tools/render_docs.py from data/controls.json -->\n\n{body}\n\n{end}", text)
    if new != text:
        path.write_text(new, encoding="utf-8", newline="\n")
        print(f"updated {path.relative_to(ROOT).as_posix()} [{name}]")
    else:
        print(f"unchanged {path.relative_to(ROOT).as_posix()} [{name}]")


def main():
    data = json.loads((ROOT / "data" / "controls.json").read_text(encoding="utf-8"))
    replace_block(ROOT / "ssp" / "SSP.md", "control-implementation", render_ssp_controls(data))
    replace_block(ROOT / "ssp" / "SSP.md", "origination", render_origination(data))
    replace_block(ROOT / "assessment" / "SAP-and-SAR.md", "sar-results", render_sar_table(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
