# NEFA 2.0.0 — release changes

- Preserved the original GitHub archive's app source and README in `docs/`; retained `app.py` entry point, Streamlit/pandas/NumPy/Matplotlib stack and original calculator's project inputs, annual/intensity/fixed-reference comparisons, interpretation, charts and downloads.
- Replaced unsupported legacy defaults (e.g., 10,197 kWh annual useful heating and 686.2 kg carbon) with source-checked scenario data; added S2 and explicit alternative-scenario semantics.
- Separated H+DHW total primary energy and reconstructed global non-renewable primary energy. Reported EPC intensity remains distinct from derived metrics.
- Zero baseline and missing quantities yield undefined percentage changes; invalid areas are rejected. Absolute difference retained when possible. Sign-based classification precedes interpretation; no arbitrary 5% thresholds or claims of real measured improvement.
- Added ten navigation modules, custom calculation mode, geometry and sensitivity controls, aggregate Milan and Manchester research pages, optional equal-slot selection panel, data provenance and scientific documentation.
- Reused actual thesis research figures and reran source analyses; no synthetic empirical distributions or unsupported interactive record-level filters. Source data remain outside public repo.
- Added CSV/JSON and PNG/PDF download support, isolated pure computation engine, tests, research scripts, scientific architecture diagram and thesis-ready LaTeX.
- Updated .gitignore to allow exactly the packaged aggregate CSV files while keeping raw data and secrets excluded. Updated light scientific theme and dependency constraints.
- Not implemented: Monte Carlo UI (optional, would require a separately defined uncertainty model); verified percentile ranks (not inferred from quartiles); physical calibration or official certification. No public deployment performed. Actual Streamlit integration tests remain pending because Streamlit could not be installed in this runtime.
