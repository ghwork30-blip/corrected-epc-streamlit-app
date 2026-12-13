# Source data and research reproduction

Public data in this repository are aggregate tables, research figures and a three-scenario case-study extract. `data/provenance.json` records SHA-256 for the original application, thesis package, workbooks, EPC archives and their CSV members. `data/case_source_verification.json` lists 42 checked workbook cells. No address-level EPC data, UPRNs, raw ZIP/CSV or native models are bundled.

Original local inputs (names used by the research scripts):

- `before-intervension.xlsx`, `after1st-intervension.xlsx`, `afetr2nd-intervension.xlsx` — original TerMus export workbooks. Class G/A4/A4 is thesis-reported; signed APEs were not supplied.
- `ds623_database_cened2__certifi_xzax-ddqm_csv.zip` — Comune di Milano DS623, https://dati.comune.milano.it/dataset/bad3edcf-18ca-49af-9396-1422f70d3f68
- `8f5c7f6d-3bb8-456d-a8d0-161e9847444e.zip` — domestic EPC data, Manchester E08000003, https://get-energy-performance-data.communities.gov.uk/

A fresh download may differ; compare hashes before expecting exact reproduction. Source licensing/terms apply. Do not commit raw property records or generated record-level portfolio files. The app does not fetch these endpoints at runtime.

```bash
python -m pip install -r requirements-research.txt
python scripts/prepare_lasalle.py /path/to/original-inputs --out /path/to/local-case-output
python research/Focused_EPC/analyze.py /path/to/original-inputs
python research/Focused_EPC/thermal_detail.py /path/to/original-inputs
python scripts/verify_release.py research/Focused_EPC/results.json
```

The archived focused analysis writes outputs under `research/Focused_EPC` and figures under `Figures/NEFA_focused`. The full script also executes the 1,000-replicate bootstrap. The release rerun skipped that final bootstrap line and compared all other output values with the archived snapshot; the supplementary thermal script was executed separately. The `data/` directory remains the frozen app snapshot; reproducing research does not automatically overwrite it. For the older broader methods, see `research/NEFA_external/verify_epc.py` and its `--help`. It is archived for reproducibility, not used in the public app; inspect outputs before publishing. The original previous audit is in `docs/prior_thesis_audit.md`.
