# Additional post hoc recorded-outcome results (A01–A14 / R01–R14)

Source: [complete revision outputs](../results/revision_v10/). This digest reads the completed outputs; it does not run trajectories or change the frozen analysis. [RUN_RECEIPT.json](../results/revision_v10/RUN_RECEIPT.json) reports COMPLETE, 2,016 original trajectories verified, 10,920 canonical input configurations, 10,608 distinct normalized engine identities, and 11,976 extension memberships. The 312 explicit-default aliases are recorded separately. Native requests, model calls, and attempted prohibited dispatches are all **zero**. The original archive verification covers 4,489 manifest-bound files plus the manifest.

All extensions are post hoc diagnostics on the same four upstream cases, eight tasks per application, three retained passes, and authored repeated fault/repair sequences. Counts below are repeated revealing task-change opportunities, not newly discovered or independent defects. A request is an allocated saved observation. Each ordinary anchor contains 24 contexts: two applications × two orders × three passes × budgets 128/256, at horizon 16. Aggregated counts describe this finite anchor only; they are not population effect estimates.

## R01: immediate recognition and feedback differ

At judgment probability .25, omission probability .25, and the original mask seed:

| Method | Exact recognition / exact history | Perturbed recognition / exact history | Exact recognition / perturbed history | Both perturbed |
|---|---:|---:|---:|---:|
| CG1 | 261 | 142 | 240 | 126 |
| Always combined | 261 | 142 | 244 | 129 |
| Impact only | 237 | 124 | 237 | 124 |
| Paid history only | 141 | 73 | 155 | 76 |
| Cost only | 126 | 62 | 126 | 62 |
| Catalog retesting | 288 | 159 | 288 | 159 |
| Seeded random | 284 | 166 | 284 | 166 |

Each entry sums detections over 24 contexts with 384 reference opportunities. For CG1, recognition-only error loses 119 detections while preserving the selected revealing count at 261. Feedback-only error reduces selected revealing pairs and exact recognitions to 240: 10 contexts decline and 14 tie. Both channels perturbed give 126; the descriptive channel interaction is +5, so the two changes are not simply additive. CG1 false alarms are 0, 112, 0, and 118 across the four columns. Requests remain 3,936 in every CG1 channel condition.

Feedback corruption does **not** uniformly reduce every policy: paid history-only gains 14 detections in the feedback-only comparison (8 contexts improve, 5 decline, 11 tie). Policies that do not use history have no feedback-only detection change. This supports a bounded separation of immediate recognition loss from sequential selection changes; it does not estimate a real checker’s error rate.

Evidence: [ERROR_CHANNEL_DECOMPOSITION.csv](../results/revision_v10/ERROR_CHANNEL_DECOMPOSITION.csv), [ERROR_CHANNEL_SUMMARY.csv](../results/revision_v10/ERROR_CHANNEL_SUMMARY.csv), [R01_METRICS.csv](../results/revision_v10/R01_METRICS.csv).

## R05–R08 and R07: cheap controls and the local gate

All four profile-free historical rules tie catalog retesting on detections, false alarms, and allocated requests in all 48 exact/exact or perturbed/perturbed anchor comparisons. Their histories/rankings therefore show no additional detection benefit over this catalog control in this frame. “Profile-free” describes acquisition, not necessarily fewer total consumed requests.

The CG1 comparison changes with the budget. Each row below sums 12 contexts and has 192 reference opportunities; TP means recognized revealing pairs, FP means reference-discordant alarms.

| Budget | Channels | CG1 TP / FP / requests | Catalog and each profile-free control TP / FP / requests |
|---:|---|---:|---:|
| 128 | Both exact | 69 / 0 / 1,536 | 96 / 0 / 1,536 |
| 128 | Both perturbed | 19 / 39 / 1,536 | 52 / 102 / 1,536 |
| 256 | Both exact | 192 / 0 / 2,400 | 192 / 0 / 3,072 |
| 256 | Both perturbed | 107 / 79 / 2,400 | 107 / 203 / 3,072 |

At 128 requests, the controls detect more at the same request allocation, with more noisy false alarms. At 256 requests, CG1 ties detections while consuming fewer requests and producing fewer noisy false alarms. Do not merge these into a claim that extra request spending caused all detection gains.

