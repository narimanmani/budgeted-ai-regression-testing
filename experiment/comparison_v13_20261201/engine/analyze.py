"""Descriptive matched comparisons from generalized trajectory summaries.

Repeated trajectories are conditions/recorded-pass worlds, not independent
faults. Case and codebase tables preserve that distinction; no significance or
population generalization is inferred from the repeated grid.
"""
from collections import Counter, defaultdict
import argparse
import csv
import json
from pathlib import Path


IDENTITY = ('case_id', 'codebase', 'native_pass', 'frame', 'budget_level',
            'impact_level', 'judgment_channel', 'profile_reuse', 'endpoint_reuse',
            'mask_seed', 'ranking_seed', 'episodes', 'fresh_native_bridge')
METRICS = ('reference_regression_opportunities', 'selected_true_regressions',
           'detected_true_regressions', 'missed_reference_regressions',
           'reference_discordant_alarms', 'selected_nonregression_pairs',
           'detected_fault_introductions', 'revealing_fault_introductions',
           'distinct_case_detected', 'selected_pairs', 'cost_native_requests',
           'cost_profile_requests', 'cost_selected_requests',
           'cost_raw_endpoint_cache_hits', 'cost_budget_charged_seconds',
           'cost_total_recorded_warm_component_seconds',
           'cost_total_recorded_cold_component_seconds')


def numeric(row, name):
    value = row.get(name)
    return float(value) if value not in (None, '') else 0.0


