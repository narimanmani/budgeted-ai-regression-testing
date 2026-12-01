# Interpretation of the completed six-case comparison

The recorded comparison is complete: 264 native bank observations support
46,656 counterfactual trajectories and 559,872 decisions. This interpretation
reads only CSV/JSON outputs; it performs no application/model call and no large
trajectory reconstruction. Fresh native confirmation is a separate running
campaign and is not treated as completed evidence here. The original four-case
comparison remains a separate preserved study.

## Detection has three different meanings

- **Revealing-pair recognition:** recognized true old-pass/new-fail task pairs
  divided by all reference-revealing task pairs. Multiple witnesses of one
  fault contribute multiple pair opportunities.
- **Fault-introduction recall:** introductions with at least one recognized
  revealing task divided by the six authored introductions of that known fault.
- **Case detected at least once:** a binary outcome for whether the trajectory
  detects the one underlying case at least once. Its mean across condition/pass
  worlds is not a percentage of independent faults in a population.

Repeated repairs, introductions, task variants, masks and native passes do not
increase the six-fault sample. In particular, a loss in revealing-pair coverage
does not necessarily mean the underlying fault was never detected.

## Main result across the complete registered condition grid

The following request-frame means give every upstream case equal weight and
every registered condition/pass world equal weight within case. Those artificial
grid weights are descriptive, not a deployment-frequency model.

| Method | Pair recall | Introduction recall | Mean case-once outcome | Mean discordant alarms | Mean allocated task calls / task count |
|---|---:|---:|---:|---:|---:|
| CG1 | 55.48% | 66.51% | 93.17% | 1.837 | 16.898 |
| Always combined | 55.48% | 66.51% | 93.17% | 1.837 | 16.898 |
| Budgeted retesting | 72.94% | 87.27% | 97.22% | 5.634 | 11.000 |
| Profile-free history | 72.94% | 87.27% | 97.22% | 5.634 | 11.000 |
| Recent positive pair | 72.94% | 87.27% | 97.22% | 5.634 | 11.000 |
| Seeded random | 71.51% | 85.49% | 100.00% | 5.662 | 11.000 |
| Cost only, profiled | 47.65% | 58.29% | 84.72% | 3.903 | 18.398 |
| History only, profiled | 49.85% | 61.30% | 85.19% | 3.808 | 18.398 |
| Impact only, profiled | 53.37% | 63.98% | 92.71% | 1.906 | 16.898 |

CG1's mean missed introductions are 2.009 of six per request-frame trajectory,
versus 0.764 for budgeted retesting/profile-free history. It does not improve
upon always combined in this frame. The lower absolute alarm count is a
coverage/cost tradeoff under the same controlled checker, not evidence of a more
accurate failure judge. Per-case alarm rates and precision are retained in
ALARM_AND_MISSED_INTRODUCTION_RATES.csv.

Case-mean wins/ties/losses against budgeted retesting depend on the outcome:

| Frame | Pair recognition W/T/L | Introduction detection W/T/L | Case-once W/T/L |
|---|---:|---:|---:|
| Requests | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Recorded warm duration | 0 / 0 / 6 | 0 / 0 / 6 | 0 / 3 / 3 |
| Recorded cold duration | 0 / 0 / 6 | 0 / 0 / 6 | 0 / 4 / 2 |

These are signs of each case's mean across its registered worlds, not losses in
every matched cell and not six universally missed faults. In the request frame,
for example, CG1 has 57 introduction wins, 920 ties and 751 losses against
retesting among 1,728 repeated matched worlds. On binary case-once outcomes it
has 21 wins, 1,616 ties and 91 losses. The complete tables expose all conditions.

## Prespecified exact/intact anchors across every budget and frame

This anchor holds judgments exact, impact intact, profiles reusable at the exact
state, and raw endpoint reuse disabled. Each entry is an equal-case mean over
all six cases and all three native passes. Budgets are the registered half,
full and one-and-a-half full-suite allowances; duration allowances use their
recorded-cost anchor rather than a measured online deadline.

Values below are **pair recall / introduction recall / case-once mean**, in %.

