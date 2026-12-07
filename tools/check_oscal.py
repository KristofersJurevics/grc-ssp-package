#!/usr/bin/env python3
"""Structural checks for oscal/ssp.json. Stdlib only.

This is NOT validation against the official NIST OSCAL JSON schema (that needs the schema file
and a JSON Schema validator, neither of which this offline stdlib tool has). It checks the fields
the OSCAL 1.1 SSP model marks as required, reference integrity inside the document, and that
every control in data/lab-control-mapping.csv has an implemented-requirement.

Usage: python3 tools/check_oscal.py [--ssp oscal/ssp.json] [--csv data/lab-control-mapping.csv]
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[45][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
CTRL_RE = re.compile(r"^[a-z]{2}-\d+(\.\d+)?$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")
FIPS = {"fips-199-low", "fips-199-moderate", "fips-199-high"}
IMPL_STATES = {"implemented", "partial", "planned", "alternative", "not-applicable"}
COMP_STATES = {"under-development", "operational", "disposition", "other"}
SYS_STATES = {"operational", "under-development", "under-major-modification", "disposition", "other"}
COMP_TYPES = {"this-system", "system", "interconnection", "software", "hardware", "service", "policy",
              "physical", "process-procedure", "plan", "guidance", "standard", "validation"}

errors = []


def err(msg):
    errors.append(msg)


def need(obj, key, where):
    if not isinstance(obj, dict) or key not in obj or obj[key] in (None, "", [], {}):
        err(f"{where}: missing required '{key}'")
        return None
    return obj[key]


def to_oscal(cid):
    m = re.fullmatch(r"([A-Z]{2})-(\d+)(?:\((\d+)\))?", cid.strip())
    if not m:
        raise ValueError(cid)
    fam, num, enh = m.groups()
    return f"{fam.lower()}-{num}" + (f".{enh}" if enh else "")


def collect_uuids(node, seen, path="$"):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "uuid":
                if not isinstance(v, str) or not UUID_RE.match(v):
                    err(f"{path}.uuid: not an RFC 4122 v4/v5 UUID: {v!r}")
                elif v in seen:
                    err(f"{path}.uuid: duplicate {v}")
                else:
                    seen.add(v)
            collect_uuids(v, seen, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            collect_uuids(v, seen, f"{path}[{i}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ssp", default=str(ROOT / "oscal" / "ssp.json"))
    ap.add_argument("--csv", default=str(ROOT / "data" / "lab-control-mapping.csv"))
    args = ap.parse_args()

    doc = json.loads(Path(args.ssp).read_text(encoding="utf-8"))
    ssp = need(doc, "system-security-plan", "$")
    if ssp is None:
        return report()

    for key in ("uuid", "metadata", "import-profile", "system-characteristics",
                "system-implementation", "control-implementation"):
        need(ssp, key, "ssp")

    seen = set()
    collect_uuids(ssp, seen)

    # metadata
    md = ssp.get("metadata", {})
    for key in ("title", "last-modified", "version", "oscal-version"):
        need(md, key, "metadata")
    if not re.fullmatch(r"1\.1\.\d+", str(md.get("oscal-version", ""))):
        err(f"metadata.oscal-version must be 1.1.x, got {md.get('oscal-version')!r}")
    if not TS_RE.match(str(md.get("last-modified", ""))):
        err("metadata.last-modified is not an RFC 3339 timestamp with offset")
    role_ids = {r.get("id") for r in md.get("roles", [])}
    party_ids = {p.get("uuid") for p in md.get("parties", [])}
    for rp in md.get("responsible-parties", []):
        if rp.get("role-id") not in role_ids:
            err(f"responsible-party role-id {rp.get('role-id')!r} not defined in metadata.roles")
        for pu in rp.get("party-uuids", []):
            if pu not in party_ids:
                err(f"responsible-party party-uuid {pu} not defined in metadata.parties")

    # import-profile
    href = (ssp.get("import-profile") or {}).get("href", "")
    if "SP800-53" not in href or "rev5" not in href.lower() or "MODERATE" not in href:
        err(f"import-profile.href does not point at the 800-53 Rev 5 moderate baseline: {href!r}")

    # system-characteristics
    sc = ssp.get("system-characteristics", {})
    for key in ("system-ids", "system-name", "description", "system-information",
                "status", "authorization-boundary"):
        need(sc, key, "system-characteristics")
    if sc.get("security-sensitivity-level") not in FIPS:
        err("system-characteristics.security-sensitivity-level is not a FIPS 199 level")
    sil = need(sc, "security-impact-level", "system-characteristics") or {}
    for obj in ("security-objective-confidentiality", "security-objective-integrity",
                "security-objective-availability"):
        if sil.get(obj) not in FIPS:
            err(f"security-impact-level.{obj} is not a FIPS 199 level")
    if (sc.get("status") or {}).get("state") not in SYS_STATES:
        err("system-characteristics.status.state invalid")
    need(sc.get("authorization-boundary", {}), "description", "authorization-boundary")
    its = (sc.get("system-information") or {}).get("information-types", [])
    if not its:
        err("system-information.information-types is empty")
    high_water = {"confidentiality": 0, "integrity": 0, "availability": 0}
    rank = {"fips-199-low": 1, "fips-199-moderate": 2, "fips-199-high": 3}
    for i, it in enumerate(its):
        w = f"information-types[{i}]"
        for key in ("uuid", "title", "description"):
            need(it, key, w)
        for obj in ("confidentiality", "integrity", "availability"):
            imp = need(it, f"{obj}-impact", w) or {}
            if imp.get("base") not in FIPS:
                err(f"{w}.{obj}-impact.base invalid")
            sel = imp.get("selected", imp.get("base"))
            if sel != imp.get("base") and not imp.get("adjustment-justification"):
                err(f"{w}.{obj}-impact adjusted without adjustment-justification")
            high_water[obj] = max(high_water[obj], rank.get(sel, 0))
    for obj, v in high_water.items():
        if rank.get(sil.get(f"security-objective-{obj}")) != v:
            err(f"security-impact-level for {obj} does not equal the high-water mark of the information types")

    # system-implementation
    si = ssp.get("system-implementation", {})
    users = need(si, "users", "system-implementation") or []
    comps = need(si, "components", "system-implementation") or []
    comp_ids = set()
    this_system = 0
    for i, c in enumerate(comps):
        w = f"components[{i}]"
        for key in ("uuid", "type", "title", "description", "status"):
            need(c, key, w)
        if c.get("type") not in COMP_TYPES:
            err(f"{w}.type {c.get('type')!r} not an OSCAL component type")
        if (c.get("status") or {}).get("state") not in COMP_STATES:
            err(f"{w}.status.state invalid")
        this_system += c.get("type") == "this-system"
        comp_ids.add(c.get("uuid"))
    if this_system != 1:
        err(f"expected exactly one this-system component, found {this_system}")
    for i, u in enumerate(users):
        need(u, "uuid", f"users[{i}]")
        for r in u.get("role-ids", []):
            if r not in role_ids:
                err(f"users[{i}] role-id {r!r} not defined")

    # control-implementation
    ci = ssp.get("control-implementation", {})
    need(ci, "description", "control-implementation")
    reqs = need(ci, "implemented-requirements", "control-implementation") or []
    resource_ids = {r.get("uuid") for r in (ssp.get("back-matter") or {}).get("resources", [])}
    present = set()
    for i, r in enumerate(reqs):
        cid = r.get("control-id", "")
        w = f"implemented-requirements[{i}] ({cid})"
        need(r, "uuid", w)
        if not CTRL_RE.match(cid):
            err(f"{w}: control-id not in OSCAL form")
        if cid in present:
            err(f"{w}: duplicate control-id")
        present.add(cid)
        for rr in r.get("responsible-roles", []):
            if rr.get("role-id") not in role_ids:
                err(f"{w}: responsible role {rr.get('role-id')!r} not defined")
        stmts = need(r, "statements", w) or []
        for s in stmts:
            if s.get("statement-id") != f"{cid}_smt":
                err(f"{w}: statement-id {s.get('statement-id')!r} should be {cid}_smt")
            bcs = need(s, "by-components", f"{w}.statement") or []
            for bc in bcs:
                for key in ("component-uuid", "uuid", "description"):
                    need(bc, key, f"{w}.by-component")
                if bc.get("component-uuid") not in comp_ids:
                    err(f"{w}: by-component references unknown component {bc.get('component-uuid')}")
                st = (bc.get("implementation-status") or {}).get("state")
                if st is not None and st not in IMPL_STATES:
                    err(f"{w}: implementation-status {st!r} invalid")
        for ln in r.get("links", []):
            h = ln.get("href", "")
            if h.startswith("#") and h[1:] not in resource_ids:
                err(f"{w}: link {h} does not resolve to a back-matter resource")
        if not r.get("links"):
            err(f"{w}: no evidence link")

    # every lab CSV control must be present
    with open(args.csv, newline="", encoding="utf-8") as fh:
        csv_ids = [row["Control ID"] for row in csv.DictReader(fh)]
    missing = [c for c in csv_ids if to_oscal(c) not in present]
    for c in missing:
        err(f"control {c} from the lab CSV has no implemented-requirement")

    print(f"checked {Path(args.ssp).name}: {len(reqs)} implemented-requirements, "
          f"{len(csv_ids)} lab CSV controls, {len(comps)} components, {len(seen)} UUIDs")
    return report()


def report():
    if errors:
        for e in errors:
            print(f"FAIL {e}")
        print(f"{len(errors)} problem(s)")
        return 1
    print("PASS structural checks (not a schema validation)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
