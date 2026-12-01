# v13 scientific figures

`build_figures.py` reads saved metric and fresh-confirmation files. It executes no application, model or native test, and it does not alter the experiment code, measurements or manuscript. All filters come from the visual analysis plan recorded before native outcomes. Two companion primary-anchor outcome views (pair recognition and detecting a known case at least once) were added after collection to make the outcome units explicit; they do not introduce new filters, experiments or hypotheses.

## Generate actual figures

After the complete factorial replay and all eighteen fresh confirmation cells are available, run from the TOSEM workspace:

```text
C:\Python313\python.exe -I -B experiment/comparison_v13_20261201/reporting/build_figures.py --metrics experiment/comparison_v13_20261201/replay_results/TRAJECTORY_METRICS.csv --output experiment/comparison_v13_20261201/figures
```

The engine's metric filename is **TRAJECTORY_METRICS.csv**. The default protocol is `EFFECTIVE_PROTOCOL.json`; the default fresh evidence directory is `fresh_confirmation/`. Override `--protocol` or `--fresh-root` only to point to the same sealed study in a different extraction. Existing output directories are refused.

For a deliberately replay-only package while live confirmation is still running, use a different new output directory and `--skip-fresh`. The verification report records this omission. The script does not invent missing fresh cells or quietly omit methods, cases or budgets.

The script needs only the standard library for numeric tables and native TikZ. When Matplotlib is installed, it additionally exports PNG and editable-text SVG files. The original-host base interpreter has Matplotlib and NumPy; neither is installed into an experiment environment by this script.

## Figures and data

- **Primary detection and missed introductions:** all six cases, nine methods, three request allowances and three repeated native-pass worlds, with the exact/no-omission/reused-profile/fresh-endpoint anchor. Heatmap cells are per-case means. The main detection and missed-count panels use revealing fault introductions. Companion panels show recognition of reference-regression pair opportunities and the binary outcome of detecting a known case at least once. Pair opportunities and repeated introductions are not independent defects; only six distinct cases were studied. All three granularities use the same anchor rows and appear together, including unfavorable outcomes.
- **Current/feedback channels:** all four controlled judgment channels, with matched changes from the exact channel at the smaller request allowance. Passes are averaged within a fault before faults receive equal weights. Alarm changes are counts per trajectory; the selected-nonregression alarm denominator remains in the CSV and is null when undefined.
- **Reuse costs:** all four profile/raw-cache reuse combinations at the full paired-suite request allowance. Gray and teal bars are charged native profile and selected task invocations divided by each case's catalog size. These replay charges model invocation use from recorded observations; they are not additional actual executions of the application. Diamonds are cache hits; they are not added to invocation charges.
- **Duration sensitivity:** both pre-imported-native-test and import-sensitive recorded-cost models, all three allowances, methods and cases. Detection and budget-censored operations are plotted separately. These are recorded-cost deadline models, not measured online deployment deadlines.
- **Fresh confirmation:** all eighteen preselected case/method cells, with actual callback counts, paid profiling, detections, alarms and selected-output stability. One short trajectory per cell is not an independent replication. Any bank mismatch remains in the table and verification report.

Each figure has a native `tikzpicture` snippet and a `-standalone.tex` wrapper. Compile a wrapper from the figure directory with a TeX installation that supplies TikZ and the `standalone` class, or input the snippet into a document that already loads TikZ. The standalone wrapper uses T1 font encoding for compatibility with the host's cached TeX fonts; a manuscript that inputs the snippet retains its own font settings. Duration curves distinguish methods by native path markers as well as color, with no optional TikZ library. PNG/SVG versions are previews/exports of the same numeric tables; they are not generated illustrations. No external image is embedded in the TikZ snippets.

The script exports the complete filtered anchor rows, per-case summaries, equal-case aggregate tables and a method-label dictionary. Per-case CSVs retain the pair, introduction and case-once outcomes, alarm denominators, physical task calls and measured warm/cold component seconds. `FIGURE_VERIFICATION.json` records input hashes, coverage and actual-versus-skipped fresh status. `FIGURE_MANIFEST.json` binds generated file bytes. The engine's complete all-condition CSV and matched/interaction analyses remain the full evidence; anchor plots do not replace them. In particular, intact-impact anchor panels cannot establish an advantage under omitted-impact conditions.

## Numeric checks and interpretation

