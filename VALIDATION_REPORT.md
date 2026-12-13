# NEFA 2.0 validation report

## Executed checks

- Original GitHub ZIP and consolidated thesis ZIP inspected; app source retained verbatim in `docs/original_app.py.txt`.
- Three original XLSX files re-extracted from cached numeric cells: 42 source-cell comparisons, all passed; all three file SHA-256 values match prior registry. Scenario ratios, annual non-renewable primary energy and service CO₂ recomputed. Energy classes are thesis labels, not independently signed certificates.
- Both raw EPC archives read to EOF with strict record-width checks and CRC validation; 402,823 Milan and 349,726 Manchester certificates. Main, geometry, thermal, matched-property, ranking, carbon and short-interval analyses rerun using the archived research code. All 309 numerical leaves matched the frozen output at relative tolerance 1e-9 / absolute 1e-8, and text/hash checks also matched. Supplementary renewable/carbon descriptors and direct La Salle benchmark values reproduced exactly. See `data/empirical_rerun_checks.json` and `data/provenance.json`.
- The 1,000-replicate bootstrap, extended sensitivity/minimax files are preserved from the previous thesis analysis, not freshly rerun during this software release. Main ranking and conditional energy/carbon selection outcomes were rerun.
- `python -m pytest -q`: 32 passed, one integration-test module skipped (Streamlit absent). Includes 1,000 deterministic randomized normalization identities, sign cases, zero and missing baselines, invalid input, geometry, carbon, data checks and JSON null export.
- `python scripts/smoke_pages.py`: 14 handler/branch runs passed using a minimal stand-in UI. It executes chart rendering through Matplotlib and download generation, but does not validate Streamlit widgets/layout or real browser behavior.
- Python compilation passed for application and pure numerical modules. Test logs included under `docs/`.

## Runtime limitations

Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, Matplotlib 3.10.8, SciPy 1.17.0, Numba 0.65.1 were present. Streamlit was absent; pip installation failed because network DNS resolution was unavailable. The Streamlit dependency constraint is intended for deployment, not tested here. Run the real AppTest suite and browser checks after installing dependencies. No browser screenshot, deployment or GitHub modification has been performed.

## Scientific limitations

No measured energy or carbon, signed APE denominator verification, proof of no renovation between assessments or physical validation. Milan certificates are not unique buildings. UK report code 2 is a proxy; calculation software version is not guaranteed. Cross-country metrics are separate. The adjusted regression is descriptive. All displayed aggregate data are tied to the archived dataset snapshot, not current live certificates. No new comprehensive literature metadata verification was performed. No LCA or embodied carbon claim is made. See `docs/METHODOLOGY.md` for detailed interpretation boundaries.
