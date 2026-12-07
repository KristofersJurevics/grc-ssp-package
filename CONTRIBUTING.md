# Contributing

Thanks for looking. This repo is a worked System Security Plan package, so contributions are a mix of
code (the generators and checks in `tools/`) and document fixes (a control statement that is wrong,
overstated or unclear). Both are welcome.

## Setup

Python 3 standard library only. No virtualenv or install step is needed.

```bash
git clone https://github.com/Saivignesh-1177/grc-ssp-package
cd grc-ssp-package
python tools/verify.py      # or python3; must end with PASS and exit 0
```

`verify.py` runs the same generators and checks as CI. Run it before you open a pull request.

## Changing a control statement

1. Edit the control in [`data/controls.json`](data/controls.json): `statement`, `by_component`,
   `validation`, `evidence`, `outcome` and `result` are the fields people usually touch.
2. Do not edit the text between `<!-- BEGIN GENERATED:... -->` and `<!-- END GENERATED:... -->` in
   `ssp/SSP.md` or `assessment/SAP-and-SAR.md`. It is overwritten from the data file.
3. Run `python tools/verify.py`. It regenerates `oscal/ssp.json`, the generated Markdown and checks
   everything. If you changed an outcome, also run `python tools/render_heatmap.py` so the heatmap matches.
4. Commit the data change and the regenerated files together. CI fails if they are out of step.

Rows with `"source": "lab-csv"` must agree with [`data/lab-control-mapping.csv`](data/lab-control-mapping.csv),
which is a verbatim copy from the lab repository. If the lab is wrong, fix it there first.

If an outcome is anything other than "Satisfied", `check_consistency.py` requires an open POA&M item
that cites the control. Add one to both `poam/POAM.csv` and `poam/POAM.md`.

## Adding a control

Add an object to `controls` in `data/controls.json` with `"source": "package"`, give it evidence IDs
that exist in the `evidence` index, run `verify.py`, and check that the new statement shows up in
SSP section 13 and the SAR table.

## Changing the tools

- Keep them standard library only and offline. That is what lets anyone run them from a clean clone.
- Keep output deterministic. CI relies on `git diff --exit-code` after regenerating.
- If you add a check, add a way to see it fail. [`docs/demo/break_copy.py`](docs/demo/break_copy.py)
  shows the pattern: break a temporary copy, run the check, expect a non-zero exit.

## Writing style

Plain, specific, first person where it is my judgment. Name the resource, scope, script or evidence
file instead of saying "the organization ensures". No personal names or contact details: refer to
people by role title. Never commit secrets, tenant IDs or subscription IDs.

## Pull requests

Small and focused is easiest to review. The [pull request template](.github/PULL_REQUEST_TEMPLATE.md)
has a short checklist. Security problems go through private reporting, see [SECURITY.md](SECURITY.md).

## Code of conduct

This project follows the [Contributor Covenant, version 2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