The **paid** `CG1_local` comparison isolates the rule change with matched profiling, impact evidence, budgets, and masks. It ties CG1 on all 24 exact-channel comparisons. With both channels perturbed, it gains three repeated detections in two contexts and ties in 22, with no detection losses; total false alarms decrease by two, but one context’s false alarms increase. No additional defect-trajectory instances are detected. This is a small exploratory sequential-policy difference, with own histories allowed to diverge, not validation of a general gate improvement. The separate `local_compatible_history` arm also changes acquisition/impact/ranking and cannot isolate the gate.

R08 actually uses **sum exp(-0.5 × age)**, not `0.5**age`. This agrees with frozen code and design; the corresponding half-life is about 1.386 episodes. Recent-failure-first means most recent **recognized paired regression** (old judged pass, new judged fail), not every failing endpoint.

Evidence: [PROFILE_FREE_BASELINES.csv](../results/revision_v10/PROFILE_FREE_BASELINES.csv), [R07_PAID_LOCAL_GATE_COMPARISONS.csv](../results/revision_v10/R07_PAID_LOCAL_GATE_COMPARISONS.csv), [R05_METRICS.csv](../results/revision_v10/R05_METRICS.csv)–[R08_METRICS.csv](../results/revision_v10/R08_METRICS.csv).

## R02–R04 and R12: perturbation and ranking sensitivity

For CG1 at the fixed .25 omission anchor, judgment probabilities 0/.05/.10/.15/.25/.40 give 261/230/204/165/126/74 detections and 0/37/62/88/118/185 false alarms over the same 24 contexts. All allocate 3,936 requests. This is one nested synthetic-mask sensitivity; it is not an empirical checker calibration.

For CG1 at judgment probability .25, omission probabilities 0/.10/.25/.40 give 118/119/126/98 detections, with request allocations 4,158/4,086/3,936/3,630. The detection response is nonmonotone. Different admissions, paid work, and history trajectories accompany the intervention; .25 must not be presented as an optimized or generally superior omission rate.

R04 evaluates 20 mask seeds at three anchors, not a complete probability cross-product. At the combined (.25,.25) anchor, the fixed-arm detection contrast is IH − I − H + C, summing three retained passes **within each seed**:

| Application | Order | Budget | Negative / zero / positive masks | Median | Range |
|---|---|---:|---:|---:|---:|
| Rasa | Interleaved | 128 | 5 / 6 / 9 | 0 | −3 to 2 |
| Rasa | Blocked | 128 | 7 / 5 / 8 | 0 | −6 to 3 |
| Rasa | Interleaved | 256 | 19 / 1 / 0 | −4 | −10 to 0 |
| Rasa | Blocked | 256 | 20 / 0 / 0 | −7 | −14 to −1 |
| Vanna | Interleaved | 128 | 0 / 13 / 7 | 0 | 0 to 3 |
| Vanna | Blocked | 128 | 0 / 9 / 11 | 1 | 0 to 5 |
| Vanna | Interleaved | 256 | 12 / 6 / 2 | −1 | −2 to 1 |
| Vanna | Blocked | 256 | 6 / 14 / 0 | 0 | −5 to 0 |

The sign depends on application, order, budget, and mask. At omission-only (judgment p=0), every 256-budget contrast is zero. Preserve these floors/ceilings and anchor distinctions instead of pooling 480 heterogeneous mask worlds into one effect or treating 20 masks as 20 defects.

R12 varies ranking seeds while holding the endpoint-mask seed fixed. Across 20 ranking seeds, summing the six order/pass contexts within each application and budget, Rasa’s 128-budget detections range 20–29 (median 24), and Vanna’s range 21–34 (median 29.5). At 256 all seeds tie: 49 for Rasa and 58 for Vanna, consistent with complete-catalog selection. This limits claims based on a single random baseline realization.

Evidence: [R02_METRICS.csv](../results/revision_v10/R02_METRICS.csv), [R03_METRICS.csv](../results/revision_v10/R03_METRICS.csv), [R04_MASK_INTERACTION_DISTRIBUTIONS.csv](../results/revision_v10/R04_MASK_INTERACTION_DISTRIBUTIONS.csv), [R12_METRICS.csv](../results/revision_v10/R12_METRICS.csv).

