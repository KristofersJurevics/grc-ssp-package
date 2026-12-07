#!/usr/bin/env python3
"""Generate oscal/ssp.json (OSCAL 1.1.x system-security-plan) from data/controls.json.

Stdlib only. Output is deterministic: UUIDs are derived with uuid5 from stable names and
the timestamp comes from the data file, so re-running on unchanged data gives identical bytes.

Usage: python3 tools/build_oscal.py [--data data/controls.json] [--out oscal/ssp.json]
"""
import argparse
import json
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = "https://github.com/Saivignesh-1177/grc-ssp-package/ns/oscal"
UUID_NS = uuid.UUID("6f1c3b0e-2d8a-5b6e-9c41-7a2f0d3e8b55")

STATUS = {"implemented": "implemented", "partial": "partial", "planned": "planned"}
ORIGINATION = {"system-specific": "system-specific", "shared": "shared", "inherited": "inherited"}


def uid(*parts):
    return str(uuid.uuid5(UUID_NS, "/".join(parts)))


def oscal_control_id(cid):
    """AC-6(1) -> ac-6.1"""
    m = re.fullmatch(r"([A-Z]{2})-(\d+)(?:\((\d+)\))?", cid)
    if not m:
        raise ValueError(f"bad control id {cid!r}")
    fam, num, enh = m.groups()
    return f"{fam.lower()}-{num}" + (f".{enh}" if enh else "")


def fips(level):
    return f"fips-199-{level}"


def evidence_href(data, path, local):
    if local:
        return f"../{path}"
    lab = data["lab"]
    return f"{lab['repo']}/blob/{lab['commit']}/{path}"


