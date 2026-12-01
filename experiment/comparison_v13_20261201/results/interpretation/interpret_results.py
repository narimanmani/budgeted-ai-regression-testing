"""Read-only CSV interpretation of the sealed six-case comparison.

No application imports, native/model calls or gzip trajectory reconstruction.
Outcome distinctions: revealing pair, fault-introduction episode, and binary
case detected at least once. Repeated worlds are not independent faults.
"""
from collections import Counter, defaultdict
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'experiment/comparison_v13_20261201'
OUT = Path(__file__).resolve().parent
OUTCOMES = {
    'pair': 'detected_true_regressions',
    'introduction': 'detected_fault_introductions',
    'case_once': 'distinct_case_detected',
}
CONTEXT = ('case_id', 'codebase', 'native_pass', 'frame', 'budget_level',
           'impact_level', 'judgment_channel', 'profile_reuse', 'endpoint_reuse',
           'mask_seed', 'ranking_seed', 'episodes')
CONDITION = tuple(k for k in CONTEXT if k not in ('case_id', 'codebase', 'native_pass'))


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def val(row, key):
    return float(row.get(key) or 0)


def sign(value):
    return 'win' if value > 1e-12 else 'loss' if value < -1e-12 else 'tie'


def write(name, rows):
    path = OUT / name
    with path.open('x', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=sorted({k for row in rows for k in row}))
        writer.writeheader(); writer.writerows(rows)


def mean(values):
    return sum(values) / len(values) if values else None


def resource(row):
    return val(row, 'cost_native_requests') if row['frame'] == 'requests' else val(row, 'cost_budget_charged_seconds')


