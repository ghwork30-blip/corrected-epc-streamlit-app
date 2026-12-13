# NEFA 2.0 — Geometry-Aware Building Energy Assessment Platform

Academic companion to Ghazaleh Ghanbari's MSc in Engineering for Building Retrofitting, University of Genova (DICCA). An upgrade of the original Corrected EPC Interpretation Dashboard; not official university software or an EPC/APE certification engine.

## Start locally

Python 3.12 or 3.13 recommended. From the extracted repository root:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The existing public deployment is https://corrected-epc-app.streamlit.app/ ; this package has NOT been deployed to it.

Ten modules: overview, La Salle, geometry, EPC calculator, Milan, Manchester, energy/carbon, sensitivity, data/downloads, methodology. Select custom building mode for live calculations; external research pages display precomputed aggregates. No raw administrative EPC datasets are required for app startup. S1 and S2 are alternatives. AreaN is an EPC-area proxy; energy/carbon are calculated or reconstructed, not measured.

## Check the release

```bash
python -m pip install pytest
python -m pytest -q
python scripts/smoke_pages.py
```

The actual Streamlit AppTest suite runs when Streamlit is installed. The release environment could not install Streamlit (DNS/network blocked). The pure numerical tests and a stand-in UI smoke run passed. Do not treat the latter as a browser test. See VALIDATION_REPORT.md.

## Reproduce the research offline

Keep the original archives and workbooks in a local directory outside the public repository. Install `requirements-research.txt` locally. See DATA_SOURCES.md for file names, URLs and commands. The research scripts are not invoked by Streamlit. Do not commit generated record-level files or raw archives.

## Update the existing GitHub repository

See DEPLOYMENT_GUIDE.md. Keep the existing branch and `app.py` entry point to retain the deployment URL; no account changes have been performed. Preserve `.streamlit/secrets.toml` outside version control.

## Thesis integration

`docs/Thesis_NEFA_Subsection.tex` is ready to adapt in the original digital-tool subsection, after actual deployment. `docs/architecture.svg` and `.png` document the application architecture, not a screenshot. The original source is preserved in `docs/original_app.py.txt`. The full bibliography is provided as supplied; no new publication metadata audit has been performed.
