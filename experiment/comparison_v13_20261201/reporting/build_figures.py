"""Build the v13 scientific figures from saved metric data only.

No application imports or native/model calls. Use a new output directory.
The CSV tables retain denominators and repeated-pass ranges; no population
confidence interval or independent-fault count is inferred from repeat cells.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from pathlib import Path
import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import statistics
import sys
import textwrap

ROOT = Path(__file__).resolve().parent.parent
METHOD_NAMES = {
    'seeded_random': 'Random', 'cost_only': 'Cost', 'impact_only': 'Impact',
    'history_only': 'History (profiled)', 'always_combined': 'Impact + history',
    'CG1': 'CG1', 'budgeted_retest_all': 'Retest',
    'profile_free_history': 'History (profile-free)', 'recent_failure': 'Recent failure'}
METHOD_SHORT = {
    'seeded_random': 'Rand', 'cost_only': 'Cost', 'impact_only': 'Impact',
    'history_only': 'H-paid', 'always_combined': 'I+H', 'CG1': 'CG1',
    'budgeted_retest_all': 'Retest', 'profile_free_history': 'H-free',
    'recent_failure': 'Recent'}
CASE_NAMES = {
    'VANNA_TEXT_MEMORY_DISCRIMINATION': 'Vanna memory',
    'VANNA_HISTORY_OPTIONAL_FIGURE': 'Vanna history',
    'VANNA_REDRAW_CHART_INSTRUCTIONS': 'Vanna redraw',
    'HAYSTACK_JOINED_DEFAULT': 'Haystack joined default',
    'HAYSTACK_AGENT_OPTIONAL_PROMPT': 'Haystack optional prompt',
    'RASA_SQL_TRACKER_EVENT_ORDER': 'Rasa tracker order'}
CHANNEL_NAMES = {'exact': 'Exact',
    'noisy_current_exact_feedback': 'Current error only',
    'noisy_feedback_exact_current': 'Feedback error only',
    'noisy_current_and_feedback': 'Current + feedback error'}
PALETTE = ['#0072B2', '#E69F00', '#009E73', '#CC79A7', '#D55E00',
           '#222222', '#56B4E9', '#6B6B6B', '#7A5AA6']
IDENTITY = ('case_id', 'native_pass', 'frame', 'budget_level', 'impact_level',
    'profile_reuse', 'endpoint_reuse', 'judgment_channel', 'mask_seed',
    'ranking_seed', 'method')
PLT = None


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def num(row, name):
    value = row.get(name)
    number = float(value) if value not in ('', None) else 0.0
    require(math.isfinite(number), 'Nonfinite metric: ' + name)
    return number


def ratio(a, b):
    return a / b if b else None


def mean(values):
    values = [v for v in values if v is not None]
    return statistics.fmean(values) if values else None


def signed(value, digits):
    # Avoid display-only negative zero after equal-case cancellation.
    value = 0.0 if abs(value) < .5 * 10 ** (-digits) else value
    return format(value, '+.' + str(digits) + 'f')


def matches(row, filters):
    return all(str(row.get(key)) == str(value) for key, value in filters.items())


def write_csv(path, rows):
    require(bool(rows), 'Refusing an empty scientific table: ' + str(path))
    keys = list(rows[0])
    keys += sorted({key for row in rows for key in row} - set(keys))
    with Path(path).open('x', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def dump(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(value, indent=2, sort_keys=True) + '\n')


def validate_metrics(rows, protocol):
    r = protocol['replay']
    case_ids = list(protocol['case_task_counts'])
    axes = [case_ids, [0, 1, 2], r['frames'], range(len(r['request_budget_multipliers'])),
        r['impact_levels'], r['profile_reuse'], r['endpoint_reuse'],
        r['judgment_channels'], r['mask_seeds'], r['ranking_seeds'], r['methods']]
    wanted = {tuple(str(v) for v in values) for values in product(*axes)}
    seen = set()
    reference_denominators = {}
    case_codebases = defaultdict(set)
    for row in rows:
        key = tuple(row[name] for name in IDENTITY)
        require(key not in seen, 'Duplicate metric identity: ' + str(key))
        seen.add(key)
        require(row.get('fresh_native_bridge', 'False').lower() == 'false',
                'Fresh trajectories must not be mixed into the factorial metric CSV')
        require(int(row['episodes']) == r['episodes'], 'Episode count differs from frozen protocol')
        a, s, d = (num(row, field) for field in ('reference_regression_opportunities',
                     'selected_true_regressions', 'detected_true_regressions'))
        case_codebases[row['case_id']].add(row['codebase'])
        require(0 <= d <= s <= a and a > 0, 'Detection/selection denominator inconsistency')
        require(math.isclose(num(row, 'missed_reference_regressions'), a - d),
                'Missed reference opportunities disagree with recorded detections')
        intro, revealed = (num(row, field) for field in ('detected_fault_introductions', 'revealing_fault_introductions'))
        require(0 <= intro <= revealed <= r['episodes'] / 2,
                'Fault-introduction count inconsistency')
        require(revealed > 0, 'A frozen fault case has no revealing introductions')
        source_world = (row['case_id'], row['native_pass'])
        denominator = (a, revealed)
        require(reference_denominators.setdefault(source_world, denominator) == denominator,
                'The reference denominator changes across methods or conditions in the same source world')
        alarms, nonreg = num(row, 'reference_discordant_alarms'), num(row, 'selected_nonregression_pairs')
        require(0 <= alarms <= nonreg, 'Discordant-alarm denominator inconsistency')
        require(math.isclose(s + nonreg, num(row, 'selected_pairs')), 'Selected pair categories do not add to selected pairs')
        require(intro <= d and num(row, 'distinct_case_detected') == int(d > 0), 'Case/introduction detection disagrees with true pair detections')
        if row['judgment_channel'] == 'exact':
            require(alarms == 0, 'Exact contract judgments cannot produce a reference-discordant alarm')
        native = num(row, 'cost_native_requests')
        require(math.isclose(native, num(row, 'cost_profile_requests') + num(row, 'cost_selected_requests')),
                'Physical profile/selected task counts do not add to native task count')
        require(num(row, 'cost_selected_requests') + num(row, 'cost_raw_endpoint_cache_hits') >= 2 * num(row, 'selected_pairs'),
                'Completed pairs exceed fresh or cached endpoint observations')
        if row['frame'] == 'requests':
            expected = r['request_budget_multipliers'][int(row['budget_level'])] * protocol['case_task_counts'][row['case_id']]
            require(math.isclose(num(row, 'budget'), expected), 'Request budget differs from prospective formula')
            require(native <= expected, 'Request allowance exceeded')
    require(seen == wanted, 'Missing/extra factorial cells: wanted %d, saw %d, missing %d, extra %d' %
            (len(wanted), len(seen), len(wanted - seen), len(seen - wanted)))
    require(all(len(codes) == 1 for codes in case_codebases.values()), 'A case changes codebase identity across cells')
    return {'rows': len(rows), 'distinct_cases': len(case_ids),
        'methods': len(r['methods']), 'recorded_native_passes': 3,
        'complete_factorial_identity_coverage': True,
        'count_and_denominator_consistency': True}


def case_aggregates(rows, dimensions, protocol):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row[key] for key in dimensions)].append(row)
    output = []
    for key, values in sorted(grouped.items()):
        passes = sorted(int(v['native_pass']) for v in values)
        require(passes == [0, 1, 2], 'An anchor cell must contain all three recorded-pass worlds')
        ratios = [num(v, 'detected_fault_introductions') / num(v, 'revealing_fault_introductions') for v in values]
        pair_ratios = [num(v, 'detected_true_regressions') / num(v, 'reference_regression_opportunities') for v in values]
        row = {**dict(zip(dimensions, key)), 'codebase': values[0]['codebase'],
            'repeated_pass_count': 3, 'mean_introduction_detection_fraction': mean(ratios),
            'minimum_introduction_detection_fraction': min(ratios),
            'maximum_introduction_detection_fraction': max(ratios),
            'mean_pair_detection_fraction': mean(pair_ratios),
            'minimum_pair_detection_fraction': min(pair_ratios),
            'maximum_pair_detection_fraction': max(pair_ratios),
            'mean_missed_fault_introductions': mean(num(v, 'revealing_fault_introductions') - num(v, 'detected_fault_introductions') for v in values),
            'summed_detected_fault_introductions': sum(num(v, 'detected_fault_introductions') for v in values),
            'summed_revealing_fault_introductions': sum(num(v, 'revealing_fault_introductions') for v in values),
            'mean_distinct_case_detected': mean(num(v, 'distinct_case_detected') for v in values),
            'mean_reference_regression_opportunities': mean(num(v, 'reference_regression_opportunities') for v in values),
            'mean_selected_true_regressions': mean(num(v, 'selected_true_regressions') for v in values),
            'mean_detected_true_regressions': mean(num(v, 'detected_true_regressions') for v in values),
            'mean_reference_discordant_alarms': mean(num(v, 'reference_discordant_alarms') for v in values),
            'mean_selected_nonregression_pairs': mean(num(v, 'selected_nonregression_pairs') for v in values),
            'discordant_alarm_fraction_among_selected_nonregressions': ratio(sum(num(v, 'reference_discordant_alarms') for v in values), sum(num(v, 'selected_nonregression_pairs') for v in values)),
            'mean_native_requests': mean(num(v, 'cost_native_requests') for v in values),
            'mean_profile_requests': mean(num(v, 'cost_profile_requests') for v in values),
            'mean_selected_requests': mean(num(v, 'cost_selected_requests') for v in values),
            'mean_raw_cache_hits': mean(num(v, 'cost_raw_endpoint_cache_hits') for v in values),
            'mean_censored_operations': mean(num(v, 'cost_censored_operations') for v in values),
            'mean_recorded_warm_seconds': mean(num(v, 'cost_total_recorded_warm_component_seconds') for v in values),
            'mean_recorded_cold_seconds': mean(num(v, 'cost_total_recorded_cold_component_seconds') for v in values)}
        n = protocol['case_task_counts'][row['case_id']]
        row['task_catalog_size'] = n
        for name in ('native_requests', 'profile_requests', 'selected_requests', 'raw_cache_hits'):
            row['mean_' + name + '_per_task'] = row['mean_' + name] / n
        output.append(row)
    return output


def equal_case_aggregates(rows, dimensions, values):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row[key] for key in dimensions)].append(row)
    output = []
    for key, cases in sorted(grouped.items()):
        require(len(cases) == len({r['case_id'] for r in cases}), 'Case weights would be duplicated')
        output.append({**dict(zip(dimensions, key)), 'distinct_cases': len(cases),
            'weighting': 'equal_weight_per_case_after_averaging_three_recorded_passes',
            **{name: mean(row[name] for row in cases) for name in values}})
    return output


def tex(value):
    mapping = {'\\': r'\textbackslash{}', '_': r'\_', '%': r'\%', '&': r'\&',
        '#': r'\#', '{': r'\{', '}': r'\}', '$': r'\$', '^': r'\textasciicircum{}', '~': r'\textasciitilde{}'}
    return ''.join(mapping.get(c, c) for c in str(value))


def rgb_mix(a, b, t):
    return tuple(round(x + (y - x) * max(0, min(1, t))) for x, y in zip(a, b))


def cell_rgb(value, low, high, diverging=False):
    if diverging:
        bound = max(abs(low), abs(high), 1e-12)
        return rgb_mix((255, 255, 255), (178, 53, 63) if value >= 0 else (37, 103, 155), abs(value) / bound)
    return rgb_mix((247, 251, 255), (32, 83, 130), (value - low) / max(high - low, 1e-12))


def save_plot(fig, output, stem, caption):
    fig.savefig(output / (stem + '.png'), dpi=200, bbox_inches='tight')
    fig.savefig(output / (stem + '.svg'), bbox_inches='tight')
    PLT.close(fig)
    (output / (stem + '.caption.txt')).write_text(caption + '\n', encoding='utf-8')


def caption_text(fig, caption):
    return textwrap.fill(caption, width=max(65, int(fig.get_figwidth() * 14)))


def wrap_tikz(output, stem, body, caption):
    text = '% ' + caption.replace('\n', ' ') + '\n' + body + '\n'
    (output / (stem + '.tex')).write_text(text, encoding='utf-8')
    wrapper = ('\\documentclass[tikz,border=4pt]{standalone}\n\\usepackage{tikz}\n'
        '\\usepackage[T1]{fontenc}\n'
        '\\begin{document}\n\\input{' + stem + '.tex}\n\\end{document}\n')
    (output / (stem + '-standalone.tex')).write_text(wrapper, encoding='utf-8')


def heatmaps(output, stem, matrices, panel_titles, row_labels, column_labels,
             low, high, title, caption, fmt, diverging=False):
    count = len(matrices)
    if PLT:
        import numpy as np
        fig, axes = PLT.subplots(1, count, figsize=(5.2 * count + 1.3, 4.8), squeeze=False, sharey=True)
        for idx, (matrix, panel) in enumerate(zip(matrices, panel_titles)):
            ax = axes[0, idx]
            image = ax.imshow(np.asarray(matrix, dtype=float), vmin=low, vmax=high,
                cmap='RdBu_r' if diverging else 'Blues', aspect='auto')
            ax.set_title(panel)
            ax.set_xticks(range(len(column_labels)), column_labels, rotation=45, ha='right')
            ax.set_yticks(range(len(row_labels)), row_labels)
            ax.tick_params(axis='both', labelsize=8)
            for y, row in enumerate(matrix):
                for x, value in enumerate(row):
                    scale = abs(value) / max(abs(low), abs(high), 1e-12) if diverging else (value - low) / max(high - low, 1e-12)
                    ax.text(x, y, fmt(value), ha='center', va='center', fontsize=7,
                        color='white' if scale > .65 else 'black')
        fig.suptitle(title, fontsize=12)
        fig.subplots_adjust(top=.84, bottom=.25, left=.15, right=.85, wspace=.18)
        colorbar_axis = fig.add_axes([.90, .28, .018, .52])
        colorbar = fig.colorbar(image, cax=colorbar_axis)
        ticks = [low, (low + high) / 2, high]
        colorbar.set_ticks(ticks)
        colorbar.set_ticklabels([fmt(value) for value in ticks])
        colorbar.ax.tick_params(labelsize=8)
        fig.text(.01, .01, caption_text(fig, caption), fontsize=8)
        save_plot(fig, output, stem, caption)
    nx, ny = len(column_labels), len(row_labels)
    lines = [r'\begin{tikzpicture}[x=.65cm,y=.6cm,font=\scriptsize]']
    lines.append(r'\node[anchor=west,font=\small] at (-3,2.5) {' + tex(title) + '};')
    for panel, (matrix, label) in enumerate(zip(matrices, panel_titles)):
        offset = panel * (nx + 1.4)
        lines.append(r'\begin{scope}[shift={(' + str(offset) + ',0)}]')
        lines.append(r'\node[anchor=south,align=center,text width=' + str(round(.65 * nx, 3)) +
            r'cm,font=\scriptsize] at (' + str(nx / 2) + ',.35) {' + tex(label) + '};')
        for y, row in enumerate(matrix):
            for x, value in enumerate(row):
                color = cell_rgb(value, low, high, diverging)
                name = f'v{panel}r{y}c{x}'
                lines.append(r'\definecolor{' + name + '}{RGB}{' + ','.join(map(str, color)) + '}')
                lines.append(r'\filldraw[fill=' + name + r',draw=white,line width=.2pt] (' + str(x) + ',' + str(-y) + ') rectangle (' + str(x + 1) + ',' + str(-y - 1) + ');')
                brightness = sum(color) / 3
                ink = 'white' if brightness < 130 else 'black'
                lines.append(r'\node[text=' + ink + r',font=\tiny,inner sep=0pt] at (' + str(x + .5) + ',' + str(-y - .5) + ') {' + tex(fmt(value)) + '};')
            if panel == 0:
                lines.append(r'\node[anchor=east] at (-.15,' + str(-y - .5) + ') {' + tex(row_labels[y]) + '};')
        for x, value in enumerate(column_labels):
            lines.append(r'\node[rotate=45,anchor=north east] at (' + str(x + .5) + ',' + str(-ny - .2) + ') {' + tex(value) + '};')
        lines.append(r'\end{scope}')
    legend_x = count * (nx + 1.4) - .2
    for i in range(40):
        value = low + (high - low) * i / 39
        name = 'legend' + str(i)
        color = cell_rgb(value, low, high, diverging)
        lines.append(r'\definecolor{' + name + '}{RGB}{' + ','.join(map(str, color)) + '}')
        y = -ny + ny * i / 40
        lines.append(r'\fill[' + name + '] (' + str(legend_x) + ',' + str(y) + ') rectangle (' + str(legend_x + .3) + ',' + str(y + ny / 40 + .01) + ');')
    for value, y in ((low, -ny), ((low + high) / 2, -ny / 2), (high, 0)):
        lines.append(r'\node[anchor=west,font=\tiny] at (' + str(legend_x + .4) + ',' + str(y) + ') {' + tex(fmt(value)) + '};')
    lines.append(r'\node[anchor=north west,text width=16cm,font=\tiny] at (-3,' + str(-ny - 2.8) + ') {' + tex(caption) + '};')
    lines.append(r'\end{tikzpicture}')
    wrap_tikz(output, stem, '\n'.join(lines), caption)


def matrix(table, rows, columns, value, fixed=None, row_key='case_id', column_key='method'):
    selected = [r for r in table if not fixed or matches(r, fixed)]
    lookup = {(r[row_key], r[column_key]): r[value] for r in selected}
    require(len(lookup) == len(selected) == len(rows) * len(columns), 'Missing/duplicate visual matrix cells')
    return [[lookup[(row, column)] for column in columns] for row in rows]


def primary(output, rows, protocol, plan):
    methods = protocol['replay']['methods']; cases = list(protocol['case_task_counts'])
    selected = [r for r in rows if matches(r, plan['filters'])]
    write_csv(output / 'primary_detection_by_case_raw.csv', selected)
    table = case_aggregates(selected, ('case_id', 'method', 'budget_level'), protocol)
    write_csv(output / 'primary_detection_by_case.csv', table)
    titles = ['%g of full paired suite' % v for v in protocol['replay']['duration_budget_fractions']]
    scope = ('All six faults and nine methods; cells are means across three repeated recorded-pass worlds. '
        'Request allowances include paid profiling, with exact-state profile reuse, no raw endpoint reuse, '
        'observed intact impact evidence and exact judgments. ')
    caption = (scope + 'The denominator is revealing fault introductions, not independent faults. '
        'No population confidence interval is shown.')
    matrices = [matrix(table, cases, methods, 'mean_introduction_detection_fraction', {'budget_level': str(level)}) for level in range(3)]
    heatmaps(output, 'primary_detection_by_case', matrices, titles,
        [CASE_NAMES.get(c, c) for c in cases], [METHOD_SHORT[m] for m in methods], 0, 1,
        'Fault-introduction detection', caption, lambda v: '%g%%' % round(100 * v, 1))
    missed = [matrix(table, cases, methods, 'mean_missed_fault_introductions', {'budget_level': str(level)}) for level in range(3)]
    heatmaps(output, 'primary_missed_introductions', missed, titles,
        [CASE_NAMES.get(c, c) for c in cases], [METHOD_SHORT[m] for m in methods],
        0, protocol['replay']['episodes'] / 2, 'Missed revealing fault introductions', caption,
        lambda v: '%g' % round(v, 2))
    pair = [matrix(table, cases, methods, 'mean_pair_detection_fraction', {'budget_level': str(level)}) for level in range(3)]
    heatmaps(output, 'primary_pair_detection_by_case', pair, titles,
        [CASE_NAMES.get(c, c) for c in cases], [METHOD_SHORT[m] for m in methods], 0, 1,
        'Reference-regression pair recognition', scope +
        'The denominator is all reference-regression pair opportunities, including repeated tasks and introductions. '
        'These opportunities are not independent faults. Companion outcome view added after collection; anchor filters are unchanged.',
        lambda v: '%g%%' % round(100 * v, 1))
    case_once = [matrix(table, cases, methods, 'mean_distinct_case_detected', {'budget_level': str(level)}) for level in range(3)]
    heatmaps(output, 'primary_case_once_detection', case_once, titles,
        [CASE_NAMES.get(c, c) for c in cases], [METHOD_SHORT[m] for m in methods], 0, 1,
        'Detected the known fault at least once', scope +
        'Each trajectory contributes one binary case-detection indicator; the plotted mean is over three repeated pass worlds. '
        'There are six distinct faults, not 18 independent faults. Companion outcome view added after collection; anchor filters are unchanged.',
        lambda v: '%g%%' % round(100 * v, 1))
    return {'selected_metric_rows': len(selected), 'case_method_budget_cells': len(table),
        'outcome_granularities': ['pair', 'fault_introduction', 'case_at_least_once'],
        'postcollection_companion_views_same_primary_anchor': ['pair', 'case_at_least_once']}


def channels(output, rows, protocol, plan):
    methods = protocol['replay']['methods']; names = protocol['replay']['judgment_channels']
    selected = [r for r in rows if matches(r, plan['filters'])]
    write_csv(output / 'current_feedback_channels_raw.csv', selected)
    table = case_aggregates(selected, ('case_id', 'method', 'judgment_channel'), protocol)
    reference = {(r['case_id'], r['method']): r for r in table if r['judgment_channel'] == 'exact'}
    for row in table:
        exact = reference[(row['case_id'], row['method'])]
        row['introduction_detection_delta_pp_from_exact'] = 100 * (row['mean_introduction_detection_fraction'] - exact['mean_introduction_detection_fraction'])
        row['discordant_alarm_delta_from_exact'] = row['mean_reference_discordant_alarms'] - exact['mean_reference_discordant_alarms']
    write_csv(output / 'current_feedback_channels_by_case.csv', table)
    summary = equal_case_aggregates(table, ('method', 'judgment_channel'),
        ('introduction_detection_delta_pp_from_exact', 'discordant_alarm_delta_from_exact',
         'mean_introduction_detection_fraction', 'mean_reference_discordant_alarms'))
    require(all(r['distinct_cases'] == len(protocol['case_task_counts']) for r in summary), 'An error-channel average omits a case')
    write_csv(output / 'current_feedback_channels_case_weighted.csv', summary)
    detection = matrix(summary, names, methods, 'introduction_detection_delta_pp_from_exact', row_key='judgment_channel')
    alarms = matrix(summary, names, methods, 'discordant_alarm_delta_from_exact', row_key='judgment_channel')
    caption = ('Matched differences from exact judgments, first averaged across three recorded passes within each fault, '
        'then equally across all six faults. Alarm counts depend on the nonregression pairs selected; denominators remain in the CSV. '
        'Errors are controlled endpoint masks, not measured natural checker accuracy.')
    for stem, data, title, formatter in (
            ('current_feedback_detection_delta', detection, 'Change in introduction detection (percentage points)', lambda v: signed(v, 1)),
            ('current_feedback_alarm_delta', alarms, 'Change in discordant alarms per trajectory', lambda v: signed(v, 2))):
        bound = max(1.0, max(abs(v) for row in data for v in row))
        heatmaps(output, stem, [data], ['All six faults, equal case weights'],
            [CHANNEL_NAMES[c] for c in names], [METHOD_SHORT[m] for m in methods],
            -bound, bound, title, caption, formatter, True)
    return {'selected_metric_rows': len(selected), 'case_method_channel_cells': len(table)}


def reuse_bars(output, summary, conditions, methods, caption):
    lookup = {(r['profile_reuse'], r['endpoint_reuse'], r['method']): r for r in summary}
    if PLT:
        import numpy as np
        fig, axes = PLT.subplots(2, 2, figsize=(14, 9), sharey=True)
        for ax, (profile, endpoint) in zip(axes.flat, conditions):
            vals = [lookup[(profile, endpoint, m)] for m in methods]
            a = [r['mean_profile_requests_per_task'] for r in vals]
            b = [r['mean_selected_requests_per_task'] for r in vals]
            c = [r['mean_raw_cache_hits_per_task'] for r in vals]
            x = np.arange(len(methods))
            ax.bar(x, a, color='#757575', label='Profile task calls')
            ax.bar(x, b, bottom=a, color='#009E73', label='Selected task calls')
            ax.plot(x, c, marker='D', linestyle='none', color='black', markerfacecolor='white', label='Raw cache hits (not calls)')
            ax.set_title('Profile reuse: %s; raw reuse: %s' % (profile, endpoint))
            ax.set_xticks(x, [METHOD_SHORT[m] for m in methods], rotation=40, ha='right')
            ax.set_ylim(0, 26); ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
            ax.set_ylabel('Count divided by task-catalog size')
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='upper center', ncol=3, bbox_to_anchor=(.5, .96))
        fig.suptitle('Charged task calls and raw reuse at the full paired-suite allowance', y=.995)
        fig.text(.01, .01, caption_text(fig, caption), fontsize=8)
        fig.tight_layout(rect=(0, .055, 1, .92))
        save_plot(fig, output, 'reuse_cost_tradeoffs', caption)
    lines = [r'\begin{tikzpicture}[x=.48cm,y=.45cm,font=\scriptsize]',
        r'\definecolor{profilegray}{RGB}{117,117,117}', r'\definecolor{selectedteal}{RGB}{0,158,115}']
    lines += [r'\fill[profilegray] (0,8.3) rectangle (.6,8.6);',
        r'\node[anchor=west] at (.8,8.45) {Profile calls};',
        r'\fill[selectedteal] (6.2,8.3) rectangle (6.8,8.6);',
        r'\node[anchor=west] at (7,8.45) {Selected calls};',
        r'\draw[fill=white] (13,8.6) -- (13.15,8.45) -- (13,8.3) -- (12.85,8.45) -- cycle;',
        r'\node[anchor=west] at (13.4,8.45) {Raw cache hits (not calls)};']
    for panel, (profile, endpoint) in enumerate(conditions):
        xoff, yoff = (panel % 2) * 12, -(panel // 2) * 10.5
        lines.append(r'\begin{scope}[shift={(' + str(xoff) + ',' + str(yoff) + ')}]')
        lines.append(r'\node at (4.5,7.3) {' + tex('Profile: %s; raw: %s' % (profile, endpoint)) + '};')
        for tick in (0, 6, 12, 18, 24):
            y = tick / 4
            lines.append(r'\draw[gray!25] (0,' + str(y) + ') -- (9,' + str(y) + ');')
            lines.append(r'\node[anchor=east,font=\tiny] at (-.15,' + str(y) + ') {' + str(tick) + '};')
        lines.append(r'\draw (0,0) -- (9.3,0);')
        lines.append(r'\node[rotate=90,font=\tiny] at (-1.5,3) {Count / task-catalog size};')
        for i, method in enumerate(methods):
            row = lookup[(profile, endpoint, method)]
            a = row['mean_profile_requests_per_task'] / 4
            b = row['mean_selected_requests_per_task'] / 4
            c = row['mean_raw_cache_hits_per_task'] / 4
            lines.append(r'\fill[profilegray] (' + str(i + .16) + ',0) rectangle (' + str(i + .84) + ',' + str(a) + ');')
            lines.append(r'\fill[selectedteal] (' + str(i + .16) + ',' + str(a) + ') rectangle (' + str(i + .84) + ',' + str(a + b) + ');')
            x = i + .5
            lines.append(r'\draw[fill=white] (' + str(x) + ',' + str(c + .12) + ') -- (' + str(x + .12) + ',' + str(c) + ') -- (' + str(x) + ',' + str(c - .12) + ') -- (' + str(x - .12) + ',' + str(c) + ') -- cycle;')
            lines.append(r'\node[rotate=40,anchor=north east] at (' + str(x) + ',-.3) {' + tex(METHOD_SHORT[method]) + '};')
        lines.append(r'\end{scope}')
    lines += [r'\node[anchor=west,text width=12cm,font=\tiny] at (-.5,-14) {' + tex(caption) + '};', r'\end{tikzpicture}']
    wrap_tikz(output, 'reuse_cost_tradeoffs', '\n'.join(lines), caption)


def reuse(output, rows, protocol, plan):
    selected = [r for r in rows if matches(r, plan['filters'])]
    write_csv(output / 'reuse_cost_tradeoffs_raw.csv', selected)
    table = case_aggregates(selected, ('case_id', 'method', 'profile_reuse', 'endpoint_reuse'), protocol)
    write_csv(output / 'reuse_cost_tradeoffs_by_case.csv', table)
    summary = equal_case_aggregates(table, ('method', 'profile_reuse', 'endpoint_reuse'),
        ('mean_profile_requests_per_task', 'mean_selected_requests_per_task', 'mean_raw_cache_hits_per_task',
         'mean_native_requests_per_task', 'mean_introduction_detection_fraction'))
    require(all(r['distinct_cases'] == len(protocol['case_task_counts']) for r in summary), 'A reuse average omits a case')
    write_csv(output / 'reuse_cost_tradeoffs_case_weighted.csv', summary)
    conditions = list(product(protocol['replay']['profile_reuse'], protocol['replay']['endpoint_reuse']))
    caption = ('Profile and selected calls are charged native task invocations in recorded replay, divided by each fault\'s catalog size, '
        'then averaged equally across faults. Replays reuse recorded observations; these are not additional actual executions. '
        'Diamonds are raw cache hits and are not added to invocation charges. '
        'Reuse assumes a repeated logical fixture; it is not evidence of stochastic cache safety.')
    reuse_bars(output, summary, conditions, protocol['replay']['methods'], caption)
    return {'selected_metric_rows': len(selected), 'case_method_reuse_cells': len(table)}


def tikz_marker(x, y, index):
    """Small distinct paths, using no optional TikZ libraries or math fonts."""
    color = 'method' + str(index)
    points = {
        2: '(0,2) -- (1.8,-1.5) -- (-1.8,-1.5)',
        3: '(0,2) -- (2,0) -- (0,-2) -- (-2,0)',
        4: '(0,-2) -- (1.8,1.5) -- (-1.8,1.5)',
        7: '(-2,0) -- (1.5,1.8) -- (1.5,-1.8)',
        8: '(2,0) -- (-1.5,1.8) -- (-1.5,-1.8)'}
    lines = [r'\begin{scope}[shift={(' + str(x) + ',' + str(y) + ')},x=1pt,y=1pt]']
    if index == 0:
        lines.append(r'\fill[' + color + '] (0,0) circle (1.8pt);')
    elif index == 1:
        lines.append(r'\fill[' + color + '] (-1.6,-1.6) rectangle (1.6,1.6);')
    elif index in (5, 6):
        path = '(-2,0) -- (2,0) (0,-2) -- (0,2)' if index == 5 else '(-1.6,-1.6) -- (1.6,1.6) (-1.6,1.6) -- (1.6,-1.6)'
        lines.append(r'\draw[' + color + ',line width=.7pt] ' + path + ';')
    else:
        lines.append(r'\fill[' + color + '] ' + points[index] + ' -- cycle;')
    return lines + [r'\end{scope}']


def duration(output, rows, protocol, plan):
    methods = protocol['replay']['methods']
    selected = [r for r in rows if matches(r, plan['filters']) and r['frame'] in ('duration_warm', 'duration_cold')]
    write_csv(output / 'duration_scope_sensitivity_raw.csv', selected)
    table = case_aggregates(selected, ('case_id', 'method', 'frame', 'budget_level'), protocol)
    write_csv(output / 'duration_scope_sensitivity_by_case.csv', table)
    summary = equal_case_aggregates(table, ('method', 'frame', 'budget_level'),
        ('mean_introduction_detection_fraction', 'mean_censored_operations'))
    require(all(r['distinct_cases'] == len(protocol['case_task_counts']) for r in summary), 'A duration average omits a case')
    write_csv(output / 'duration_scope_sensitivity_case_weighted.csv', summary)
    fractions = protocol['replay']['duration_budget_fractions']; frames = ['duration_warm', 'duration_cold']
    labels = ['Pre-imported native-test model', 'Import-sensitive model']
    lookup = {(r['frame'], r['method'], r['budget_level']): r for r in summary}
    caption = ('All six faults, with equal case weights after averaging three recorded-pass worlds. '
        'Warm/cold are recorded-cost deadline models, not observed online application deadlines. '
        'Cold adds measured production imports/bootstrap; OS/container lifecycle is reported separately.')
    if PLT:
        fig, axes = PLT.subplots(1, 2, figsize=(13, 5), sharey=True)
        for ax, frame, title in zip(axes, frames, labels):
            for i, method in enumerate(methods):
                y = [lookup[(frame, method, str(level))]['mean_introduction_detection_fraction'] for level in range(3)]
                ax.plot(fractions, y, marker=['o', 's', '^', 'D', 'v', 'P', 'X', '<', '>'][i],
                    color=PALETTE[i], label=METHOD_NAMES[method], linewidth=1.3)
            ax.set_title(title); ax.set_xticks(fractions); ax.set_ylim(-.02, 1.02)
            ax.set_xlabel('Fraction of full paired-suite recorded cost'); ax.grid(alpha=.2)
        axes[0].set_ylabel('Fault-introduction detection fraction')
        fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=5, bbox_to_anchor=(.5, .09), fontsize=8)
        fig.text(.01, .01, caption_text(fig, caption), fontsize=8)
        fig.tight_layout(rect=(0, .24, 1, .96))
        save_plot(fig, output, 'duration_scope_sensitivity', caption)
    lines = [r'\begin{tikzpicture}[x=.58cm,y=.52cm,font=\scriptsize]']
    for i, color in enumerate(PALETTE):
        lines.append(r'\definecolor{method' + str(i) + '}{HTML}{' + color.lstrip('#') + '}')
    for j, (frame, title) in enumerate(zip(frames, labels)):
        lines.append(r'\begin{scope}[shift={(' + str(11 * j) + ',0)}]')
        lines.append(r'\node at (4,6.8) {' + tex(title) + '};')
        for tick in (0, .25, .5, .75, 1):
            lines.append(r'\draw[gray!25] (0,' + str(6 * tick) + ') -- (8,' + str(6 * tick) + ');')
            lines.append(r'\node[anchor=east,font=\tiny] at (-.2,' + str(6 * tick) + ') {' + str(round(100 * tick)) + r'\%};')
        for level, fraction in enumerate(fractions):
            lines.append(r'\node at (' + str(4 * level) + ',-.45) {' + str(fraction) + '};')
        lines.append(r'\draw (0,0) -- (8,0);')
        lines.append(r'\node[font=\tiny] at (4,-1) {Fraction of full paired-suite recorded cost};')
        lines.append(r'\node[rotate=90,font=\tiny] at (-1.8,3) {Fault-introduction detection};')
        for i, method in enumerate(methods):
            coordinates = [(4 * level, 6 * lookup[(frame, method, str(level))]['mean_introduction_detection_fraction']) for level in range(3)]
            lines.append(r'\draw[method' + str(i) + ',line width=.7pt] ' + ' -- '.join('(%g,%g)' % xy for xy in coordinates) + ';')
            for x, y in coordinates:
                lines += tikz_marker(x, y, i)
        lines.append(r'\end{scope}')
    for i, method in enumerate(methods):
        x, y = (i % 3) * 7, -2 - (i // 3) * .6
        lines.append(r'\draw[method' + str(i) + ',line width=1pt] (' + str(x) + ',' + str(y) + ') -- (' + str(x + .6) + ',' + str(y) + ');')
        lines += tikz_marker(x + .3, y, i)
        lines.append(r'\node[anchor=west,font=\tiny] at (' + str(x + .8) + ',' + str(y) + ') {' + tex(METHOD_NAMES[method]) + '};')
    lines += [r'\node[anchor=north west,text width=12cm,font=\tiny] at (-1,-4) {' + tex(caption) + '};', r'\end{tikzpicture}']
    wrap_tikz(output, 'duration_scope_sensitivity', '\n'.join(lines), caption)
    matrices = [matrix(summary, [str(i) for i in range(3)], methods, 'mean_censored_operations', {'frame': f}, row_key='budget_level') for f in frames]
    cap = max(1.0, max(v for m in matrices for row in m for v in row))
    heatmaps(output, 'duration_censored_operations', matrices, labels,
        [str(v) + ' of full suite' for v in fractions], [METHOD_SHORT[m] for m in methods], 0, cap,
        'Budget-censored operations per trajectory', caption, lambda v: '%.2f' % v)
    return {'selected_metric_rows': len(selected), 'case_method_duration_cells': len(table)}


def load_fresh(folder, protocol):
    output = []
    for case_id, n in protocol['case_task_counts'].items():
        for method in protocol['fresh_confirmation']['methods']:
            base = folder / case_id / method
            trajectory = read(base / 'TRAJECTORY.json')
            stable = read(base / 'STABILITY.json')
            identity = trajectory['identity']; counts = trajectory['metrics']['totals']; costs = trajectory['costs']
            require(identity['case_id'] == case_id and identity['method'] == method and identity['fresh_native_bridge'] is True,
                    'Fresh trajectory identity differs from declared cell')
            require(identity['episodes'] == 4 and identity['endpoint_reuse'] == 'none', 'Fresh design differs from protocol')
            require(trajectory['callback_kind'] == 'fresh_native', 'Saved callback is not a new native execution')
            calls = trajectory['live_callback_calls']
            require(counts.get('revealing_fault_introductions', 0) > 0, 'Fresh case has no revealing introductions')
            require(calls == len(trajectory['live_observations']) == stable['actual_fresh_native_task_calls'] == stable['observation_count'],
                    'Fresh native callback accounting differs')
            require(calls <= 8 * n and math.isclose(trajectory['budget'], 8 * n), 'Fresh invocation allowance differs')
            require(calls == costs.get('native_requests', 0), 'Fresh scheduler/callback task count differs')
            require(calls == costs.get('profile_requests', 0) + costs.get('selected_requests', 0),
                    'Fresh profile/selected native call counts do not add up')
            opportunities = counts.get('reference_regression_opportunities', 0)
            detected_pairs = counts.get('detected_true_regressions', 0)
            require(0 <= detected_pairs <= opportunities and opportunities > 0,
                    'Fresh pair detection has an invalid denominator')
            output.append({'case_id': case_id, 'codebase': identity['codebase'], 'method': method,
                'native_budget': 8 * n, 'actual_fresh_native_task_calls': calls,
                'native_budget_fraction_used': calls / (8 * n),
                'profile_native_task_calls': costs.get('profile_requests', 0),
                'selected_native_task_calls': costs.get('selected_requests', 0),
                'detected_fault_introductions': counts.get('detected_fault_introductions', 0),
                'revealing_fault_introductions': counts.get('revealing_fault_introductions', 0),
                'introduction_detection_fraction': ratio(counts.get('detected_fault_introductions', 0), counts.get('revealing_fault_introductions', 0)),
                'reference_regression_opportunities': opportunities,
                'selected_true_regressions': counts.get('selected_true_regressions', 0),
                'detected_true_regressions': detected_pairs,
                'pair_detection_fraction': detected_pairs / opportunities,
                'distinct_case_detected': int(detected_pairs > 0),
                'missed_reference_regressions': counts.get('missed_reference_regressions', 0),
                'discordant_alarms': counts.get('reference_discordant_alarms', 0),
                'all_selected_contract_outcomes_match_bank': stable['all_selected_contract_outcomes_match_bank'],
                'matching_observations': stable['matching_observations'],
                'warm_component_seconds': costs.get('total_recorded_warm_component_seconds', 0),
                'cold_component_seconds': costs.get('total_recorded_cold_component_seconds', 0),
                **{'cost_' + name: value for name, value in sorted(costs.items())},
                'trajectory_sha256': sha(base / 'TRAJECTORY.json'), 'stability_sha256': sha(base / 'STABILITY.json')})
    return output


def fresh(output, rows, protocol):
    write_csv(output / 'fresh_confirmation_all_cells.csv', rows)
    cases = list(protocol['case_task_counts']); methods = protocol['fresh_confirmation']['methods']
    caption = ('All eighteen prospectively selected fresh native cells, one short four-change trajectory per case/method. '
        'Pair opportunities, recurring introductions and the binary case-once outcome are distinct units. '
        'Actual calls include paid profiling; complete component costs and bank stability are retained per cell in the table. '
        'These are not independent replications or live deadline experiments.')
    pairs = matrix(rows, cases, methods, 'pair_detection_fraction')
    values = matrix(rows, cases, methods, 'introduction_detection_fraction')
    case_once = matrix(rows, cases, methods, 'distinct_case_detected')
    budget = matrix(rows, cases, methods, 'native_budget_fraction_used')
    heatmaps(output, 'fresh_confirmation', [pairs, values, case_once, budget],
        ['Reference-regression pair recognition', 'Detected revealing introductions',
         'Detected known case at least once', 'Actual native calls / allowance'],
        [CASE_NAMES.get(c, c) for c in cases], [METHOD_SHORT[m] for m in methods],
        0, 1, 'Fresh native policy confirmation', caption, lambda v: '%g%%' % round(100 * v, 1))
    return {'fresh_cells': len(rows), 'actual_native_calls': sum(row['actual_fresh_native_task_calls'] for row in rows),
        'cells_with_bank_mismatch': sum(not row['all_selected_contract_outcomes_match_bank'] for row in rows),
        'outcome_granularities': ['pair', 'fault_introduction', 'case_at_least_once'],
        'all_trajectory_cost_keys_exported': True}


def build(metrics, protocol_path, output, fresh_root=None, skip_fresh=False):
    global PLT
    output = Path(output)
    require(not output.exists(), 'Choose a fresh figure output directory')
    protocol = read(protocol_path); plan_path = ROOT / 'VISUAL_ANALYSIS_PLAN.json'
    require(set(protocol['case_task_counts']) == set(CASE_NAMES), 'The figure plan requires exactly the six frozen cases')
    require(set(protocol['replay']['methods']) == set(METHOD_NAMES), 'The figure plan requires all nine frozen methods')
    require(len(protocol['replay']['request_budget_multipliers']) == 3, 'The figure plan requires all three budget levels')
    require(all(math.isclose(requests / (2 * protocol['replay']['episodes']), fraction)
                for requests, fraction in zip(protocol['replay']['request_budget_multipliers'], protocol['replay']['duration_budget_fractions'])),
            'Request allowance labels disagree with the full paired-suite formula')
    plans = {p['id']: p for p in read(plan_path)['figures']}
    with Path(metrics).open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    validated = validate_metrics(rows, protocol)
    require(len({r['codebase'] for r in rows}) == 3, 'The figure plan requires exactly the three frozen codebases')
    fresh_rows = [] if skip_fresh else load_fresh(Path(fresh_root or ROOT / 'fresh_confirmation'), protocol)
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        PLT = plt
        plt.rcParams.update({'font.size': 9, 'axes.titlesize': 10, 'axes.labelsize': 9,
            'svg.fonttype': 'none', 'savefig.facecolor': 'white'})
    except ImportError:
        PLT = None
    output.mkdir(parents=True)
    summaries = {'primary_detection_by_case': primary(output, rows, protocol, plans['primary_detection_by_case']),
        'current_feedback_channels': channels(output, rows, protocol, plans['current_feedback_channels']),
        'reuse_cost_tradeoffs': reuse(output, rows, protocol, plans['reuse_cost_tradeoffs']),
        'duration_scope_sensitivity': duration(output, rows, protocol, plans['duration_scope_sensitivity'])}
    if not skip_fresh:
        summaries['fresh_confirmation'] = fresh(output, fresh_rows, protocol)
    methods = [{'method': method, 'short_label': METHOD_SHORT[method], 'full_label': METHOD_NAMES[method]}
               for method in protocol['replay']['methods']]
    write_csv(output / 'METHOD_LABELS.csv', methods)
    report = {'status': 'COMPLETE_SAVED_RESULT_FIGURES',
        'metrics_sha256': sha(metrics), 'effective_protocol_sha256': sha(protocol_path),
        'visual_plan_sha256': sha(plan_path), 'script_sha256': sha(Path(__file__)),
        'validated_metric_coverage': validated, 'figures': summaries,
        'matplotlib_exports': bool(PLT), 'tikz_and_csv_exports': True,
        'filters_from_precollection_visual_plan': True,
        'postcollection_companion_outcome_views': ['primary_pair_detection_by_case', 'primary_case_once_detection'],
        'companion_view_scope': 'Same complete predeclared primary anchor; present distinct outcome units, not a new selected condition or confirmatory hypothesis.',
        'reporting_runtime': {'python': sys.version,
            'matplotlib': importlib.metadata.version('matplotlib') if PLT else None,
            'numpy': importlib.metadata.version('numpy') if PLT else None},
        'fresh_confirmation_explicitly_skipped': skip_fresh,
        'native_or_model_calls_by_reporting': 0,
        'scope': 'Descriptive six-case recorded-outcome plots and separately labeled fresh confirmation. Three passes are repeated worlds, not independent faults; no confidence interval or ten-case pooled estimate.'}
    dump(output / 'FIGURE_VERIFICATION.json', report)
    generated = {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()}
    dump(output / 'FIGURE_MANIFEST.json', {'files': generated, 'self_excluded': True})
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metrics', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, default=ROOT / 'EFFECTIVE_PROTOCOL.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fresh-root', type=Path, default=ROOT / 'fresh_confirmation')
    parser.add_argument('--skip-fresh', action='store_true', help='Explicit replay-only output; absence is recorded and no fresh results are invented')
    args = parser.parse_args()
    print(json.dumps(build(args.metrics, args.protocol, args.output, args.fresh_root, args.skip_fresh), indent=2))