def dominance(a, b):
    """a versus b: maximize introductions, minimize alarms and charged resource."""
    av = (val(a, 'detected_fault_introductions'), -val(a, 'reference_discordant_alarms'), -resource(a))
    bv = (val(b, 'detected_fault_introductions'), -val(b, 'reference_discordant_alarms'), -resource(b))
    ge = all(x >= y - 1e-12 for x, y in zip(av, bv))
    gt = any(x > y + 1e-12 for x, y in zip(av, bv))
    return ge and gt


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Fresh output directory for reconstruction')
    args = parser.parse_args()
    if args.output:
        OUT = args.output.resolve()
        OUT.mkdir(parents=True, exist_ok=False)
    rows = read_csv(PHASE / 'replay_results/TRAJECTORY_METRICS.csv')
    bank = json.loads((PHASE / 'NATIVE_BANK.json').read_text(encoding='utf-8'))
    sizes = {c['case_id']: len(c['task_ids']) for c in bank['cases']}
    by_case = defaultdict(list); by_world = defaultdict(dict)
    for row in rows:
        by_case[(row['case_id'], row['codebase'], row['frame'], row['method'])].append(row)
        key = tuple(row[k] for k in CONTEXT)
        if row['method'] in by_world[key]: raise ValueError('Duplicate method in world')
        by_world[key][row['method']] = row
    assert len(rows) == 46656 and len(by_world) == 5184
    assert all(len(methods) == 9 for methods in by_world.values())
    case_summary = []
    for (cid, codebase, frame, method), values in sorted(by_case.items()):
        n = len(values)
        case_summary.append({'case_id': cid, 'codebase': codebase, 'frame': frame, 'method': method,
            'task_count': sizes[cid], 'repeated_condition_worlds': n,
            'mean_pair_recall': mean([val(r, 'detected_true_regressions') / val(r, 'reference_regression_opportunities') for r in values]),
            'mean_introduction_recall': mean([val(r, 'detected_fault_introductions') / val(r, 'revealing_fault_introductions') for r in values]),
            'mean_case_once_detection': mean([val(r, 'distinct_case_detected') for r in values]),
            'mean_discordant_alarms': mean([val(r, 'reference_discordant_alarms') for r in values]),
            'mean_native_requests': mean([val(r, 'cost_native_requests') for r in values]),
            'mean_native_requests_per_task': mean([val(r, 'cost_native_requests') / sizes[cid] for r in values]),
            'mean_profile_requests': mean([val(r, 'cost_profile_requests') for r in values]),
            'mean_selected_requests': mean([val(r, 'cost_selected_requests') for r in values]),
            'mean_cache_hits': mean([val(r, 'cost_raw_endpoint_cache_hits') for r in values]),
            'mean_warm_component_seconds': mean([val(r, 'cost_total_recorded_warm_component_seconds') for r in values]),
            'mean_cold_component_seconds': mean([val(r, 'cost_total_recorded_cold_component_seconds') for r in values]),
            'mean_censored_operations': mean([val(r, 'cost_censored_operations') for r in values])})
    write('ALL_METHODS_CASE_MEANS.csv', case_summary)
    overall = defaultdict(list)
    for row in case_summary: overall[(row['frame'], row['method'])].append(row)
    write('ALL_METHODS_OVERALL_CASE_WEIGHTED_MEANS.csv', [
        {'frame': frame, 'method': method, 'distinct_cases': len(values),
         'weighting': 'equal case; equal registered condition worlds within case',
         **{k: mean([r[k] for r in values]) for k in values[0] if k.startswith('mean_')}}
        for (frame, method), values in sorted(overall.items())])
    alarm_rows = []
    for (cid, cb, frame, method), values in sorted(by_case.items()):
        fp = sum(val(r, 'reference_discordant_alarms') for r in values)
        negative = sum(val(r, 'selected_nonregression_pairs') for r in values)
        tp = sum(val(r, 'detected_true_regressions') for r in values)
        alarm_rows.append({'case_id': cid, 'codebase': cb, 'frame': frame, 'method': method,
            'false_alarm_fraction_among_selected_nonregression_pairs': fp / negative if negative else None,
            'alarm_precision_in_registered_worlds': tp / (tp + fp) if tp + fp else None,
            'mean_discordant_alarms': fp / len(values),
            'mean_missed_fault_introductions': mean([val(r, 'revealing_fault_introductions') - val(r, 'detected_fault_introductions') for r in values]),
            'scope': 'Repeated controlled worlds; not natural checker accuracy or independent defects.'})
    write('ALARM_AND_MISSED_INTRODUCTION_RATES.csv', alarm_rows)
    codebases = defaultdict(list)
    for row in case_summary: codebases[(row['codebase'], row['frame'], row['method'])].append(row)
    write('ALL_METHODS_CODEBASE_MEANS.csv', [
        {'codebase': codebase, 'frame': frame, 'method': method, 'distinct_cases': len(values),
         'weighting': 'equal upstream case weight',
         **{k: mean([r[k] for r in values]) for k in values[0] if k.startswith('mean_')}}
        for (codebase, frame, method), values in sorted(codebases.items())])
    matched = []; case_comps = defaultdict(list); condition_comps = defaultdict(lambda: defaultdict(list)); pareto = defaultdict(Counter)
    for key, methods in by_world.items():
        context = dict(zip(CONTEXT, key)); cg = methods['CG1']
        for baseline, ref in methods.items():
            if baseline == 'CG1': continue
            row = {**context, 'baseline': baseline}
            for label, metric in OUTCOMES.items():
                row[label + '_delta'] = val(cg, metric) - val(ref, metric)
                row[label + '_outcome'] = sign(row[label + '_delta'])
            row['alarm_delta'] = val(cg, 'reference_discordant_alarms') - val(ref, 'reference_discordant_alarms')
            row['native_request_delta'] = val(cg, 'cost_native_requests') - val(ref, 'cost_native_requests')
            row['frame_resource_delta'] = resource(cg) - resource(ref)
            row['pareto'] = ('CG1_dominates' if dominance(cg, ref) else 'baseline_dominates' if dominance(ref, cg)
                             else 'identical' if all(abs(row[k]) <= 1e-12 for k in ('introduction_delta', 'alarm_delta', 'frame_resource_delta'))
                             else 'tradeoff')
            matched.append(row)
            case_comps[(context['case_id'], context['codebase'], context['frame'], baseline)].append(row)
            condition_comps[tuple(context[k] for k in CONDITION) + (baseline,)][context['case_id']].append(row)
            pareto[(context['case_id'], context['codebase'], context['frame'], baseline)][row['pareto']] += 1
    write('MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv', matched)
    case_rows = []
    for (cid, codebase, frame, baseline), values in sorted(case_comps.items()):
        row = {'case_id': cid, 'codebase': codebase, 'frame': frame, 'baseline': baseline, 'matched_worlds': len(values)}
        for label in OUTCOMES:
            delta = mean([v[label + '_delta'] for v in values]); c = Counter(v[label + '_outcome'] for v in values)
            row.update({label + '_mean_delta': delta, label + '_case_mean_outcome': sign(delta),
                        label + '_world_wins': c['win'], label + '_world_ties': c['tie'], label + '_world_losses': c['loss']})
        row.update({k + '_mean': mean([v[k] for v in values]) for k in ('alarm_delta', 'native_request_delta', 'frame_resource_delta')})
        case_rows.append(row)
    write('CASE_COMPARISONS_ALL_THREE_LEVELS.csv', case_rows)
    totals = defaultdict(Counter)
    for row in case_rows:
        for label in OUTCOMES: totals[(row['frame'], row['baseline'], label)][row[label + '_case_mean_outcome']] += 1
    wtl = [{'frame': frame, 'baseline': baseline, 'outcome_level': label, 'case_wins': c['win'],
            'case_ties': c['tie'], 'case_losses': c['loss'], 'distinct_case_count': sum(c.values())}
           for (frame, baseline, label), c in sorted(totals.items())]
    write('WTL_BY_CASE_ALL_THREE_LEVELS.csv', wtl)
    condition_rows = []
    for key, bycase in sorted(condition_comps.items()):
        context = dict(zip((*CONDITION, 'baseline'), key)); out = {**context, 'distinct_cases': len(bycase)}
        for label in OUTCOMES:
            deltas = [mean([r[label + '_delta'] for r in values]) for values in bycase.values()]
            c = Counter(sign(d) for d in deltas)
            out.update({label + '_mean_case_delta': mean(deltas), label + '_case_wins': c['win'],
                        label + '_case_ties': c['tie'], label + '_case_losses': c['loss']})
        condition_rows.append(out)
    write('CONDITIONAL_WTL_ALL_THREE_LEVELS.csv', condition_rows)
    write('PARETO_INTRODUCTION_ALARM_RESOURCE.csv', [
        {'case_id': cid, 'codebase': cb, 'frame': frame, 'baseline': baseline,
         'CG1_dominates_worlds': c['CG1_dominates'], 'baseline_dominates_worlds': c['baseline_dominates'],
         'tradeoff_worlds': c['tradeoff'], 'identical_worlds': c['identical'],
         'criterion': 'maximize detected introductions, minimize discordant alarms and native calls(requests frame)/charged seconds(duration frames)'}
        for (cid, cb, frame, baseline), c in sorted(pareto.items())])
    anchors = [r for r in rows if r['impact_level'] == 'observed_native_edges' and r['judgment_channel'] == 'exact'
               and r['profile_reuse'] == 'exact_state' and r['endpoint_reuse'] == 'none']
    anchor_groups = defaultdict(list)
    for r in anchors: anchor_groups[(r['case_id'], r['codebase'], r['frame'], r['budget_level'], r['method'])].append(r)
    anchor_rows = []
    for (cid, cb, frame, budget_level, method), values in sorted(anchor_groups.items()):
        anchor_rows.append({'case_id': cid, 'codebase': cb, 'frame': frame, 'budget_level': budget_level,
            'method': method, 'recorded_passes': len(values),
            'mean_pair_recall': mean([val(r, 'detected_true_regressions') / val(r, 'reference_regression_opportunities') for r in values]),
            'mean_introduction_recall': mean([val(r, 'detected_fault_introductions') / val(r, 'revealing_fault_introductions') for r in values]),
            'mean_case_once_detection': mean([val(r, 'distinct_case_detected') for r in values]),
            'mean_discordant_alarms': mean([val(r, 'reference_discordant_alarms') for r in values]),
            'mean_native_requests': mean([val(r, 'cost_native_requests') for r in values]),
            'mean_profile_requests': mean([val(r, 'cost_profile_requests') for r in values]),
            'mean_selected_requests': mean([val(r, 'cost_selected_requests') for r in values]),
            'mean_native_requests_per_task': mean([val(r, 'cost_native_requests') / sizes[cid] for r in values]),
            'mean_censored_operations': mean([val(r, 'cost_censored_operations') for r in values])})
    write('PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv', anchor_rows)
    reuse_anchor_groups = defaultdict(list)
    for row in rows:
        if row['frame'] == 'requests' and row['judgment_channel'] == 'exact' and row['impact_level'] == 'observed_native_edges' and row['profile_reuse'] == 'exact_state':
            reuse_anchor_groups[(row['case_id'], row['codebase'], row['budget_level'], row['endpoint_reuse'], row['method'])].append(row)
    reuse_anchors = []
    for (cid, cb, budget, reuse, method), values in sorted(reuse_anchor_groups.items()):
        reuse_anchors.append({'case_id': cid, 'codebase': cb, 'budget_level': budget, 'endpoint_reuse': reuse,
            'method': method, 'recorded_passes': len(values),
            'mean_pair_recall': mean([val(r, 'detected_true_regressions') / val(r, 'reference_regression_opportunities') for r in values]),
            'mean_introduction_recall': mean([val(r, 'detected_fault_introductions') / val(r, 'revealing_fault_introductions') for r in values]),
            'mean_case_once_detection': mean([val(r, 'distinct_case_detected') for r in values]),
            **{'mean_' + key: mean([val(r, key) for r in values]) for key in ('cost_native_requests', 'cost_profile_requests', 'cost_selected_requests', 'cost_raw_endpoint_cache_hits', 'reference_discordant_alarms')}})
    write('REQUESTS_EXACT_INTACT_REUSE_ANCHORS.csv', reuse_anchors)
    # Complete descriptive error-channel and I×H sign tables, not favorable-cell selection.
    interaction_summaries = []
    for name, prefix, groupkeys in (
        ('CURRENT_FEEDBACK_INTERACTION_CONTRASTS.csv', 'current_by_feedback_', ('frame', 'method')),
        ('FIXED_ARM_INTERACTION_CONTRASTS.csv', 'I_by_H_', ('frame',))):
        grouped = defaultdict(list)
        for r in read_csv(PHASE / 'replay_results/analysis' / name): grouped[tuple(r[k] for k in groupkeys)].append(r)
        for key, values in sorted(grouped.items()):
            for metric in ('detected_true_regressions', 'reference_discordant_alarms', 'cost_native_requests'):
                c = Counter(sign(val(r, prefix + metric)) for r in values)
                interaction_summaries.append({'contrast': prefix, **dict(zip(groupkeys, key)), 'metric': metric,
                    'condition_cells': len(values), 'positive': c['win'], 'zero': c['tie'], 'negative': c['loss'],
                    'mean_contrast': mean([val(r, prefix + metric) for r in values]),
                    'scope': 'descriptive repeated condition cells; not independent effect samples or natural checker accuracy'})
    write('INTERACTION_SIGN_COUNTS.csv', interaction_summaries)
    summary = {'status': 'COMPLETE_LIGHTWEIGHT_READ_ONLY_INTERPRETATION', 'trajectory_rows_read': len(rows),
        'matched_worlds': len(by_world), 'matched_CG1_baseline_comparisons': len(matched),
        'distinct_cases': 6, 'codebases': 3, 'outcomes_separated': OUTCOMES,
        'prespecified_anchor': 'intact impact, exact judgment, exact-state profile reuse, no raw endpoint reuse; all three budgets, all frames/cases/methods/passes retained',
        'native_app_model_calls': 0, 'gzip_trajectories_read': False,
        'new_ranking_or_favorable_frame_selected': False,
        'limitations': ['Six source-informed known-fault suites; no independent end-user deployment validation.',
                        'Condition/pass averaging is descriptive; a mean loss is not a loss in every cell.',
                        'Pair recognition, fault-introduction detection and detecting the case at least once are different outcomes.',
                        'Duration regimes use recorded native-test costs plus measured processing, not online deadline trials.',
                        'Exact-state raw reuse concerns known-input fixtures and authored recurrences, not stochastic/new-version cache safety.']}
    (OUT / 'INTERPRETATION_SUMMARY.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__': main()
