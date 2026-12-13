# NEFA 3.0 — validation report

## Completed in this release

- Fresh extraction of **105 numeric cached source cells** from the three thesis-authoritative original TerMus workbooks; trace and SHA-256 fingerprints included. The principal heating, primary-energy, geometry, EPC and service-carbon quantities are consistent with the corrected thesis. This is not a native TerMus rerun or measured-performance validation.
- Fresh run of `NEFA_reproduce_archives.py` on the two original archives, with the log in `research/reproduction/V3_main_raw_recheck.log`. Principal Manchester/Milan counts, strict reversal counts, zero simultaneous-control reversals, energy selection, Milan correlation and median quintiles match the thesis. Complete archive member reading confirms CRC and CSV SHA-256. No full per-row field-count audit is claimed.
- Corrected grouped regression, bootstrap, carbon tie ranges, alternative screens and minimax outputs transferred from the separate 13 December 2026 reproduction logs included in `research/reproduction/`. The extended analyses were not all rerun during the V3 interface update. Some detailed legacy descriptors remain archived, not independently reconstructed.
- **38 pure numerical/data tests passed**, including 1,000 randomized normalization identities within one test, edge cases, case values, PV, NZEB checks and the cumulative 2050 carbon scenario.
- **16 stand-in page-handler checks passed**, exercising page branches, unique widget keys, chart construction and download serialization. This uses a Python stand-in for Streamlit, not the actual runtime.
- Optional separate offline HTML calculator preview was exercised in headless Chromium with default and La Salle presets, annual mode, zero baseline, invalid area, carbon, CSV download and a mobile viewport. No JavaScript errors observed. The preview is not a screenshot or test of the Streamlit application.

## Not completed / required before live release

Streamlit was not installed in the release environment. The attempted dependency install failed because network/DNS access to the package registry was unavailable. The real Streamlit integration-test module was therefore skipped (pytest reports one skipped module); the full Streamlit browser UI and deployment were not tested. Install dependencies, run `python -m pytest -q`, launch `python -m streamlit run app.py` and review all five sections before merging to the deployed branch. No GitHub or Streamlit account changes were made.

The native TerMus calculation engine was not rerun. Individual-surface transmission reconciliation, signed APE/independent legal certification, measured energy, whole-life carbon, and actual causal renovation effects are outside the demonstrated evidence. The UI is English-first; no full Italian localization is claimed. V2 historical artifacts are not the current research snapshot.