Before output creation, the script verifies the entire frozen factorial identity grid, repeated-pass coverage, detection/miss arithmetic, selected-pair categories, physical-call accounting and request allowances. It refuses a mixed fresh/replay CSV, missing cells or duplicate identities. It also checks each aggregate contains all six faults.

Run the small synthetic numeric check separately:

```text
C:\Python313\python.exe -I -B experiment/comparison_v13_20261201/reporting/check_numeric_contract.py --output experiment/comparison_v13_20261201/reporting/validation/SYNTHETIC_NUMERIC_CHECK.json
```

That check uses fabricated numbers only to verify equal-case weighting, undefined denominators and rejection of inconsistent tables. It generates no actual research finding. Rendering and visual inspection of the final actual-data graphics remain a separate final step.

`verify_export_tables.py` checks the actual primary and duration per-case tables against the separately implemented interpretation's complete prespecified-anchor CSV. It compares all three outcome granularities, alarms, censoring and invocation charges without importing the engine or application. The saved check in `validation/ACTUAL_ANCHOR_TABLE_CONSISTENCY.json` covers 486 case/method/frame/budget cells and 4,374 numeric comparisons. This checks presentation consistency, not independent reproduction of application behavior.

The reviewed replay-only package is `../figures_replay_verified/`. Its nine PNG figure views were inspected; representative heatmap, stacked-cost and duration-curve native TikZ wrappers compiled using only cached Tectonic resources, and their rendered PDFs were inspected. `POSTCOLLECTION_REPORTING_VERIFICATION.json` records the exact files. Earlier `figures_replay_now/` and `figures_replay_now_v2/` are retained presentation drafts. The fresh-confirmation panel is intentionally absent from this replay-only package.

Three native-pass worlds are repeated observations. CSV minima and maxima are descriptive repeat ranges, not confidence intervals over independent faults. The figures concern the six newly prepared cases in three codebases; the original four-case study remains a separate preserved frame. No ten-case pooled estimate, natural checker accuracy, universal selection rule, stochastic cache-safety result or TOSEM acceptance conclusion is implied.

## Final complete package

The complete reviewed package is now `../figures/`, including all eighteen fresh cells. `fresh_confirmation` shows pair recognition, introduction detection, case-once detection and actual allowance use separately. Every trajectory cost key is exported in `fresh_confirmation_all_cells.csv`, including profiling, selected execution, native setup/imports, feature extraction, checking and coordination. Warm and cold component seconds retain the protocol's boundaries; they are not end-to-end online latency.

Raw fresh totals across the six cases are:

| Mechanism | Actual native calls | Profile / selected calls | Recognized reference pairs | Detected introductions | Cases detected once | Discordant alarms |
|---|---:|---:|---:|---:|---:|---:|
| Frozen CG1 | 352 | 264 / 88 | 17 / 26 | 12 / 12 | 6 / 6 | 0 |
| Budgeted retest | 352 | 0 / 352 | 26 / 26 | 12 / 12 | 6 / 6 | 0 |
| Profile-free history | 352 | 0 / 352 | 26 / 26 | 12 / 12 | 6 / 6 | 0 |

These are raw opportunity counts from short authored trajectories, not 26 independent defects or an external-validation success. CG1's profiling consumes three quarters of its native-call allowance in this confirmation. All 1,056 fresh observations match the bank; adding the separate 264 bank observations gives 1,320 actual native observations. Reporting executes none of them anew.

The final table check compares 4,374 primary/duration numeric values with the independent interpretation and 558 fresh values, including all exported cost fields, with the finalized fresh table. Use:

```text
C:\Python313\python.exe -I -B experiment/comparison_v13_20261201/reporting/verify_export_tables.py --figures experiment/comparison_v13_20261201/figures --anchors experiment/comparison_v13_20261201/results/interpretation/PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv --fresh-results experiment/comparison_v13_20261201/results/FRESH_POLICY_CONFIRMATION.csv --output NEW_CHECK.json
```

The final fresh, primary heatmap, reuse-cost and duration TikZ wrappers compiled using cached Tectonic resources and their rendered PDFs were inspected. `FINAL_REPORTING_VERIFICATION.json` and `REPORTING_FILE_MANIFEST_FINAL.json` identify the completed package and source. Earlier preparation/replay receipts and presentation drafts remain historical artifacts, not the final figure package.