## R09–R14: acquisition and resource results

- **R09, cached old endpoints:** Exact judgments only, empty initial cache, and reuse restricted to earlier own selected endpoints with identical state/task/pass, raw output hash, and exact judgment. At budget 128, each application’s six contexts gain 18 detections and consume 18 fewer requests; three contexts improve and three tie. At 256, each application ties detections while consuming 528 fewer requests across six contexts. These are conditional byte/output-cache results, not proof of safe caching under nondeterministic outputs.
- **R10, acquisition reservation:** The rule knows the authored future state schedule and reserves deterministic future acquisition request units, without future outcomes or unpaid duration estimates. For CG1 at budget 128, Rasa loses two detections across six contexts and Vanna gains five; requests tie. At 256 detections tie in both applications; Vanna consumes 18 fewer requests. The direction is mixed, not a uniform allocator improvement.
- **R11, m=1/2/3:** The first m retained old records supply both latency estimates and dependency traces, and only those records are charged. At budget 128, CG1 exact detections are 147/123/69 with request allocations 1,458/1,524/1,536 across 12 contexts. With both channels perturbed, detections are 79/61/19 and false alarms 66/55/39. At budget 256, all three intensities tie exact detections at 192 and noisy detections at 107, while requests are 1,824/2,112/2,400. Lower profiling intensity helps this finite acquisition tradeoff; it changes sample coverage/estimation as well as cost and is not a universal recommendation that one profile suffices. Six profile-free controls at m=0 are separate comparators.
- **R13, reuse:** Relative to always reuse, CG1 no-reuse loses 15 detections at budget 128 and 68 at 256; deterministic partial reuse loses 11 and 49, respectively, across 12 contexts per budget. At 128, consumed requests also fall (−240/−96) because required acquisitions can leave work unaffordable; lower expenditure is not improved efficiency. At 256, consumed requests rise (+516/+642) while detections fall. False alarms fall with fewer useful selected opportunities. These are reacquisitions of the same three saved states, **not genuinely new versions**. Partial reuse targets half of eligible reuse events using a fixed hash; it is not a sampled state-novelty experiment.
- **R14, recorded durations:** Exact channels, no request cap, common setup plus .5 or 1.0 times the full saved paired-duration allowance. At fraction .5, CG1 detects fewer than catalog retesting in every application/order cell after pooling three passes: Rasa interleaved 20 vs 36, Rasa blocked 25 vs 37, Vanna interleaved 18 vs 30, and Vanna blocked 23 vs 35. At fraction 1.0, all four cells tie at 48 detections, while CG1 consumes 600 allocated requests per three-pass cell and catalog retesting consumes 714–748. Ranking is sealed before an idealized accountant inspects the next chosen pair’s recorded duration; the episode stops at its first unaffordable pair. This is not implementable advance runtime knowledge, measured online throughput, a timeout experiment, or a deadline guarantee. Duration sums include charged native, profile, checker, feature and setup components, excluding controller CPU.

Evidence: [RESOURCE_MATCHED_COMPARISONS.csv](../results/revision_v10/RESOURCE_MATCHED_COMPARISONS.csv), individual [R09_METRICS.csv](../results/revision_v10/R09_METRICS.csv)–[R14_METRICS.csv](../results/revision_v10/R14_METRICS.csv), and [R14_RATIO_NORMALIZED_CELLS.csv](../results/revision_v10/R14_RATIO_NORMALIZED_CELLS.csv). Keep cache, allocation, intensity, reuse and duration contrasts in separate panels; the omnibus `resource_sensitivity_summary` mixes intervention values and is not a common treatment effect.

These diagnostics strengthen the evidence-acquisition and selective-observation account while retaining the four-case external-validity limit. They do not establish native deployment performance.

Reconstruction: [one-command guide](../experiment/revision_v10/README.md). Figure sources: [analytical acquisition boundary](../results/tikz/acquisition-boundary.tex) and [recognition/history channels](../results/tikz/posthoc-channels.tex). Original analyses A01–A14 are retained under [original_saved_analysis](../results/revision_v10/original_saved_analysis/).
