# Architecture

This package is a set of documents plus a small build system. The documents describe one system, my
[Azure IAM Zero Trust Lab](https://github.com/Saivignesh-1177/azure-iam-zero-trust-lab). The build
system keeps the parts that should agree with each other in agreement, and fails loudly when they do not.

## Layers

```mermaid
flowchart TB
  subgraph source["1. Source data (edited by hand)"]
    csv[data/lab-control-mapping.csv<br/>verbatim from lab commit 4228b2e]
    data[data/controls.json<br/>41 controls, components, roles, evidence index]
    poam[poam/POAM.csv]
    risk[risk/risk-register.csv]
  end
  subgraph gen["2. Generators (tools/)"]
    bo[build_oscal.py]
    rd[render_docs.py]
    rh[render_heatmap.py]
  end
  subgraph out["3. Generated output (never edited by hand)"]
    oscal[oscal/ssp.json]
    sect[SSP.md sections 11 and 13<br/>SAR results table]
    svg[docs/demo/coverage-heatmap.svg]
  end
  subgraph prose["Hand-written documents"]
    ssp[SSP.md body: categorization, boundary,<br/>data flows, ports, roles, inventory]
    docs[POAM.md, policies, IR and contingency plans,<br/>SAP/SAR, HIPAA crosswalk, vendor questionnaire]
  end
  subgraph checks["4. Checks (tools/)"]
    co[check_oscal.py]
    cc[check_consistency.py]
    cl[check_links.py]
  end
  csv -. derived and compared .-> data
  data --> bo --> oscal
  data --> rd --> sect
  data --> rh
  poam --> rh --> svg
  oscal --> co
  csv --> co
  data --> cc
  poam --> cc
  risk --> cc
  sect --> cc
  docs --> cc
  ssp --> cl
  docs --> cl
  checks --> ci{{CI on every push and PR:<br/>regenerate, git diff --exit-code, run checks}}
  out --> ci
```

`tools/verify.py` runs the same sequence locally in one command.

## Why it is built this way

| Decision | Reason | Cost |
|---|---|---|
| One data file (`data/controls.json`) feeds both the prose sections and the OSCAL | Two hand-maintained copies of a control statement will disagree within a month | Editing a statement means editing JSON, not Markdown |
| Generated text lives between `<!-- BEGIN GENERATED:name -->` and `<!-- END GENERATED:name -->` markers | The rest of `SSP.md` stays hand-written, and a reviewer can see which parts are generated | A hand edit inside the markers is overwritten on the next run, by design |
| Deterministic output: uuid5 from stable names, timestamp from the data file | Regenerating unchanged data gives identical bytes, so CI can use `git diff --exit-code` as the staleness test | UUIDs change if a component or control is renamed |
| The lab CSV is vendored verbatim and compared, not edited | The plan should follow the system, not the other way round | A lab change means copying the new CSV and fixing every disagreement the check reports |
| Python standard library only, offline | Anyone can run it from a clean clone in seconds, and CI needs no setup step | No official schema validation (see below) |
| Evidence links pin the lab commit `4228b2e024690c520c5f317aac56666e8805a142` | Links keep pointing at the files that were assessed even as the lab moves on | Links go stale on purpose and must be bumped at reassessment |

## What each check covers

**`check_oscal.py`** checks the fields the OSCAL 1.1 SSP model marks as required, that every internal
reference (roles, parties, components, back-matter evidence resources) resolves, that UUIDs are
well formed and unique, that the system impact level equals the
high-water mark of the information types, and that every control in the lab CSV has an
implemented-requirement. It does **not** validate against the official NIST JSON schema.

**`check_consistency.py`** checks that:

1. every control ID mentioned in the POA&M, policies, plans, risk register, crosswalk, assessment and
   vendor documents exists in the catalog;
2. `data/controls.json` agrees with the vendored lab CSV (status, evidence IDs, threat IDs);
3. every catalog control has a statement in `ssp/SSP.md` and a result row in the SAR;
4. POA&M rows are well formed, link to real risks and carry the risk's residual rating, and `POAM.md`
   lists exactly the IDs in `POAM.csv`;
5. risk scores equal likelihood times impact and match the rating band;
6. every control assessed as anything other than "Satisfied" has an open POA&M item.

**`check_links.py`** checks that every relative Markdown link points at a file that exists. External
links are not fetched.

**`render_heatmap.py --check`** fails if the committed heatmap no longer matches the data.

## What the checks cannot tell you

- Whether a control statement is true. The checks prove the documents agree with each other and with
  the lab's control mapping, not that the lab is configured the way they say. That is what the evidence
  files and the lab's own verify scripts are for.
- Whether the OSCAL is schema-valid or acceptable to a specific authorizing program (FedRAMP, for example).
- Whether anything outside the 41 tailored controls is addressed. It is not.

## Visuals

| File | Made by | Deterministic |
|---|---|---|
| `docs/demo/coverage-heatmap.svg` | `tools/render_heatmap.py` from `data/controls.json` and `poam/POAM.csv` | Yes, checked in CI |
| `docs/demo/demo.svg` | `tools/render_demo.py docs/demo/demo.json`, which runs the real commands and records their output | No, it contains timings; re-record by hand |
