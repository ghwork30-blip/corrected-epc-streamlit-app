# NEFA 3.0 — corrected thesis and usability redesign

- Replaced ten top-level research modules with five task-oriented sections and a guided homepage.
- Rebuilt the energy calculator with editable examples, input basis and quantity selectors, plain-language interpretation, fixed reference area, what-if, geometry and carbon-carrier calculations; CSV/JSON downloads.
- Re-extracted La Salle cached values from the three thesis-authoritative workbook filenames and added source trace, ventilation, HDD diagnostic, NZEB checks, PV and year-by-year carbon scenario. No new native TerMus run.
- Added the Manchester empirical counterfactual (19.73%, 13.42%, 14.47%, 0%); removed unsupported historical synthetic result from active analysis.
- Updated grouped Milan OLS coefficient to 0.8174358344 and R² to 0.4656083216; removed obsolete regression coefficients from active JSON.
- Updated property-bootstrap intervals (6.16–6.54%, 19.55–19.90%) and carbon tie ranges. Removed the undocumented tighter-bounds sensitivity row. Retained all four reproduced minimax results.
- New charts generated from active tables instead of the old static figures. Previous V2 snapshots preserved as historical documentation; not shown on the V3 site.
- Included independent reproduction scripts, logs, updated methods, deployment instructions and numerical tests.
- English-first interface. Full Italian localization is not included in this release.