def build(data):
    doc, system = data["document"], data["system"]
    comps = {c["key"]: c for c in data["components"]}
    comp_uuid = {k: uid("component", k) for k in comps}
    party_uuid = uid("party", "organization")

    # --- back-matter: one resource per evidence ID -------------------------------------------
    resources, ev_uuid = [], {}
    for evd, info in data["evidence"].items():
        ev_uuid[evd] = uid("evidence", evd)
        resources.append({
            "uuid": ev_uuid[evd],
            "title": f"{evd}: {info['title']}",
            "props": [{"name": "type", "value": "evidence" if not info.get("local") else "plan", "ns": NS}],
            "rlinks": [{"href": evidence_href(data, p, info.get("local"))} for p in info["paths"]],
        })
    resources.append({
        "uuid": uid("resource", "lab-csv"),
        "title": "Lab control mapping (source of truth for lab controls)",
        "rlinks": [{"href": "../data/lab-control-mapping.csv"},
                   {"href": f"{data['lab']['repo']}/blob/{data['lab']['commit']}/controls/control-mapping.csv"}],
    })

    # --- metadata ---------------------------------------------------------------------------
    metadata = {
        "title": doc["title"],
        "last-modified": doc["last_modified"],
        "version": doc["version"],
        "oscal-version": doc["oscal_version"],
        "roles": [{"id": r["id"], "title": r["title"], "description": r["description"]} for r in data["roles"]],
        "parties": [{"uuid": party_uuid, "type": "organization", "name": doc["organization"]}],
        "responsible-parties": [{"role-id": r["id"], "party-uuids": [party_uuid]}
                                for r in data["roles"] if r["id"] != "authorizing-official"],
        "remarks": data["role_note"],
    }

    # --- system characteristics -------------------------------------------------------------
    cat = system["categorization"]
    info_types = []
    for it in system["information_types"]:
        entry = {
            "uuid": uid("info-type", it["key"]),
            "title": it["title"],
            "description": it["description"],
            "categorizations": [{"system": "https://doi.org/10.6028/NIST.SP.800-60v2r1",
                                 "information-type-ids": [it["sp800_60_id"]]}],
        }
        for obj, key in (("confidentiality-impact", "c"), ("integrity-impact", "i"), ("availability-impact", "a")):
            base, selected, why = it[key]
            imp = {"base": fips(base), "selected": fips(selected)}
            if base != selected:
                imp["adjustment-justification"] = why
            entry[obj] = imp
        info_types.append(entry)

    system_characteristics = {
        "system-ids": [{"identifier-type": "https://ietf.org/rfc/rfc4122", "id": uid("system", system["id"])},
                       {"identifier-type": NS, "id": system["id"]}],
        "system-name": system["name"],
        "system-name-short": system["short_name"],
        "description": system["description"],
        "security-sensitivity-level": fips(cat["overall"]),
        "system-information": {"information-types": info_types},
        "security-impact-level": {
            "security-objective-confidentiality": fips(cat["confidentiality"]),
            "security-objective-integrity": fips(cat["integrity"]),
            "security-objective-availability": fips(cat["availability"]),
        },
        "status": {"state": system["status"], "remarks": system["status_remarks"]},
        "authorization-boundary": {
            "description": "Resource group rg-sc500-iam-zt-lab and the subscription diagnostic setting "
                           "sc500-activity-to-law; on-premises server zt-app-01 and the zt-app service; the "
                           "deploy-lab workflow, its Entra application and federated credential. Microsoft "
                           "Entra ID, the Azure platform and GitHub are external services whose controls are "
                           "inherited. See ssp/SSP.md section 5."},
        "network-architecture": {
            "description": "zt-app-01 sits on a VirtualBox host-only network 192.168.56.0/24 behind the "
                           "administrator workstation, with NAT egress to the internet. It reaches Key Vault "
                           "and Entra ID over TLS 443. The optional Azure VNet 10.20.0.0/24 is defined but not "
                           "deployed."},
        "data-flow": {"description": "Data flows DF-01 to DF-12 are listed in ssp/SSP.md section 6."},
    }

    # --- system implementation --------------------------------------------------------------
    users = []
    for u in data["users"]:
        user = {
            "uuid": uid("user", u["key"]),
            "title": u["title"],
            "props": [{"name": "type", "value": u["type"]}, {"name": "privilege-level", "value": u["privilege"]}],
            "authorized-privileges": [{"title": u["privilege"], "functions-performed": u["functions"]}],
        }
        if u["roles"]:
            user["role-ids"] = u["roles"]
        users.append(user)

    components = []
    for key, c in comps.items():
        comp = {
            "uuid": comp_uuid[key],
            "type": c["type"],
            "title": c["title"],
            "description": c["description"],
            "status": {"state": c["state"]},
        }
        if c.get("remarks"):
            comp["status"]["remarks"] = c["remarks"]
        if c.get("inherited"):
            comp["props"] = [{"name": "inherited", "value": "true", "ns": NS}]
        components.append(comp)

    system_implementation = {
        "users": users,
        "components": components,
        "remarks": "Azure services are consumed from a commercial subscription. No leveraged authorization "
                   "is claimed; inherited controls are described, not attested.",
    }

    # --- control implementation -------------------------------------------------------------
    reqs = []
    for c in data["controls"]:
        cid = oscal_control_id(c["id"])
        props = [
            {"name": "control-origination", "value": ORIGINATION[c["origination"]], "ns": NS},
            {"name": "source", "value": c["source"], "ns": NS},
        ]
        if c.get("csv_status"):
            props.append({"name": "lab-csv-status", "value": c["csv_status"], "ns": NS})
        for t in c.get("threats", []):
            props.append({"name": "threat-id", "value": t, "ns": NS})
        links = [{"href": f"#{ev_uuid[e]}", "rel": "reference", "text": e} for e in c["evidence"]]
        status = {"state": STATUS[c["status"]]}
        role = [{"role-id": c["role"]}]

        by_components = [{
            "component-uuid": comp_uuid["this-system"],
            "uuid": uid("by-comp", c["id"], "this-system"),
            "description": c["statement"],
            "implementation-status": status,
            "responsible-roles": role,
            "links": links,
        }]
        for key, text in c.get("by_component", {}).items():
            bc = {
                "component-uuid": comp_uuid[key],
                "uuid": uid("by-comp", c["id"], key),
                "description": text,
                "implementation-status": {"state": "planned"} if comps[key]["state"] == "other" else status,
            }
            if comps[key].get("inherited"):
                bc["props"] = [{"name": "provided-by-provider", "value": "true", "ns": NS}]
            by_components.append(bc)

        reqs.append({
            "uuid": uid("req", c["id"]),
            "control-id": cid,
            "props": props,
            "links": links,
            "responsible-roles": role,
            "statements": [{
                "statement-id": f"{cid}_smt",
                "uuid": uid("stmt", c["id"]),
                "by-components": by_components,
            }],
            "remarks": f"Validation: {c['validation']}",
        })

    control_implementation = {
        "description": f"Implementation of {len(reqs)} NIST SP 800-53 Rev 5 controls for {system['name']}: "
                       f"{sum(1 for c in data['controls'] if c['source'] == 'lab-csv')} from the lab control "
                       f"mapping and {sum(1 for c in data['controls'] if c['source'] == 'package')} governance "
                       "controls implemented by this package. Controls of the Moderate baseline not listed "
                       "here are not addressed by this plan.",
        "implemented-requirements": reqs,
    }

    return {"system-security-plan": {
        "uuid": uid("ssp", system["id"], doc["version"]),
        "metadata": metadata,
        "import-profile": {"href": doc["import_profile"]},
        "system-characteristics": system_characteristics,
        "system-implementation": system_implementation,
        "control-implementation": control_implementation,
        "back-matter": {"resources": resources},
    }}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT / "data" / "controls.json"))
    ap.add_argument("--out", default=str(ROOT / "oscal" / "ssp.json"))
    args = ap.parse_args()
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    ssp = build(data)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ssp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    n = len(ssp["system-security-plan"]["control-implementation"]["implemented-requirements"])
    print(f"wrote {out.relative_to(ROOT).as_posix() if out.is_relative_to(ROOT) else out}: {n} implemented-requirements")
    return 0


if __name__ == "__main__":
    sys.exit(main())
