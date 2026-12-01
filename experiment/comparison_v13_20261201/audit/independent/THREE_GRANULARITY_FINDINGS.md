# Independent check of the companion outcome tables

The saved-summary arithmetic audit passed for all 46,656 trajectory summaries, 41,472 matched comparisons, 144 case comparisons, 72 outcome-level win/tie/loss rows, 2,304 conditional equal-case groups, and 486 prespecified exact-checker/intact-impact/no-raw-reuse anchors. Each conditional group retains three native passes within each of six cases. This check reads summary CSVs; full independent reconstruction from sealed trajectories and completion of fresh native confirmation remain separate checks.

## Revealing task-pair detection

Against budgeted retest-all, CG1 has lower case-mean recognized revealing-pair counts for all six cases in each resource frame. This means fewer detected contract regressions among the authored variants. It does not mean six different defects are missed in every condition.

## Fault-introduction detection

An introduction is detected when any revealing variant is recognized in that episode. Against budgeted retest-all, the case-mean number of detected introductions is also lower for all six cases in each frame. These are six repetitions of each known defect, not six new defects per case.

## Case detected at least once

For this binary per-trajectory criterion, the case-mean CG1 win/tie/loss counts against budgeted retest-all are 1/1/4 in the request frame, 0/3/3 in the warm recorded-duration frame, and 0/4/2 in the cold frame. In the request frame, redraw has a higher fraction of recorded conditions with any detection under CG1 (0.90625 versus 0.83333), although CG1 detects fewer introductions and revealing pairs on average. Rasa ties at any-case detection of 1 while its other detection criteria differ. These fractions describe the condition grid, not probabilities for new faults in deployments.

## Budget and acquisition tradeoffs

The prespecified exact-checker/intact-impact/exact-state-profile/no-raw-reuse request anchor illustrates the operating limits. At 12N endpoints, equal-case introduction recall is 0.5000 under CG1 and 0.8333 under budgeted retest-all, while both consume 12N. At 24N, introduction recall is 1.0000 for both; CG1 consumes a mean 21.1032 endpoints per task, versus 24 for retest-all. Equal introduction recall does not assert equal revealing-variant coverage.

The complete reuse strata also preserve mixed outcomes. With exact-state profiles and exact-paid raw reuse in the request frame, the average CG1-minus-retest-all introduction difference is +0.0741 across the registered repeated worlds, with +33.8333 native endpoints and -3.3981 reference-discordant alarms. With exact-state profiles and no raw reuse it is -0.5139 introductions, -22.1111 endpoints, and -2.8634 alarms. A lower alarm count can accompany less testing; it is not by itself evidence of a more accurate checker.

CG1 can simplify its selected arm after acquisition while still paying for profiling. Therefore, simpler-arm selection and avoiding acquisition are distinct decisions. The evidence supports acquisition and reuse limits, plus tradeoffs among repeated detection, once-per-case detection, alarms and cost. It does not support a universal winner or externally validated selection guidance.

See `THREE_GRANULARITY_CSV_AUDIT.json` for independently checked table hashes and complete reuse-stratum deltas. No new application import, native task or model call was performed by this auditor.
