# Verification map

All checks here inspect saved bytes and records. They make no new application,
native test, model or provider call. Independent means a separate internal
implementation/reasoning path; this is not external human review or a separate
laboratory replication.

| Evidence | What was checked |
|---|---|
| `PRESERVATION_BEFORE_COLLECTION.json`, `PRESERVATION_AFTER_COLLECTION.json`, `PROTECTED_BASELINE.json` | All 113,621 protected prior files; no missing or changed bytes after collection. The baseline lists the exact protected paths and hashes. |
| `ROOT_READY_RECEIPT.json`, `PROCESSING_CLOCK_AMENDMENT_RECEIPT.json` | Prospective local execution commitments and pre-target processing-clock clarification. This is not external preregistration. |
| `independent/FINAL_NATIVE_AUDIT.json` | All 1,320 root attempts: 264 bank and 1,056 fresh observations, 18 cells, 7,202 direct functional predicates, executed-source/SQL/guard/timing evidence and caps. |
| `independent/NORMALIZATION_AUDIT.json` | All 264 canonical merged native rows and source/input/configuration-context identities. |
| `independent/FULL_TRAJECTORY_METRIC_AUDIT.json` | Complete factorial of 46,656 trajectories, 559,872 episodes and 2,784,005 selected pairs; costs/budgets/censoring, all analyzer tables and actual arm/prefix diagnostics. |
| `independent/FRESH_OUTCOME_AND_COST_AUDIT.json` | All 18 fresh trajectories, 1,056 callback rows and actual measured-cost exports. |
| `independent/THREE_GRANULARITY_AND_RESOURCE_CSV_AUDIT_V2.json` | Pair/introduction/case-once comparisons and joint detection/alarm/resource classification. |
| `independent/FINITE_INTERACTIONS_CSV_AUDIT.json` | All impact×history and current×feedback finite contrasts; descriptive regime comparisons only. |
| `FULL_SEALED_RECONSTRUCTION.json` | Original engine reconstructs all 46,656 trajectories, 559,872 decisions and 12,463,057 recorded processing charges exactly. Fresh timing bit identity is not asserted. |
| `../results/interpretation/FINAL_FRESH_AUDIT.json` | Separate check of all 18 sealed fresh reconstructions, root links, costs, caps and codebase aggregates. |
| `../results/interpretation/FINAL_REPORT_ARITHMETIC_AUDIT.json` | Final Markdown rows and 216 codebase win/tie/loss rows, 81 codebase means and fresh aggregate values. |
| `../reporting/FINAL_REPORTING_VERIFICATION.json` | Final plot coverage/denominators and 4,932 presentation-value comparisons; 10 PNG views and four representative compiled TikZ PDFs inspected. |
| `PORTABLE_INTERPRETATION_REBUILD_VERIFICATION.json` | A relocated unchanged analysis script reconstructs 12 tables and 45,468 rows through the portable wrapper. |

The independent folder's own final manifest is
`independent/INDEPENDENT_AUDIT_FREEZE.json`. The final scientific interpretation
and limitations are in `independent/FINAL_SCIENTIFIC_ASSESSMENT.md`. Earlier
partial audit snapshots are retained as stage history; the FINAL and FULL
receipts establish completed scope.

The archive's external verification receipt is stored beside the ZIP in the
original workspace's output directory. It records the container checksum and
fresh-extraction saved-evidence check. It is external to the ZIP to avoid a
self-referential container checksum. The archive's `ARTIFACT_MANIFEST.json`
lists all included bytes and explicitly omitted installed/runtime assets.