| Frame | Allowance | CG1 | Budgeted retesting | Profile-free history |
|---|---:|---:|---:|---:|
| Requests | 0.5× (12N) | 22.22 / 50.00 / 50.00 | 61.11 / 83.33 / 83.33 | 61.11 / 83.33 / 83.33 |
| Requests | 1× (24N) | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Requests | 1.5× (36N) | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Warm duration | 0.5× | 39.81 / 71.30 / 72.22 | 58.80 / 85.19 / 88.89 | 61.11 / 88.89 / 88.89 |
| Warm duration | 1× | 98.15 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Warm duration | 1.5× | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Cold duration | 0.5× | 60.34 / 77.78 / 77.78 | 63.43 / 87.96 / 100 | 69.44 / 100 / 100 |
| Cold duration | 1× | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Cold duration | 1.5× | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |

Always combined has the same recognition values as CG1 at these anchors. All
anchor discordant alarms are zero because current judgments are exact. All nine
methods, six individual cases, three budgets and three frames are retained in
PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv, rather than selecting the
most favorable row.

At the 24N request anchor, CG1 and always combined retain all revealing pairs
while spending fewer native task invocations in four cases. The following are
mean **allocated calls per trajectory**, not additional physical experiments:

| Case | CG1 at 24N | Retesting at 24N or 36N | CG1 at 36N |
|---|---:|---:|---:|
| Vanna optional history figure | 132 | 144 | 132 |
| Vanna mixed memory | 114 | 168 | 114 |
| Vanna instructed redraw | 168 | 192 | 168 |
| Haystack joined default | 174 | 216 | 174 |
| Haystack optional Agent prompt | 144 | 144 | 156 |
| Rasa SQL event order | 192 | 192 | 216 |

All methods in this table have complete pair/introduction/case-once detection
and no discordant alarms. Every CG1 trajectory pays 6N profiling calls at these
exact-reuse/no-raw-reuse anchors. Larger allowances can therefore increase
advanced-method work without increasing detection. Absolute task units are not
pooled across different backends as equal physical costs.

## Symmetric raw reuse changes the operating point

The full factorial grants the same exact-paid raw reuse permission to all
methods, including retesting. Profiling can cache an opaque paid output but
does not give a free judgment; subsequent selected uses pay the checker/mask.

With exact judgments, intact impact and retained profiles, enabling raw reuse
at 24N or 36N preserves complete detection for both CG1 and retesting. Retesting
needs only 2N native invocations per case once both states' task outputs have
been observed. CG1 pays its 6N profile calls before additional selected misses,
so it loses the fresh-native-call advantage shown by the no-raw-reuse anchor.
This is an exact known-input recurrence result, not stochastic or new-version
cache safety.

At the lower 12N allowance, with the same exact/intact/profile-reuse conditions
and raw reuse enabled, CG1's mean introduction recall is 100%, versus 97.22%
for retesting; both detect every case at least once. Across six case means this
is one introduction win and five ties. Pair coverage is less uniform: three
case wins, two ties and one loss. Thus raw reuse can recover detection capacity
for the profiled mechanism while simultaneously making simple retesting much
less costly. REQUESTS_EXACT_INTACT_REUSE_ANCHORS.csv retains every method,
budget, case and both raw-reuse permissions for this descriptive comparison.

## Judgment and acquired-history effects

In the request frame, CG1's equal-case mean pair recall across all other
registered conditions is 70.58% with exact current/feedback judgments, 41.23%
with noisy current judgments and exact feedback, 69.53% with exact current
judgments and noisy feedback, and 40.59% when both channels are noisy. The
corresponding introduction recalls are 74.42%, 59.38%, 73.73% and 58.53%.

These controlled 0.25 endpoint perturbations distinguish immediate recognition
loss from later selection effects. Feedback contamination can change future
ordering even while current judgments remain exact and discordant alarms remain
zero. Its finite effect is not uniformly harmful: CG1's mean binary case-once
outcome rises slightly from 93.75% to 94.21% in the feedback-only perturbation
while its pair/introduction coverage falls. This is not evidence that inaccurate
history should be preferred; it shows that perturbing a finite ranking can help
one outcome while harming another.

