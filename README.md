# NEFA 3.0 — building performance, explained

NEFA (Normalized Energy and Floor-Area Framework) is the academic companion to Ghazaleh Ghanbari's MSc thesis in Engineering for Building Retrofitting, University of Genova, DICCA. It compares calculated annual quantities and area-normalized indicators. It is not an official APE/EPC engine, a physical energy simulation, or proof of measured savings.

## Start here

Five clear destinations replace the old ten research modules:

- **Home:** guided starting points and research scope.
- **Building calculator:** editable examples, before/after annual energy and intensity, geometry, carrier carbon and what-if calculations. Advanced equations and common reference area are optional.
- **La Salle retrofit:** two alternative designs, with performance, geometry, heat transfer, PV, conditional carbon and NZEB numerical checks.
- **Research evidence:** Manchester indicator disagreement, Milan compactness, and energy/carbon selection including conditional minimax regret.
- **Methods & downloads:** equations, assessment boundaries, source-cell trace, frozen aggregates, and independent reproduction scripts/logs.

## Run locally

Python 3.11 or 3.12 is recommended for consistent dependency installation.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Install research/test dependencies and run the test suite:

```bash
python -m pip install -r requirements-research.txt
python -m pytest -q
```

Deployment entry point remains `app.py`. Keep the `.streamlit/config.toml` file (including the hidden directory). Use [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) to safely update the existing repository. The public website has **not** been updated by this ZIP.

## Scientific synchronization

The active V3 snapshot corresponds to the corrected December 2026 thesis. Source workbooks: `before intervent.xlsx`, `first mat intervent.xlsx`, `2nd mat intervent.xlsx`. The original engineering calculations are inputs. The app does not rerun TerMus. Both EPC archives have been recovered in the thesis revision; they are not redistributed. The new logs support the main empirical results. The old 60-candidate synthetic experiment is not an active result. The separately included three-issue recheck is an illustrative diagnostic, not the historical experiment or a raw-data reproduction.

To regenerate La Salle aggregate files using the private workbooks:

```bash
python scripts/prepare_lasalle.py /path/to/private/workbooks
```

To reproduce the EPC research, place the two original archives alongside the scripts in `research/reproduction/` locally and follow that directory's README. Do not commit the archives or workbooks. For version-specific validation and limitations, see `VALIDATION_REPORT.md`. `docs/historical_v2/` is archived, not active research data; its old files must not be used to replace V3 results.
