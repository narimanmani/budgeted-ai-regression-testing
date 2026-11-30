# Native TikZ figure sources

These five sources are copied unchanged from the working journal manuscript.
They include the study procedure and four result figures: cold acquisition,
request reuse alongside detection, all primary interaction contrasts, and all
six CG1 comparators. `SOURCE_BINDINGS.json` records their original hashes.

They are LaTeX figure inputs, not standalone documents. They require TikZ,
`arrows.meta` and `positioning`, `booktabs`, and the ACM class definition of
`\Description`; the journal sources supply those dependencies. Figure labels
and caption cross-references refer to the working manuscript. The result CSVs
and static PNG/SVG charts in `../v9/` provide independent browsable values.

These graphics preserve completed observations and introduce no new runs or
policy tuning. The manuscript is a working draft; inclusion does not claim
acceptance or an awarded artifact badge.

## Additional post hoc sources

`acquisition-boundary.tex` and `posthoc-channels.tex` are additional figure
inputs; the five original files and `SOURCE_BINDINGS.json` remain unchanged.
`REVISION_V10_SOURCE_BINDINGS.json` binds the two additions. They use the same
TikZ/ACM dependencies and manuscript cross-references as the original inputs.

The acquisition boundary is analytical: `m*rho/2 + alpha = 1`, assuming complete
profiles and fresh selected endpoints. Its shaded region and illustrative point
are not experimental observations and do not establish preserved detection.
The channel figure uses the fixed-anchor R01 values in
`../revision_v10/ERROR_CHANNEL_SUMMARY.csv`: CG1 261/142/240/126, IH
261/142/244/129, paid H 141/73/155/76, and catalog retesting 288/159/288/159.
Each group covers 384 repeated reference opportunities across 24 finite contexts.
These are post hoc recorded-outcome diagnostics with no new native executions.
