#!/usr/bin/env python3
"""Cross-document consistency checks for the GRC package. Stdlib only.

1. Every NIST control ID mentioned in the POA&M, policies, plans, risk register, crosswalk,
   assessment and vendor documents exists in the SSP catalog (data/controls.json).
2. data/controls.json agrees with the vendored lab CSV (status, evidence IDs, threat IDs).
3. Every catalog control has a statement in ssp/SSP.md and a result row in the SAR.
4. POA&M rows are well formed, link to real risks, and carry the risk's residual rating;
   POAM.md lists exactly the IDs in POAM.csv.
5. Risk register scores equal likelihood x impact and match the rating band.
6. Every control whose assessment outcome is not "Satisfied" has an open POA&M item.

Usage: python3 tools/check_consistency.py
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAMILIES = "AC|AT|AU|CA|CM|CP|IA|IR|MA|MP|PE|PL|PM|PS|PT|RA|SA|SC|SE|SI|SR"
CTRL_RE = re.compile(rf"\b(?:{FAMILIES})-\d+(?:\(\d+\))?")
SCANNED = ["poam", "policies", "plans", "risk", "crosswalk", "assessment", "vendor"]
POAM_STATUS = re.compile(r"^(Open|Open \(component not deployed\)|Risk accepted.*|Closed.*)$")
BANDS = [(1, 2, "Low"), (3, 4, "Moderate"), (6, 9, "High")]

errors = []


def err(msg):
    errors.append(msg)


def band(score):
    for lo, hi, name in BANDS:
        if lo <= score <= hi:
            return name
    return None


def split_ids(value):
    return [v.strip() for v in re.split(r"[;,]", value) if v.strip()]


def main():
    data = json.loads((ROOT / "data" / "controls.json").read_text(encoding="utf-8"))
    catalog = {c["id"]: c for c in data["controls"]}

    # 1. control IDs mentioned in supporting documents
    mentions = 0
    for d in SCANNED:
        for path in sorted((ROOT / d).rglob("*")):
            if path.suffix not in (".md", ".csv") or not path.is_file():
                continue
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for cid in CTRL_RE.findall(line):
                    mentions += 1
                    if cid not in catalog:
                        err(f"{path.relative_to(ROOT).as_posix()}:{n}: {cid} is not in the SSP catalog")

    # 2. data vs lab CSV
    with open(ROOT / "data" / "lab-control-mapping.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        cid = row["Control ID"]
        c = catalog.get(cid)
        if c is None:
            err(f"lab CSV control {cid} missing from data/controls.json")
            continue
        if c.get("source") != "lab-csv":
            err(f"{cid}: source should be lab-csv")
        if c.get("csv_status") != row["Status"]:
            err(f"{cid}: csv_status {c.get('csv_status')!r} != CSV {row['Status']!r}")
        for evd in split_ids(row["Evidence ID"]):
            if evd not in c["evidence"]:
                err(f"{cid}: CSV evidence {evd} not cited in data/controls.json")
        if set(split_ids(row["Threat IDs"])) != set(c.get("threats", [])):
            err(f"{cid}: threat IDs differ from CSV")
    csv_ids = {r["Control ID"] for r in rows}
    for cid, c in catalog.items():
        if c["source"] == "lab-csv" and cid not in csv_ids:
            err(f"{cid}: marked lab-csv but not in the CSV")
        for evd in c["evidence"]:
            if evd not in data["evidence"]:
                err(f"{cid}: evidence {evd} not defined")

    # 3. SSP and SAR cover the catalog
    ssp = (ROOT / "ssp" / "SSP.md").read_text(encoding="utf-8")
    sar = (ROOT / "assessment" / "SAP-and-SAR.md").read_text(encoding="utf-8")
    for cid, c in catalog.items():
        if f"### {cid} {c['name']}" not in ssp:
            err(f"ssp/SSP.md has no statement heading for {cid}")
        if not re.search(rf"^\| {re.escape(cid)} \|", sar, re.M):
            err(f"assessment/SAP-and-SAR.md has no result row for {cid}")

    # 5. risk register
    with open(ROOT / "risk" / "risk-register.csv", newline="", encoding="utf-8") as fh:
        risks = {r["Risk ID"]: r for r in csv.DictReader(fh)}
    for rid, r in risks.items():
        for pre in ("Inherent", "Residual"):
            l, i, s = (int(r[f"{pre} likelihood"]), int(r[f"{pre} impact"]), int(r[f"{pre} score"]))
            if l * i != s:
                err(f"{rid}: {pre.lower()} score {s} != {l} x {i}")
        if band(int(r["Residual score"])) != r["Residual rating"]:
            err(f"{rid}: residual rating {r['Residual rating']} does not match score {r['Residual score']}")
        if not all(r[k].strip() for k in ("Cause", "Event", "Consequence", "Treatment", "Owner role")):
            err(f"{rid}: incomplete risk statement")

    # 4. POA&M
    with open(ROOT / "poam" / "POAM.csv", newline="", encoding="utf-8") as fh:
        poam = list(csv.DictReader(fh))
    ids = [p["POAM ID"] for p in poam]
    if len(ids) != len(set(ids)):
        err("POAM.csv has duplicate IDs")
    open_controls = set()
    for p in poam:
        pid = p["POAM ID"]
        ctrls = split_ids(p["Controls"])
        if not ctrls:
            err(f"{pid}: no control")
        for cid in ctrls:
            if cid not in catalog:
                err(f"{pid}: control {cid} not in SSP catalog")
        if p["Risk rating"] not in ("Low", "Moderate", "High"):
            err(f"{pid}: risk rating {p['Risk rating']!r}")
        if not POAM_STATUS.match(p["Status"]):
            err(f"{pid}: status {p['Status']!r} not an allowed value")
        for k in ("Detected", "Scheduled completion"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", p[k]):
                err(f"{pid}: {k} not ISO date")
        if not p["Milestones"].strip() or not p["Responsible role"].strip():
            err(f"{pid}: milestones and responsible role are required")
        rr = p["Related risk"].strip()
        if rr:
            if rr not in risks:
                err(f"{pid}: related risk {rr} not in risk register")
            elif risks[rr]["Residual rating"] != p["Risk rating"]:
                err(f"{pid}: rating {p['Risk rating']} != {rr} residual rating {risks[rr]['Residual rating']}")
            elif risks[rr]["POA&M"] not in ("", pid):
                err(f"{rr} points at {risks[rr]['POA&M']}, but {pid} points at {rr}")
        if not p["Status"].startswith("Closed"):
            open_controls.update(ctrls)
    for rid, r in risks.items():
        if r["POA&M"] and r["POA&M"] not in ids:
            err(f"{rid}: POA&M {r['POA&M']} does not exist")
    md_ids = set(re.findall(r"^\| (POAM-\d{3}) \|", (ROOT / "poam" / "POAM.md").read_text(encoding="utf-8"), re.M))
    if md_ids != set(ids):
        err(f"POAM.md and POAM.csv list different items: {sorted(md_ids ^ set(ids))}")

    # 6. every non-satisfied control is tracked
    for cid, c in catalog.items():
        if c["outcome"] != "Satisfied" and cid not in open_controls:
            err(f"{cid}: outcome {c['outcome']!r} but no open POA&M item")

    print(f"catalog {len(catalog)} controls; {mentions} control mentions scanned; "
          f"{len(poam)} POA&M items; {len(risks)} risks")
    if errors:
        for e in errors:
            print(f"FAIL {e}")
        print(f"{len(errors)} problem(s)")
        return 1
    print("PASS consistency checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
