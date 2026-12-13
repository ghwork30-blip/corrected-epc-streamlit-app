# Data and source provenance — V3

| Source | Active role |
| --- | --- |
| `before intervent.xlsx`, `first mat intervent.xlsx`, `2nd mat intervent.xlsx` | Original cached TerMus outputs used by the corrected thesis. 105 numeric source cells extracted. The source-cell trace identifies file, sheet, cell and value. |
| `Manchester.zip` | 349,726 records, 93 fields; 77,978 matched properties; principal results reconstructed from the full archive. |
| `Milan.zip` | 402,823 records, 196 fields; 342,333 numerically screened and 342,182 geometry-screened records. |
| Independent reproduction logs | Grouped Milan regression, Manchester counterfactual, property bootstrap, alternative screening and interval-regret results. |
| Supplied V2 aggregates | Some additional descriptors and archived figures, retained separately; not all historical descriptors were independently rerun. |

Use [Milan DS623](https://dati.comune.milano.it/dataset/bad3edcf-18ca-49af-9396-1422f70d3f68) and [England and Wales EPC data](https://get-energy-performance-data.communities.gov.uk/) for official dataset access. The files used in the thesis are fixed snapshots, not the latest live register. The provided reproduction log contains the SHA-256 fingerprints of their CSV members. The archive members were read fully with CRC checks during the earlier reproduction; no full strict field-count audit is claimed.

No raw address-level or property-level records, XLSX files, native TerMus projects, or credentials are distributed in this release. New aggregate source-cell trace contains numeric outputs only. The original workbook hashes are recorded in `data/case_source_verification.json`. The source files are not included. Historical V2 values are not active UI results.
