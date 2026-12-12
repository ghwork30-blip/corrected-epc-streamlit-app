Full Manchester EPC reanalysis, 10 December 2026

Input: 8f5c7f6d-3bb8-456d-a8d0-161e9847444e.csv
CSV bytes: 371623114
SHA-256: ebfdd4d2a01d9ca7e7019748abd158fa16162b58c6ef87024f0af01aaeb2ec12
ZIP CRC check passed; strict UTF-8 CSV parsing found 349,726 complete data records, 93 fields and zero malformed rows.
The independent audit program was executed successfully on the intact CSV (exit code 0). It also reproduced the original hash-identified 181,196-record prefix. The prior script calls the complete input 'larger' in its output field names; *_larger.csv and the 'larger' result group refer to the full file in this package, not the previously truncated 229,640-record version.
Use full_dataset_summary.json for the principal results. *_original.csv contains the original partial cohort for historical comparison only.
The included verify_epc.py is the exact numerical analysis script executed. It retains its older prefix-oriented figure routine, which outputs charts for the old cohort and an outdated larger-prefix legend; those figures are deliberately excluded here. Do not use that routine's charts for a full-file manuscript. The manuscript itself has not yet been updated with these full-file numbers.
Reproduce after extracting the uploaded Manchester ZIP:
python verify_epc.py --uk /path/to/8f5c7f6d-3bb8-456d-a8d0-161e9847444e.csv --milan /path/to/ds623_database_cened2__certifi_xzax-ddqm_csv.zip --workbooks /path/to/workbooks --out /path/to/output
No --allow-partial is needed. The archive excludes raw address-level records and property identifiers.
Requirements: Python 3, numpy, pandas, scipy, numba, matplotlib. 
The full download is structurally intact, not a census of all dwellings. EPC data are standardized calculated assessment values, not measured energy. Retrospective equal-slot experiments are not actual investments.