For CG1's request-frame current-by-feedback pair-recognition contrast,
25 of 432 repeated condition cells are positive, 403 zero and four negative.
The positive mean contrast (+0.0556 pair recognitions) does not mean noisy
judgments improve on exact ones; overlapping losses and selection changes enter
the difference-in-differences. The fixed impact-by-history contrast is also
mostly zero: 121 positive, 1,452 zero and 155 negative request-frame cells.
These are descriptive sequential-policy regime contrasts, not independent
effect samples or estimates of natural semantic checker accuracy.

## What CG1 adds in this extension

CG1 and always combined have identical pair, introduction and binary case-once
outcomes in every one of the 1,728 request worlds and 1,728 cold-duration worlds.
Warm-duration worlds have one pair-recognition win, seven losses and 1,720 ties,
all differences in the Haystack joined-default case; binary case-once outcomes
still tie in every world. The warm differences involve recorded processing and
deadline sensitivity and do not support a robust additional CG1 advantage.

This extension therefore supplies no evidence that the conditional chooser
outperforms always combining the mechanisms. Its strongest evidence concerns
when profiling is affordable, when selective testing avoids unnecessary work,
how exact-state reuse changes that balance, and how current and historical
judgment channels affect different detection outcomes.

## Cost and validity cautions

The request-frame Pareto comparison uses introduction detection (maximize),
discordant alarms (minimize) and allocated native calls (minimize). Against
retesting, CG1 dominates in 319 of 1,728 worlds, is dominated in 544, trades off
in 813 and is identical in 52. Duration Pareto uses charged seconds instead of
calls. These are conditional descriptors, not a new deployable best-method
rule. A request-frame Pareto tie does not imply equal measured processing time.

The warm frame is a pre-imported native-test fixture model including actual
per-task constructors/setup/cleanup. The cold frame adds measured production
imports/bootstrap. Neither includes all OS/container launch/exit residual or
models persistent-service throughput; those physical controller costs remain
separate. The processing tapes use high-resolution elapsed intervals, include
scheduling variability and are not CPU-time measurements.

The six cases are known fixes with authored task variants and recurring
fixed/buggy states. Profiles-never-reused is a cost intervention on those same
states, not new source versions. Stable case-local change tokens also mean this
frame does not test natural cross-change history incompatibility. The one
precommitted ranking seed and operational mask mechanism do not establish a
population distribution of applications, changes or checker errors. The old
four-case study must not be pooled into an apparently uniform ten-case estimate.

The paper can support a bounded empirical characterization including unfavorable
comparisons and reuse-sensitive operating limits. It cannot claim a universal
CG1 winner, external guidance validation on untouched deployed applications,
semantic model-answer quality or online deadline guarantees from this replay.
Fresh native confirmation and artifact reconstruction must be assessed
separately before reporting the full extension complete.

## Output map

- ALL_METHODS_CASE_MEANS.csv and ALL_METHODS_CODEBASE_MEANS.csv: every method by
  case/codebase/frame; normalized pair and introduction coverage and costs.
- ALL_METHODS_OVERALL_CASE_WEIGHTED_MEANS.csv: descriptive equal-case full-grid
  means, not an expected deployment weighting.
- MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv: every matched pair/introduction/binary
  case-once difference and frame-resource Pareto classification.
- CASE_COMPARISONS_ALL_THREE_LEVELS.csv, WTL_BY_CASE_ALL_THREE_LEVELS.csv and
  CONDITIONAL_WTL_ALL_THREE_LEVELS.csv: all three outcome levels without treating
  worlds as independent defects.
- PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv and
  REQUESTS_EXACT_INTACT_REUSE_ANCHORS.csv: complete anchor conditions.
- ALARM_AND_MISSED_INTRODUCTION_RATES.csv: per-case alarm rates, precision and
  missed repeated introductions.
- PARETO_INTRODUCTION_ALARM_RESOURCE.csv and INTERACTION_SIGN_COUNTS.csv:
  descriptive dominance/tradeoffs and controlled interaction sign summaries.
