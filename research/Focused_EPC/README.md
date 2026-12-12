# Focused EPC thesis extension

Run in the supplied environment or install `requirements.txt`. Keep the original three workbooks and both EPC ZIP downloads in a data directory outside the project. Original property-level data are not redistributed. The calculations are descriptive; no measured consumption, verified intervention or causal effect is established.

From the project directory:

```
python Supplementary/Focused_EPC/analyze.py /path/to/data
python Supplementary/Focused_EPC/thermal_detail.py /path/to/data
python Supplementary/Focused_EPC/check_sources.py /path/to/data
```

The first command validates ZIP CRC via full member reads, computes member SHA-256, strictly checks CSV widths, reproduces the main Manchester result, computes all three focused analyses, and reruns the 1,000-replicate property bootstrap (seed 20261210). The second adds renewable and carbon intensity summaries and direct TerMus D42/D39 benchmarking. The third checks 36 previously registered source cells, reconstructs the principal La Salle results, and runs seeded exhaustive small-instance tests. The analysis imports the supplied verified algorithm implementations from `../NEFA_external/verify_epc.py`; it also cross-checks the inversion count by a Kendall-tau formula, and `check_prior.py` reruns the exact rational ranking and interval-regret results. To run `check_prior.py`, extract the complete Manchester ZIP into the data directory (CSV basename beginning `8f5`); the script checks the SHA-256 before use. It recomputes 10 sensitivity rows and all four interval problems. `revise.py` records the targeted editorial transformation, using the original baseline `main.tex` alongside the package directory; the unmodified baseline is also archived in `../Original_material/original_main.tex`.

`results.json`, `thermal_detail.json`, `case_verification.json`, and `prior_checks.json` are executed outputs. CSVs are aggregate summaries. The original source-cell registry is independently checked. Figures are created in `Figures/NEFA_focused`. The `heating_classes` chart is supplementary only. All other seven-file figure pairs are documented by their names; six new figures are inserted into Chapter 9. `source_checks.json` records structural comparisons. All original listing bodies (including text, shell, Python templates, and examples) are archived verbatim in `../Original_material` and should not be assumed executable or validated merely because archived.
