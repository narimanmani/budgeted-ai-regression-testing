"""Write the final scientific narrative from complete saved tables; no native calls."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import statistics

ROOT = Path(__file__).resolve().parents[1]
LABELS = {'CG1': 'CG1', 'always_combined': 'Always combined', 'budgeted_retest_all': 'Budgeted retest-all',
          'profile_free_history': 'Profile-free history', 'recent_failure': 'Recent failure', 'seeded_random': 'Seeded random',
          'cost_only': 'Cost only (profiled)', 'impact_only': 'Impact only (profiled)', 'history_only': 'History only (profiled)'}
CASES = {'VANNA_TEXT_MEMORY_DISCRIMINATION': 'Vanna: mixed memory',
         'VANNA_HISTORY_OPTIONAL_FIGURE': 'Vanna: optional history figure',
         'VANNA_REDRAW_CHART_INSTRUCTIONS': 'Vanna: instructed redraw',
         'HAYSTACK_JOINED_DEFAULT': 'Haystack: joined defaults',
         'HAYSTACK_AGENT_OPTIONAL_PROMPT': 'Haystack: optional Agent prompt',
         'RASA_SQL_TRACKER_EVENT_ORDER': 'Rasa: indexed SQL tracker'}


def read_csv(name):
    with (ROOT / name).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join('---' for _ in headers) + ' |',
                      *['| ' + ' | '.join(str(value) for value in row) + ' |' for row in rows]])


def mean(rows, name):
    return statistics.fmean(float(row.get(name) or 0) for row in rows)


def pct(value):
    return f'{100 * value:.2f}%'


def main():
    completion = json.loads((ROOT / 'results/STUDY_COMPLETION.json').read_text(encoding='utf-8'))
    assert completion['fresh_policy_cells'] == 18
    cases = read_csv('results/CASE_NATIVE_EVIDENCE.csv')
    sizes = {row['case_id']: int(row['tasks']) for row in cases}
    metrics = read_csv('replay_results/TRAJECTORY_METRICS.csv')
    case_means = read_csv('results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv')
    fresh = read_csv('results/FRESH_POLICY_CONFIRMATION.csv')
    wtl = read_csv('results/interpretation/WTL_BY_CASE_ALL_THREE_LEVELS.csv')
    comparisons = read_csv('results/interpretation/CASE_COMPARISONS_ALL_THREE_LEVELS.csv')
    code_wtl_groups = defaultdict(Counter)
    for row in comparisons:
        for level in ('pair', 'introduction', 'case_once'):
            code_wtl_groups[(row['codebase'], row['frame'], row['baseline'], level)][row[level + '_case_mean_outcome']] += 1
    code_wtl = [{'codebase': codebase, 'frame': frame, 'baseline': baseline, 'outcome_level': level,
                 'case_wins': counts['win'], 'case_ties': counts['tie'], 'case_losses': counts['loss'],
                 'distinct_cases': sum(counts.values()),
                 'scope': 'Signs of within-case descriptive condition means; detection only, not joint cost/alarm dominance.'}
                for (codebase, frame, baseline, level), counts in sorted(code_wtl_groups.items())]
    with (ROOT / 'results/CODEBASE_WINS_TIES_LOSSES.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(code_wtl[0]))
        writer.writeheader(); writer.writerows(code_wtl)
    code_wtl_display = []
    for codebase in ('haystack', 'rasa', 'vanna'):
        for baseline in ('always_combined', 'budgeted_retest_all', 'seeded_random'):
            cells = []
            for level in ('pair', 'introduction', 'case_once'):
                row = next(r for r in code_wtl if r['codebase'] == codebase and r['frame'] == 'requests' and r['baseline'] == baseline and r['outcome_level'] == level)
                cells.append(' / '.join(str(row['case_' + key]) for key in ('wins', 'ties', 'losses')))
            code_wtl_display.append([codebase, LABELS[baseline], *cells])
    request_means = [row for row in case_means if row['frame'] == 'requests']
    all_methods = []
    for method in LABELS:
        rows = [row for row in request_means if row['method'] == method]
        all_methods.append([LABELS[method], pct(mean(rows, 'mean_pair_recall')), pct(mean(rows, 'mean_introduction_recall')),
            pct(mean(rows, 'mean_case_once_detection')), f"{mean(rows, 'mean_missed_fault_introductions'):.3f}",
            f"{mean(rows, 'mean_reference_discordant_alarms'):.3f}",
            f"{statistics.fmean(float(row['mean_cost_native_requests']) / sizes[row['case_id']] for row in rows):.3f}"])
    fault_rows = []
    for cid in sorted(CASES):
        for method in ('CG1', 'budgeted_retest_all', 'seeded_random'):
            row = next(r for r in request_means if r['case_id'] == cid and r['method'] == method)
            fault_rows.append([CASES[cid], LABELS[method], pct(float(row['mean_pair_recall'])), pct(float(row['mean_introduction_recall'])),
                pct(float(row['mean_case_once_detection'])), f"{float(row['mean_missed_fault_introductions']):.3f}",
                f"{float(row['mean_reference_discordant_alarms']):.3f}"])
    code_rows = []
    for codebase in ('haystack', 'rasa', 'vanna'):
        for method in ('CG1', 'budgeted_retest_all', 'seeded_random'):
            rows = [r for r in request_means if r['codebase'] == codebase and r['method'] == method]
            code_rows.append([codebase, len(rows), LABELS[method], pct(mean(rows, 'mean_pair_recall')),
                pct(mean(rows, 'mean_introduction_recall')), f"{mean(rows, 'mean_reference_discordant_alarms'):.3f}",
                f"{statistics.fmean(float(row['mean_cost_native_requests']) / sizes[row['case_id']] for row in rows):.3f}"])
    wtl_rows = []
    for method in LABELS:
        if method == 'CG1':
            continue
        counts = []
        for level in ('pair', 'introduction', 'case_once'):
            row = next(r for r in wtl if r['frame'] == 'requests' and r['baseline'] == method and r['outcome_level'] == level)
            counts.append(' / '.join(row['case_' + key] for key in ('wins', 'ties', 'losses')))
        wtl_rows.append([LABELS[method], *counts])
    anchor = [r for r in metrics if r['frame'] == 'requests' and r['judgment_channel'] == 'exact'
              and r['impact_level'] == 'observed_native_edges' and r['profile_reuse'] == 'exact_state' and r['endpoint_reuse'] == 'none']
    anchor_rows = []
    for level, budget in enumerate(('12N', '24N', '36N')):
        for method in ('CG1', 'always_combined', 'budgeted_retest_all', 'seeded_random'):
            rows = [r for r in anchor if int(r['budget_level']) == level and r['method'] == method]
            anchor_rows.append([budget, LABELS[method], pct(statistics.fmean(float(r['detected_true_regressions']) / float(r['reference_regression_opportunities']) for r in rows)),
                pct(statistics.fmean(float(r['detected_fault_introductions']) / 6 for r in rows)), pct(mean(rows, 'distinct_case_detected')),
                f"{statistics.fmean(float(r['cost_native_requests']) / sizes[r['case_id']] for r in rows):.3f}"])
    fresh_rows = [[CASES[row['case_id']], LABELS[row['method']], row['physical_calls'] + '/' + row['resource_budget'],
                   row['detected_true_regressions'] + '/' + row['reference_regression_opportunities'],
                   row['detected_fault_introductions'] + '/' + row['fault_introductions'], row['distinct_case_detected'],
                   row['reference_discordant_alarms']] for row in fresh]
    fresh_summary = []
    for method in ('CG1', 'budgeted_retest_all', 'profile_free_history'):
        rows = [row for row in fresh if row['method'] == method]
        total = lambda key: sum(int(float(row.get(key) or 0)) for row in rows)
        fresh_summary.append([LABELS[method], total('physical_calls'), total('cost_profile_requests'),
            str(total('distinct_case_detected')) + '/6',
            str(total('detected_fault_introductions')) + '/' + str(total('fault_introductions')),
            str(total('detected_true_regressions')) + '/' + str(total('reference_regression_opportunities')),
            total('reference_discordant_alarms')])
    native_table = table(['Fault', 'Tasks', 'Revealing / unaffected', 'Bank calls', 'Fresh calls'],
        [[CASES[row['case_id']], row['tasks'], row['affected_variants'] + ' / ' + row['unaffected_tasks'], row['bank_physical_calls'], row['fresh_physical_calls']] for row in cases])
    content = f'''# Six-fault comparative extension: completed results

The extension completed the six new mixed suites, frozen nine-method comparison,
and all 18 separately executed native confirmation cells. Its main finding is
that evidence acquisition and reuse determine whether selective testing pays
off. The frozen conditional chooser (CG1) does not show an additional detection
advantage over always combining the profiled mechanisms. Simpler testing remains
competitive and often preferable under the declared conditions.

## 1. What was executed

{native_table}

The 44 tasks comprise 13 revealing variants and 31 unaffected tasks. Every case
uses its actual upstream fixing commit and buggy direct parent, with unchanged
production packages and explicitly declared external fixtures. The new bank
contains **264 physical observations**: 39 expected buggy contract failures,
39 fixed revealing-input passes and 186 unaffected contract passes. All expected
contrasts reproduce in each of three passes. Invalid-request controls pass when
the documented rejection is correct.

The frozen factorial produced **46,656 recorded trajectories and 559,872
decisions** from that bank. Replay and analysis made zero new native calls.
The separate short confirmation made **{completion['fresh_actual_observations']:,}
fresh physical calls** across all six cases and three prospectively chosen
methods. Total new native attempts were **{completion['total_actual_native_observations']:,}**,
with no pending attempts, timeout or startup incident. Every selected fresh
contract outcome matched the sealed bank. No LLM generation, paid provider call,
learned-model download or human answer review was used.

These six comparative cases complement the original four under a different
protocol. The original observations, counters, findings and manuscript are
preserved. A pooled common-protocol ten-case effectiveness estimate is not made.

## 2. Design, budgets and reference

The [experiment guide](README.md) and [effective protocol](EFFECTIVE_PROTOCOL.json)
specify all steps, environments, source commitments, nine methods and the
prospective local freeze. Each replay contains twelve authored alternating
fault/repair episodes, six reintroductions of one known fault. Budgets are 12N,
24N or 36N native task invocations, and corresponding recorded warm/cold-duration
allowances; N varies by case. The complete design also crosses three native
passes, intact/incomplete impact, exact/noisy current and feedback judgments,
profile retention/reacquisition and symmetric exact-paid raw reuse permissions.

All methods pay applicable acquisition, native profile/selection, feature,
checker, coordination, feedback and reuse processing costs. CG1's simpler-arm
choice follows paid profiling, so it does not remove that cost. Actual function
footprints and dispatched routes establish impact evidence without using private
affected labels. Historical feedback comes only from earlier own selected
operational judgments. The private executable contract supplies evaluation
truth after decisions. The full output includes deadline-censored work and
budget exhaustion; unselected/future truth is unavailable to the chooser.
The profile-free history and recent-failure controls use earlier own paired
old-pass/new-fail alarms with catalog-order ties. Recent failure here means the
most recent such paired alarm, not any persistent failing endpoint.

Warm costs include native test setup/entry/cleanup. Cold sensitivity adds measured
imports/bootstrap; neither measures full deployed online latency or persistent
service throughput. OS/container launch and scientific artifact preservation
overheads are recorded separately. Three profiles per task, actual consumed
features and measured processing elapsed time are included. Heterogeneous native
task counts are not interchangeable backend-operation costs across codebases.

## 3. Detection, missed introductions and alarms

Three outcomes are reported separately: revealing test-pair recognition; finding
at least one revealing pair at each fault introduction; and finding the
underlying case at least once. The case-once mean below is a fraction of authored
grid conditions, not an estimated probability for a new real-world fault.

The following request-frame summaries weight the six cases equally and all
registered conditions equally within each case. They include both noise levels
and both reuse policies; those artificial weights are descriptive.

{table(['Method', 'Pair recall', 'Introduction recall', 'Case once', 'Missed introductions / 6', 'Discordant alarms', 'Charged calls / N'], all_methods)}

Lower alarm counts can accompany reduced coverage. They do not establish a more
accurate checker. Under the exact functional checker, reference-discordant alarms
are zero throughout the grid. In noisy conditions, operational alarms and missed
regressions are evaluated against the unchanged contract. Per-case denominators,
alarm rates and precision are retained in
[the alarm/rate table](results/interpretation/ALARM_AND_MISSED_INTRODUCTION_RATES.csv).

### Outcomes by fault

{table(['Fault', 'Method', 'Pair recall', 'Introduction recall', 'Case once', 'Missed / 6', 'Alarms'], fault_rows)}

These are condition means; for example, reduced pair coverage does not mean the
underlying fault was never found. All nine methods and all component costs are
available in [the complete case table](results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv).

### Outcomes by codebase

{table(['Codebase', 'Cases', 'Method', 'Pair recall', 'Introduction recall', 'Alarms', 'Charged calls / N'], code_rows)}

Cases receive equal weight within each codebase. The codebase sizes (two
Haystack, one Rasa, three Vanna) are explicit. This is not a population estimate
over independent applications. The
[complete codebase table](results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv)
retains every method and cost component.

### Wins, ties and losses

These signs compare each case's mean CG1 outcome with each baseline, over the
registered request worlds. Columns are **wins / ties / losses** for CG1.

{table(['Baseline', 'Revealing pairs', 'Introductions', 'Case once'], wtl_rows)}

The three levels can disagree. Against retest-all, pair and introduction means
lose in all six cases, while case-once means yield one win, one tie and four
losses. This does not mean CG1 misses six faults in every condition. Full
[matched-world differences](results/interpretation/MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv),
[all-frame W/T/L](results/interpretation/WTL_BY_CASE_ALL_THREE_LEVELS.csv),
and [condition-specific W/T/L](results/interpretation/CONDITIONAL_WTL_ALL_THREE_LEVELS.csv)
retain wins, ties and losses without pooling repeated worlds as independent faults.

The same case-mean signs, grouped by codebase, are:

{table(['Codebase', 'Baseline', 'Pair W/T/L', 'Introduction W/T/L', 'Case-once W/T/L'], code_wtl_display)}

[All codebase W/T/L rows](results/CODEBASE_WINS_TIES_LOSSES.csv) retain every
baseline and frame. These signs concern detection; joint cost/alarm comparisons
are reported separately below.

## 4. When acquisition is affordable, and when reuse changes the answer

The prespecified exact-checker, intact-impact anchor retains paid exact-state
profiles and disables raw-result reuse. All budgets, cases, methods and native
passes are retained; selected methods below illustrate the operating limit.

{table(['Budget', 'Method', 'Pair recall', 'Introduction recall', 'Case once', 'Charged calls / N'], anchor_rows)}

At 12N, CG1's mean introduction recall is 50%, versus 83.33% for retest-all.
At 24N, both find all six cases, every introduction and every revealing pair;
CG1 uses fewer native calls in four cases and ties in two. At 36N, detection
remains complete, but CG1 spends more than retest-all in Agent and Rasa. Always
combining the mechanisms matches CG1's detection at these anchors.

Joint request-frame comparison maximizes detected introductions and minimizes
discordant alarms and charged native calls. Against retest-all, CG1 dominates
in 319 of 1,728 matched worlds, is dominated in 544, trades off in 813 and is
identical on those criteria in 52. These are authored repeated conditions,
not independent faults or a deployment selection rule. The complete
[joint resource/outcome table](results/interpretation/PARETO_INTRODUCTION_ALARM_RESOURCE.csv)
retains every baseline, case and frame. Identical request criteria need not
imply identical elapsed processing time.

When exact-paid raw reuse is granted symmetrically at 24N/36N, retest-all retains
complete detection with 2N native calls per case. CG1 already pays at least 6N
profile calls. The apparent no-raw-reuse native savings therefore do not extend
to this reuse condition. At 12N with raw reuse, CG1 has one introduction case-mean
win and five ties against retest-all, while both find every case at least once.
The interpretation retains every such stratum rather than selecting a favorable
budget. Exact-state fixture reuse is not evidence that cached stochastic outputs
or results from new versions are safe. State identity here is declared logical
code/input/configuration equivalence; independently created UUIDs, cache/store
identifiers and timestamps do not make the underlying databases bit-identical.

![Introduction detection by fault, method and budget](figures/primary_detection_by_case.png)

![Acquisition and reuse cost tradeoffs](figures/reuse_cost_tradeoffs.png)

The [figure directory](figures/) includes pair-recall and case-once companion
views, missed introductions, CSV values, SVG and native TikZ for every chart.
Calls charged inside recorded trajectories are simulated resource charges; only
the bank and separate confirmation rows are new physical executions.

## 5. Failure judgments, history and interaction limits

Controlled current-checker errors directly suppress recognition and introduce
discordant alarms. Feedback-only errors can change future ranking while current
judgments remain exact. For CG1 in the request frame, mean pair recall is 70.58%
with exact judgments, 41.23% with current-only noise, 69.53% with feedback-only
noise and 40.59% with both channels noisy, averaging other registered conditions.
These are fixed 25% potential endpoint perturbations, not measured semantic
judge error rates. Helpful and harmful finite ranking changes are both retained.

The fixed impact-by-history request contrast is positive in 121 repeated cells,
zero in 1,452 and negative in 155. These contrasts describe sequential-policy
regimes, not independent causal samples. Across request and cold frames, CG1
and always-combined recognition ties in every matched world. Warm-duration
differences are small deadline/processing-sensitive differences, with no robust
additional CG1 advantage. Complete contrasts and operating limits are discussed
in [the interpretation](results/interpretation/FINDINGS.md).

![Separate current-judgment and historical-feedback effects](figures/current_feedback_detection_delta.png)

## 6. Fresh policy confirmation

Each cell below executes new actual native tasks over four authored episodes,
an 8N budget, exact checker, intact impact, exact-state profile reuse and no raw
reuse. Three methods were fixed before collection. Profiles consume each
method's own budget. The bank supplies opportunity denominators only after the
trajectory; selected judgments come from fresh receipts.

{table(['Fault', 'Method', 'Physical calls / cap', 'Pairs recognized / opportunities', 'Introductions detected / 2', 'Case found', 'Alarms'], fresh_rows)}

All {completion['fresh_actual_observations']:,} fresh native observations, including
paid profile calls, match the bank contracts,
with zero discordant alarms under the exact checker. This confirms selected
functional outcomes and actual request accounting at one short operating point.
It does not validate every replay duration/noise/reuse regime or provide an
independent application/change cohort. Complete native costs are in
[the fresh cell export](results/FRESH_POLICY_CONFIRMATION.csv) and
[physical collection components](results/PHYSICAL_COLLECTION_COMPONENTS.csv).

The complete six-case fresh comparison is:

{table(['Method', 'Physical calls', 'Paid profile calls', 'Cases found', 'Introductions found', 'Pairs recognized', 'Alarms'], fresh_summary)}

Each method receives the same per-case 8N cap; aggregate calls are counts, not
equal backend-operation costs across codebases. The twelve authored introductions
are two reintroductions per case, rather than twelve distinct defects.
[Fresh results by codebase](results/FRESH_CODEBASE_METHOD_SUMMARY.csv) retain
native/profile/selected calls and component seconds for every method.

## 7. Conclusion and limits for the paper

The study supports a bounded characterization: paying for impact/timing
evidence can reduce testing capacity at tight budgets; selective testing can
save calls once acquisition is affordable; and symmetric reuse may make simpler
retesting cheaper again. Current judgments and accumulated feedback affect
recognition and later selection differently. Detection, misses, alarms and
costs must therefore be interpreted together. This extension supplies no
evidence that CG1 improves on always combining the profiled mechanisms.

The six faults are real upstream faults, but the suites are source-informed,
recurrence sequences are authored, reference contracts are functional, and the
external responses/embeddings are controlled. Rasa's extra SQLite index and
dependency-image mismatch, Vanna's retained guarded import probes and in-process
routes, one fixed masking/ranking seed, and instrumented cost measurements limit
scope. No claim is made about unseen application validation, semantic answer
quality, changing model weights, naturally incompatible history, natural change
chronology or measured production deadline guarantees. More trajectories cannot
remove the six-case/three-codebase evidence boundary.

## Verification and preservation

The [saved-evidence verifier](verify_artifact.py) checks the distributed bytes,
native receipts/contracts, meter and all fresh sealed policy trajectories. Its
full option reconstructs all recorded policy choices and costs using original
operation/input-bound processing-time tapes. Saved verification makes zero
application/model calls and is distinct from native replication. The
[audit directory](audit/) records independent source, contract, normalization,
arithmetic and full-stream checks; [the completion receipt](results/STUDY_COMPLETION.json)
binds final physical counts. The preserved-evidence check reports every old
file examined and any changes explicitly. No manuscript or remote repository
has been changed by this extension.
'''
    (ROOT / 'RESULTS.md').write_text(content, encoding='utf-8')
    print('Wrote RESULTS.md from all completed saved tables.')


if __name__ == '__main__':
    main()