def dump_csv(path, rows):
    keys = sorted({key for row in rows for key in row})
    with path.open('x', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader(); writer.writerows(rows)


def ratio(a, b):
    return a / b if b else None


def analyze(metrics_csv, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Choose a fresh analysis directory')
    output.mkdir(parents=True)
    with Path(metrics_csv).open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    by_world = defaultdict(dict); by_case = defaultdict(list)
    for row in rows:
        key = tuple(row[k] for k in IDENTITY)
        if row['method'] in by_world[key]:
            raise ValueError('Duplicate method in matched world')
        by_world[key][row['method']] = row
        by_case[(row['case_id'], row['codebase'], row['frame'], row['method'])].append(row)
    matched = []; case_deltas = defaultdict(list)
    for key, methods in by_world.items():
        if len(methods) != 9 or 'CG1' not in methods:
            raise ValueError('Incomplete nine-method matched world')
        cg = methods['CG1']
        for baseline, reference in methods.items():
            if baseline == 'CG1':
                continue
            delta = numeric(cg, 'detected_true_regressions') - numeric(reference, 'detected_true_regressions')
            row = {**dict(zip(IDENTITY, key)), 'baseline': baseline,
                'detection_delta_CG1_minus_baseline': delta,
                'discordant_alarm_delta_CG1_minus_baseline': numeric(cg, 'reference_discordant_alarms') - numeric(reference, 'reference_discordant_alarms'),
                'native_request_delta_CG1_minus_baseline': numeric(cg, 'cost_native_requests') - numeric(reference, 'cost_native_requests'),
                'distinct_case_detection_delta': numeric(cg, 'distinct_case_detected') - numeric(reference, 'distinct_case_detected'),
                'outcome': 'win' if delta > 0 else 'loss' if delta < 0 else 'tie'}
            matched.append(row)
            case_deltas[(cg['case_id'], cg['codebase'], cg['frame'], baseline)].append(row)
    dump_csv(output / 'MATCHED_COMPARISONS.csv', matched)
    fixed_contrasts = []
    for key, methods in by_world.items():
        row = dict(zip(IDENTITY, key))
        for metric in ('detected_true_regressions', 'reference_discordant_alarms', 'cost_native_requests'):
            row['I_by_H_' + metric] = (numeric(methods['always_combined'], metric)
                - numeric(methods['impact_only'], metric) - numeric(methods['history_only'], metric)
                + numeric(methods['cost_only'], metric))
        row['interpretation'] = 'Finite sequential-policy regime contrast; own acquired histories may differ.'
        fixed_contrasts.append(row)
    dump_csv(output / 'FIXED_ARM_INTERACTION_CONTRASTS.csv', fixed_contrasts)
    channel_keys = tuple(key for key in IDENTITY if key != 'judgment_channel') + ('method',)
    by_channel = defaultdict(dict)
    for row in rows:
        by_channel[tuple(row[key] for key in channel_keys)][row['judgment_channel']] = row
    channel_contrasts = []
    wanted = {'exact', 'noisy_current_exact_feedback', 'noisy_feedback_exact_current', 'noisy_current_and_feedback'}
    for key, channels in by_channel.items():
        if set(channels) != wanted:
            raise ValueError('Current/feedback interaction requires all four registered channels')
        row = dict(zip(channel_keys, key))
        for metric in ('detected_true_regressions', 'reference_discordant_alarms', 'cost_native_requests'):
            row['current_by_feedback_' + metric] = (numeric(channels['noisy_current_and_feedback'], metric)
                - numeric(channels['noisy_current_exact_feedback'], metric)
                - numeric(channels['noisy_feedback_exact_current'], metric) + numeric(channels['exact'], metric))
        row['interpretation'] = 'Controlled current/feedback error-channel regime contrast, not measured natural checker accuracy.'
        channel_contrasts.append(row)
    dump_csv(output / 'CURRENT_FEEDBACK_INTERACTION_CONTRASTS.csv', channel_contrasts)
    cases = []
    for (cid, codebase, frame, method), values in sorted(by_case.items()):
        sums = {metric: sum(numeric(row, metric) for row in values) for metric in METRICS}
        n = len(values)
        row = {'case_id': cid, 'codebase': codebase, 'frame': frame,
               'method': method, 'recorded_condition_worlds': n,
               **{'mean_' + metric: sums[metric] / n for metric in METRICS},
               'opportunity_detection_fraction': ratio(sums['detected_true_regressions'], sums['reference_regression_opportunities']),
               'selection_fraction': ratio(sums['selected_true_regressions'], sums['reference_regression_opportunities']),
               'recognition_given_selection_fraction': ratio(sums['detected_true_regressions'], sums['selected_true_regressions']),
               'discordant_alarm_fraction': ratio(sums['reference_discordant_alarms'], sums['selected_nonregression_pairs']),
               'requests_per_true_detection': ratio(sums['cost_native_requests'], sums['detected_true_regressions'])}
        cases.append(row)
    dump_csv(output / 'CASE_SUMMARY.csv', cases)
    comparisons = []
    for (cid, codebase, frame, baseline), values in sorted(case_deltas.items()):
        mean = sum(row['detection_delta_CG1_minus_baseline'] for row in values) / len(values)
        counts = Counter(row['outcome'] for row in values)
        comparisons.append({'case_id': cid, 'codebase': codebase, 'frame': frame,
            'baseline': baseline, 'matched_worlds': len(values),
            'mean_detection_delta': mean, 'case_mean_outcome': 'win' if mean > 0 else 'loss' if mean < 0 else 'tie',
            'world_wins': counts['win'], 'world_ties': counts['tie'], 'world_losses': counts['loss'],
            'mean_discordant_alarm_delta': sum(row['discordant_alarm_delta_CG1_minus_baseline'] for row in values) / len(values),
            'mean_native_request_delta': sum(row['native_request_delta_CG1_minus_baseline'] for row in values) / len(values)})
    dump_csv(output / 'CASE_COMPARISONS.csv', comparisons)
    codebase_groups = defaultdict(list)
    for row in cases:
        codebase_groups[(row['codebase'], row['frame'], row['method'])].append(row)
    codebases = []
    for (codebase, frame, method), values in sorted(codebase_groups.items()):
        keys = [key for key in values[0] if key.startswith('mean_')]
        codebases.append({'codebase': codebase, 'frame': frame, 'method': method,
            'distinct_cases': len(values), 'weighting': 'equal_weight_per_upstream_case',
            **{'case_average_' + key: sum(row[key] for row in values) / len(values) for key in keys}})
    dump_csv(output / 'CODEBASE_SUMMARY.csv', codebases)
    by_baseline = defaultdict(Counter)
    for row in comparisons:
        by_baseline[(row['frame'], row['baseline'])][row['case_mean_outcome']] += 1
    wtl = [{'frame': frame, 'baseline': baseline, 'case_wins': c['win'],
            'case_ties': c['tie'], 'case_losses': c['loss'], 'distinct_case_count': sum(c.values())}
           for (frame, baseline), c in sorted(by_baseline.items())]
    dump_csv(output / 'WINS_TIES_LOSSES_BY_CASE.csv', wtl)
    summary = {'status': 'COMPLETE_DESCRIPTIVE_GENERALIZED_COMPARISON_ANALYSIS',
        'distinct_cases': sorted({row['case_id'] for row in rows}),
        'codebases': sorted({row['codebase'] for row in rows}),
        'trajectories': len(rows), 'matched_worlds': len(by_world),
        'matched_CG1_baseline_comparisons': len(matched),
        'fixed_arm_interaction_cells': len(fixed_contrasts),
        'current_feedback_interaction_cells': len(channel_contrasts),
        'independent_fault_count_not_trajectory_count': len({row['case_id'] for row in rows}),
        'population_significance_claimed': False,
        'cost_ratios_with_zero_detections': 'null; consumed cost still retained',
        'interpretation': 'Authored conditions and recorded native pass worlds are repeated observations. Case means and equal-case codebase summaries are descriptive; six cases in three codebases do not establish natural prevalence or external guidance validity.'}
    (output / 'ANALYSIS_SUMMARY.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--metrics', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(analyze(args.metrics, args.output), indent=2))
