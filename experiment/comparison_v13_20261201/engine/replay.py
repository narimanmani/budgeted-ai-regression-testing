"""Generalized recorded-outcome comparison; no application code is imported.

The nine pure rankers see only public task identities, paid old-state profiles
and earlier own selected judgments. Native-bank truth remains evaluator-owned.
The optional native_callback is invoked only by the resource scheduler after a
task endpoint has been selected/reserved; it is never passed to a ranker.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from functools import lru_cache
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import statistics
import time

GUIDANCE_SHA256 = 'f14903ce1c0c3f73979eca11bd531df4303ee1fdb4d996baebcc58be89dc0989'
METHODS = ('seeded_random', 'cost_only', 'impact_only', 'history_only',
           'always_combined', 'CG1', 'budgeted_retest_all',
           'profile_free_history', 'recent_failure')
PROFILE_METHODS = {'cost_only', 'impact_only', 'history_only', 'always_combined', 'CG1'}
IMPACT_METHODS = {'impact_only', 'always_combined', 'CG1'}
HISTORY_METHODS = {'history_only', 'always_combined', 'CG1', 'profile_free_history', 'recent_failure'}
FIXED_ARMS = {'cost_only': 'I0_H0', 'impact_only': 'I1_H0',
              'history_only': 'I0_H1', 'always_combined': 'I1_H1'}
CHANNELS = {'exact': (False, False),
            'noisy_current_exact_feedback': (True, False),
            'noisy_feedback_exact_current': (False, True),
            'noisy_current_and_feedback': (True, True)}
FRAMES = ('requests', 'duration_warm', 'duration_cold')


class ReplayProtocolError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ReplayProtocolError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode()).hexdigest()


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def clock_amendment_receipt():
    path = Path(__file__).resolve().parent.parent / 'PROTOCOL_AMENDMENT_01_PROCESSING_CLOCK.json'
    return {'file': path.name, 'sha256': file_digest(path)} if path.exists() else None


def is_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def number(value, positive=False):
    return type(value) in (int, float) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def load_guidance(path=None):
    path = Path(path) if path else Path(__file__).with_name('original_cg1.py')
    require(file_digest(path) == GUIDANCE_SHA256, 'Original CG1 bytes changed')
    spec = importlib.util.spec_from_file_location('v13_pinned_original_cg1', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def default_protocol():
    return {'replay': {
        'methods': list(METHODS), 'episodes': 12,
        'frames': list(FRAMES), 'request_budget_multipliers': [12, 24, 36],
        'duration_budget_fractions': [0.5, 1.0, 1.5],
        'profile_reuse': ['exact_state', 'none'], 'endpoint_reuse': ['exact_paid', 'none'],
        'impact_levels': ['observed_native_edges', 'seeded_edge_omission'],
        'judgment_channels': list(CHANNELS), 'mask_seeds': [2026120113],
        'ranking_seeds': [2026120113], 'impact_omission_probability': 0.25,
        'operational_error_probability': 0.25, 'duration_native_request_ceiling_multiplier': 60},
        'costs': {'charge_measured_processing_elapsed': True,
                  'native_duration_fields': ['elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds'],
                  'cold_startup_field': 'startup_seconds'}}


class BankIndex:
    """Evaluator-owned complete source records. Never passed to a policy."""
    def __init__(self, data, guidance=None):
        self.guidance = guidance or load_guidance()
        require(data.get('schema_version') == 'v13-independent-case-bank-1', 'Unknown bank schema')
        self.cases = {}
        for case in data.get('cases', []):
            cid, tasks = case.get('case_id'), case.get('task_ids', [])
            require(isinstance(cid, str) and cid and cid not in self.cases, 'Duplicate/empty case identity')
            require(isinstance(tasks, list) and tasks and len(set(tasks)) == len(tasks)
                    and all(isinstance(t, str) and t for t in tasks), 'Nonempty distinct task catalog required')
            require(set(case.get('states', {})) == {'fixed', 'buggy'}, 'Each case needs its own exact fixed/buggy pair')
            for state in case['states'].values():
                require(is_sha(state.get('state_digest')), 'State byte closure digest required')
            require(case['states']['fixed']['state_digest'] != case['states']['buggy']['state_digest'], 'Source states must differ')
            changed = case.get('changed_tokens', case['states']['buggy'].get('changed_tokens', []))
            require(bool(changed), 'Actual source-diff function/change tokens required')
            self.guidance.tokens(changed)
            require(isinstance(case.get('codebase'), str) and case['codebase'], 'Codebase identity required')
            require(number(case.get('common_setup_seconds', 0)), 'Invalid common setup time')
            self.cases[cid] = {**case, 'changed_tokens': list(changed)}
        require(bool(self.cases), 'No registered cases')
        self.records, self.ids = {}, set()
        for row in data.get('records', []):
            cid, task, state, p = (row.get(k) for k in ('case_id', 'task_id', 'state', 'pass_index'))
            require(cid in self.cases and task in self.cases[cid]['task_ids'], 'Unknown record case/task')
            require(state in ('fixed', 'buggy') and type(p) is int and p in (0, 1, 2), 'State/pass not registered')
            require(type(row.get('contract_pass')) is bool, 'Reference outcome must be boolean')
            require(number(row.get('elapsed_seconds'), True), 'Positive measured entry duration required')
            for field in ('feature_seconds', 'checker_seconds', 'native_setup_seconds', 'native_cleanup_seconds', 'startup_seconds'):
                require(number(row.get(field, 0)), 'Nonnegative exclusive cost component required: ' + field)
            self.guidance.tokens(row.get('observed_dependency_tokens', []))
            require(is_sha(row.get('raw_sha256')) and is_sha(row.get('receipt_sha256')), 'Raw/receipt digests required')
            rid = row.get('record_id'); key = (cid, state, task, p)
            require(isinstance(rid, str) and rid and rid not in self.ids and key not in self.records, 'Duplicate native record')
            self.ids.add(rid); self.records[key] = row
        expected = {(cid, state, task, p) for cid, case in self.cases.items()
                    for state in ('fixed', 'buggy') for task in case['task_ids'] for p in (0, 1, 2)}
        require(set(self.records) == expected, 'Missing or extra case/task/state/pass record')
        self.raw_count = len(self.records)

    def record(self, cid, state, task, p):
        return self.records[(cid, state, task, p)]

    @staticmethod
    def public_profile(row):
        result = {key: row.get(key, 0) for key in ('record_id', 'elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds',
                  'startup_seconds', 'feature_seconds', 'receipt_sha256')}
        result['observed_dependency_tokens'] = list(row.get('observed_dependency_tokens', []))
        return result

    def full_suite_duration_anchor(self, cid, native_pass, episodes, cold=False):
        # Evaluator-only research calibration. No per-task value crosses into a chooser.
        return episodes * sum(native_cost(self.record(cid, state, task, native_pass), cold)
                              + self.record(cid, state, task, native_pass).get('checker_seconds', 0)
                              for task in self.cases[cid]['task_ids'] for state in ('fixed', 'buggy'))


def native_cost(row, cold=False):
    value = row['elapsed_seconds'] + row.get('native_setup_seconds', 0) + row.get('native_cleanup_seconds', 0)
    return value + (row.get('startup_seconds', 0) if cold else 0)


def fraction(seed, *identity):
    return int(digest([seed, *identity])[:16], 16) / float(2 ** 64)


def impact_block(guidance, case, state, public, changed, level, seed, block_id, episode, probability):
    admitted, observed, retained = [], 0, 0
    for task in case['task_ids']:
        edges = {token for row in public[task] for token in row['observed_dependency_tokens']}
        observed += len(edges)
        if level == 'seeded_edge_omission':
            edges = {edge for edge in edges if fraction(seed, 'impact_omission', case['case_id'],
                     case['states'][state]['state_digest'], task, edge) >= probability}
        else:
            require(level == 'observed_native_edges', 'Unknown impact condition')
        retained += len(edges)
        if set(changed).intersection(edges):
            admitted.append(task)
    evidence = {'source': 'paid_old_native_contexts', 'feature_block_id': block_id,
        'episode_index': episode, 'predecision': True, 'current_or_future_outcomes_used': False,
        'provenance_verified': True, 'task_ids': list(case['task_ids']),
        'admitted_task_ids': admitted, 'changed_tokens': changed,
        'evidence_receipt_sha256': digest(public)}
    effective, reason = guidance.checked_impact(evidence, case['task_ids'], changed, block_id, episode)
    return evidence, {'observed_edges': observed, 'retained_edges': retained,
                     'effective_admitted_tasks': effective, 'reason': reason}


def choose(guidance, *, method, tasks, costs, impact, history, trajectory_id,
           block_id, episode, changed, pair_limit, ranking_seed, case_id):
    """Pure boundary. No bank, callback, current truth, future cost or raw output."""
    if pair_limit < 1:
        return {'chosen_arm': None, 'nominal_ordered_task_ids': [], 'reasons': ['no_affordable_pair']}
    if method == 'CG1':
        return guidance.choose(tasks, costs, impact, history, trajectory_id=trajectory_id,
            feature_block_id=block_id, episode_index=episode, changed_tokens=changed, pair_limit=pair_limit)
    positive = guidance.checked_history(history, tasks, trajectory_id, episode) if method in HISTORY_METHODS else []
    counts = Counter(event['task_id'] for event in positive)
    if method == 'budgeted_retest_all':
        order, arm = list(tasks), None
    elif method == 'seeded_random':
        order, arm = sorted(tasks, key=lambda task: digest([ranking_seed, case_id, episode, task])), None
    elif method == 'profile_free_history':
        position = {task: i for i, task in enumerate(tasks)}
        order, arm = sorted(tasks, key=lambda task: (-counts[task], position[task])), None
    elif method == 'recent_failure':
        last = {task: max((x['episode_index'] for x in positive if x['task_id'] == task), default=-1) for task in tasks}
        position = {task: i for i, task in enumerate(tasks)}
        order, arm = sorted(tasks, key=lambda task: (-last[task], position[task])), None
    else:
        require(method in FIXED_ARMS, 'Unregistered method')
        admitted, _ = guidance.checked_impact(impact, tasks, changed, block_id, episode)
        arm = FIXED_ARMS[method]
        order = guidance.rank_arm(tasks, costs, admitted, counts, arm)
    return {'chosen_arm': arm, 'nominal_ordered_task_ids': order,
            'nominal_prefix_task_ids': order[:pair_limit], 'uses_reference_or_current_new_outcomes': False}


class Ledger:
    def __init__(self, frame, budget, request_ceiling):
        self.frame, self.budget, self.request_ceiling = frame, float(budget), request_ceiling
        self.costs = Counter(); self.events = []; self.exhausted = False

    @property
    def used(self):
        return self.costs['native_requests'] if self.frame == 'requests' else self.costs['budget_charged_seconds']

    @property
    def remaining(self):
        return max(0.0, self.budget - self.used)

    def charge(self, kind, seconds=0.0, native_request=False):
        require(number(seconds), 'Invalid charged cost')
        if native_request and self.costs['native_requests'] >= self.request_ceiling:
            self.exhausted = True
            return False
        if self.frame == 'requests' and native_request and self.remaining < 1:
            self.exhausted = True
            return False
        if self.frame != 'requests' and self.remaining <= 0:
            self.exhausted = True
            return False
        if native_request:
            self.costs['native_requests'] += 1
            self.costs[kind + '_requests'] += 1
        self.costs[kind + '_seconds'] += seconds
        charged = seconds if self.frame == 'requests' else min(seconds, self.remaining)
        self.costs['budget_charged_seconds'] += charged
        completed = self.frame == 'requests' or seconds <= charged
        self.events.append({'kind': kind, 'recorded_seconds': seconds,
                            'charged_seconds': charged, 'native_request': native_request,
                            'completed_before_deadline': completed})
        if not completed:
            self.exhausted = True
            self.costs['censored_operations'] += 1
        return completed


def run_trajectory(bank, protocol, *, case_id, method, native_pass=0, frame='requests',
                   budget_level=0, impact_level='observed_native_edges',
                   judgment_channel='exact', profile_reuse='exact_state', endpoint_reuse='none',
                   mask_seed=2026120113, ranking_seed=2026120113, episodes=None,
                   native_callback=None, budget_override=None, recorded_processing=None,
                   callback_kind='fresh_native', recorded_processing_clock=None):
    guidance = bank.guidance; case = bank.cases[case_id]; tasks = case['task_ids']; n = len(tasks)
    design = protocol['replay']; episodes = design['episodes'] if episodes is None else episodes
    require(type(episodes) is int and episodes > 0 and episodes % 2 == 0, 'Even authored episode count required')
    require(method in METHODS and frame in FRAMES and judgment_channel in CHANNELS, 'Unregistered comparison factor')
    require(profile_reuse in ('exact_state', 'none') and endpoint_reuse in ('exact_paid', 'none'), 'Unknown reuse policy')
    require(native_callback is None or frame == 'requests', 'Fresh bridge is request-budgeted, not replayed deadlines')
    require(callback_kind in ('fresh_native', 'saved_live_reconstruction'), 'Unknown callback provenance')
    require(recorded_processing_clock is None or recorded_processing is not None,
            'Original clock metadata is only reusable with sealed processing measurements')
    cold = frame == 'duration_cold'
    budget = (design['request_budget_multipliers'][budget_level] * n if frame == 'requests'
              else design['duration_budget_fractions'][budget_level]
              * bank.full_suite_duration_anchor(case_id, native_pass, episodes, cold))
    if budget_override is not None:
        require(number(budget_override, True), 'Positive common budget override required')
        budget = budget_override
    identity = {'case_id': case_id, 'codebase': case['codebase'], 'method': method,
        'native_pass': native_pass, 'frame': frame, 'budget_level': budget_level,
        'impact_level': impact_level, 'judgment_channel': judgment_channel,
        'profile_reuse': profile_reuse, 'endpoint_reuse': endpoint_reuse,
        'mask_seed': mask_seed, 'ranking_seed': ranking_seed, 'episodes': episodes,
        'fresh_native_bridge': native_callback is not None, 'resource_budget': budget}
    trajectory_id = digest(identity)
    request_cap = int(budget) if frame == 'requests' else design.get('duration_request_cap_multiplier', design.get('duration_native_request_ceiling_multiplier', 60)) * n
    ledger = Ledger(frame, budget, request_cap)
    raw_cache, profiles, history, rows = {}, {}, [], []
    callback_calls = 0; pending_live_calls = []; live_observations = []
    operational_noise = design.get('operational_error_probability', 0.25)
    omission_noise = design.get('impact_omission_probability', 0.25)
    current_noisy, feedback_noisy = CHANNELS[judgment_channel]
    processing_record = {}; processing_bindings = {}; processing_index = Counter()

    def processing_charge(kind, started=None, measured_seconds=None, input_sha256=None):
        value = measured_seconds if measured_seconds is not None else (time.perf_counter_ns() - started) / 1e9
        key = kind + ':' + str(processing_index[kind]); processing_index[kind] += 1
        if recorded_processing is not None:
            require(key in recorded_processing, 'Missing sealed coordination processing-time replay value')
            value = recorded_processing[key]
        processing_record[key] = value
        processing_bindings[key] = {'trajectory_id': trajectory_id, 'episode_index': episode,
                             'kind': kind, 'input_sha256': input_sha256}
        return ledger.charge(kind, value)

    def invoke(state, task, p, purpose, episode):
        nonlocal callback_calls
        # Reservation is before a live callback. The immutable native collector
        # additionally reserves its physical campaign meter before dispatch.
        if ledger.costs['native_requests'] >= ledger.request_ceiling or (frame == 'requests' and ledger.remaining < 1):
            return None
        if frame != 'requests' and ledger.remaining <= 0:
            return None
        operation_id = digest([trajectory_id, episode, purpose, state, task, p, callback_calls])
        if native_callback is not None:
            pending_live_calls.append({'operation_id': operation_id, 'purpose': purpose,
                'state': state, 'task_id': task, 'pass_index': p, 'reserved_before_callback': True})
            try:
                row = native_callback(case_id, state, task, p, purpose, operation_id)
            except Exception:
                # The collector's append-only physical meter remains authority
                # for the failed attempt. Do not refund this scheduler's unit.
                ledger.costs['native_requests'] += 1
                ledger.costs[purpose + '_requests'] += 1
                pending_live_calls[-1]['callback_failed'] = True
                raise
            callback_calls += 1
            require(row['case_id'] == case_id and row['task_id'] == task and row['state'] == state,
                    'Live collector returned wrong selected identity')
            require(type(row['contract_pass']) is bool and number(row['elapsed_seconds'], True), 'Invalid live collector row')
            live_observations.append({'operation_id': operation_id, 'record': row})
        else:
            row = bank.record(case_id, state, task, p)
        ledger.costs['measured_native_entry_setup_seconds'] += native_cost(row, False)
        ledger.costs['measured_native_startup_seconds'] += row.get('startup_seconds', 0)
        complete = ledger.charge(purpose, native_cost(row, cold), True)
        if complete and endpoint_reuse == 'exact_paid':
            started = time.perf_counter_ns()
            raw_cache[(state, task, p)] = row
            if not processing_charge('endpoint_cache_processing_elapsed', started):
                raw_cache.pop((state, task, p), None)
                return None
        return row if complete else None

    for offset in range(episodes):
        episode_event_begin = len(ledger.events)
        episode = offset + 1
        old_state, new_state = ('fixed', 'buggy') if offset % 2 == 0 else ('buggy', 'fixed')
        changed = guidance.tokens(case['changed_tokens'])
        state_digest = case['states'][old_state]['state_digest']
        profile_key = digest([case_id, state_digest, tasks])
        block_id = digest([trajectory_id, episode, profile_key])
        acquisition = {'required': method in PROFILE_METHODS, 'fresh_native_requests': 0,
                       'reused_exact_profile': False, 'completed': True}
        if method in PROFILE_METHODS:
            need = profile_reuse == 'none' or profile_key not in profiles
            acquisition['reused_exact_profile'] = not need
            if need:
                if frame == 'requests' and ledger.remaining < 3 * n:
                    acquisition['completed'] = False
                else:
                    public = {task: [] for task in tasks}
                    for task in tasks:
                        for p in (0, 1, 2):
                            record = invoke(old_state, task, p, 'profile', episode)
                            if record is None:
                                acquisition['completed'] = False; break
                            acquisition['fresh_native_requests'] += 1
                            public[task].append(bank.public_profile(record))
                            if method in IMPACT_METHODS and not ledger.charge('feature', record.get('feature_seconds', 0)):
                                acquisition['completed'] = False; break
                        if not acquisition['completed']:
                            break
                    if acquisition['completed']:
                        started = time.perf_counter_ns()
                        costs = guidance.paired_cost_profile({task: [x['elapsed_seconds'] + x.get('native_setup_seconds', 0) + x.get('native_cleanup_seconds', 0)
                                + (x.get('startup_seconds', 0) if cold else 0) for x in samples]
                                for task, samples in public.items()})
                        elapsed_processing = (time.perf_counter_ns() - started) / 1e9
                        completed = processing_charge('profile_estimator_processing_elapsed', measured_seconds=elapsed_processing,
                                               input_sha256=digest(public))
                        profiles[profile_key] = {'public': public, 'pair_costs': costs}
                        acquisition['completed'] = completed
            acquired = profiles.get(profile_key) if acquisition['completed'] else None
        else:
            acquired = None
        costs = acquired['pair_costs'] if acquired else {}
        impact = None; impact_stats = {'observed_edges': 0, 'retained_edges': 0, 'effective_admitted_tasks': tasks}
        started = time.perf_counter_ns()
        if method in IMPACT_METHODS and acquired:
            impact, impact_stats = impact_block(guidance, case, old_state, acquired['public'], changed,
                impact_level, mask_seed, block_id, episode, omission_noise)
        remaining_episodes = episodes - offset
        quota = ledger.remaining / remaining_episodes
        needs = {task: sum((state, task, native_pass) not in raw_cache or endpoint_reuse == 'none'
                          for state in (old_state, new_state)) for task in tasks}
        if frame == 'requests':
            used, pair_limit = 0, 0
            for amount in sorted(needs.values()):
                if used + amount > math.floor(quota):
                    break
                used += amount; pair_limit += 1
        else:
            pair_limit = n if ledger.remaining > 0 else 0
        if method in PROFILE_METHODS and not acquisition['completed']:
            pair_limit = 0
        clean_inputs = {'method': method, 'tasks': tasks, 'costs': costs, 'impact': impact,
            'history': history, 'trajectory_id': trajectory_id, 'block_id': block_id,
            'episode': episode, 'changed': changed, 'pair_limit': pair_limit,
            'ranking_seed': ranking_seed, 'case_id': case_id}
        decision = choose(guidance, **clean_inputs)
        decision_processing_elapsed = (time.perf_counter_ns() - started) / 1e9
        decision_input_sha = digest(clean_inputs)
        coordinate_complete = processing_charge('decision_processing_elapsed', measured_seconds=decision_processing_elapsed, input_sha256=decision_input_sha)
        history_before = len(history)
        selected = []; local_used = 0.0
        if coordinate_complete:
            for task in decision['nominal_ordered_task_ids'][:pair_limit]:
                if frame == 'requests' and local_used + needs[task] > math.floor(quota):
                    break
                if frame != 'requests' and (local_used >= quota or ledger.remaining <= 0):
                    break
                pair_before = ledger.used; endpoints = []; pair_complete = True
                for endpoint, state in (('old', old_state), ('new', new_state)):
                    key = (state, task, native_pass)
                    cache_started = time.perf_counter_ns()
                    cache_hit = endpoint_reuse == 'exact_paid' and key in raw_cache
                    cached = raw_cache[key] if cache_hit else None
                    if endpoint_reuse == 'exact_paid' and not processing_charge('endpoint_cache_processing_elapsed', cache_started):
                        pair_complete = False; break
                    row = cached if cache_hit else invoke(state, task, native_pass, 'selected', episode)
                    if row is None:
                        pair_complete = False; break
                    if cache_hit:
                        ledger.costs['raw_endpoint_cache_hits'] += 1
                    if not ledger.charge('checker', row.get('checker_seconds', 0)):
                        pair_complete = False; break
                    started = time.perf_counter_ns()
                    flip = fraction(mask_seed, 'operational_flip', case_id, native_pass, episode, task, endpoint) < operational_noise
                    truth = row['contract_pass']
                    current = truth != (flip and current_noisy)
                    feedback = truth != (flip and feedback_noisy)
                    if not processing_charge('operational_mask_processing_elapsed', started):
                        pair_complete = False; break
                    endpoints.append({'endpoint': endpoint, 'state': state, 'record_id': row['record_id'],
                        'receipt_sha256': row['receipt_sha256'], 'cache_hit': cache_hit,
                        'reference_pass': truth, 'current_pass': current, 'feedback_pass': feedback,
                        'potential_flip': flip})
                local_used += ledger.used - pair_before
                if pair_complete:
                    started = time.perf_counter_ns()
                    receipt_sha = digest(endpoints)
                    event = {'source': 'own_observed_paired_execution', 'trajectory_id': trajectory_id,
                        'task_id': task, 'episode_index': episode, 'selected': True, 'timely': True,
                        'old_primary_pass': endpoints[0]['feedback_pass'], 'new_primary_pass': endpoints[1]['feedback_pass'],
                        'changed_tokens': changed, 'receipt_sha256': receipt_sha}
                    if method in HISTORY_METHODS:
                        history.append(event)
                        elapsed_processing = (time.perf_counter_ns() - started) / 1e9
                        if not processing_charge('feedback_processing_elapsed', measured_seconds=elapsed_processing, input_sha256=receipt_sha):
                            # No newly completed feedback becomes available after the deadline.
                            history.pop()
                    selected.append({'task_id': task, 'endpoints': endpoints,
                                     'feedback_receipt_sha256': receipt_sha})
                else:
                    break
        rows.append({'episode_index': episode, 'direction': 'fault' if offset % 2 == 0 else 'repair',
            'old_state': old_state, 'new_state': new_state, 'acquisition': acquisition,
            'predecision': {'input_sha256': decision_input_sha, 'pair_limit': pair_limit,
                'profile_key': profile_key if acquired else None, 'impact': impact_stats,
                'history_event_count_before': history_before,
                'nominal_order': decision['nominal_ordered_task_ids'],
                'chosen_arm': decision.get('chosen_arm'), 'reason': decision.get('reasons', []),
                'uses_current_or_future_reference': False},
            'selected_pairs': selected, 'cost_events': ledger.events[episode_event_begin:],
            'allocated_resource_so_far': ledger.used})
    components = ('feature_seconds', 'checker_seconds', 'profile_estimator_processing_elapsed_seconds',
                  'decision_processing_elapsed_seconds', 'operational_mask_processing_elapsed_seconds', 'feedback_processing_elapsed_seconds',
                  'endpoint_cache_processing_elapsed_seconds')
    ledger.costs['total_recorded_warm_component_seconds'] = ledger.costs['measured_native_entry_setup_seconds'] + sum(ledger.costs[x] for x in components)
    ledger.costs['total_recorded_cold_component_seconds'] = ledger.costs['total_recorded_warm_component_seconds'] + ledger.costs['measured_native_startup_seconds']
    clock = time.get_clock_info('perf_counter')
    result = {'identity': identity, 'trajectory_id': trajectory_id, 'budget': budget,
        'request_ceiling': request_cap, 'costs': dict(ledger.costs), 'episodes': rows,
        'common_setup_seconds_separately_reported': case.get('common_setup_seconds', 0),
        'processing_measurements': processing_record,
        'processing_charge_bindings': processing_bindings,
        'processing_measurements_sha256': digest({'identity': identity, 'charges': processing_record, 'bindings': processing_bindings}),
        'processing_clock': {'source': 'time.perf_counter_ns', 'implementation': clock.implementation,
            'resolution_seconds': clock.resolution, 'monotonic': clock.monotonic,
            'adjustable': clock.adjustable, 'prospective_amendment': clock_amendment_receipt(),
            'scope': 'High-resolution elapsed processing segments; native callbacks and separate research serialization excluded. Not CPU-time measurements.'},
        'live_callback_calls': callback_calls, 'callback_kind': callback_kind if native_callback is not None else None,
        'live_observations': live_observations,
        'live_reserved_operation_log': pending_live_calls,
        'new_native_calls_by_recorded_replay': callback_calls if native_callback is not None and callback_kind == 'fresh_native' else 0}
    if recorded_processing_clock is not None:
        require(recorded_processing_clock.get('source') == 'time.perf_counter_ns'
                and recorded_processing_clock.get('monotonic') is True
                and number(recorded_processing_clock.get('resolution_seconds'), True),
                'Invalid sealed original processing-clock metadata')
        result['processing_clock'] = recorded_processing_clock
    result['metrics'] = evaluate_trajectory(result, bank)
    require(result['costs'].get('native_requests', 0) <= request_cap, 'Native request ceiling exceeded')
    require(ledger.used <= budget + 1e-12, 'Shared resource deadline exceeded')
    return result


def evaluate_trajectory(trajectory, bank):
    cid = trajectory['identity']['case_id']; p = trajectory['identity']['native_pass']; case = bank.cases[cid]
    totals = Counter(); episode_metrics = []
    for episode in trajectory['episodes']:
        metrics = Counter()
        all_regressions = {task for task in case['task_ids']
            if bank.record(cid, episode['old_state'], task, p)['contract_pass']
            and not bank.record(cid, episode['new_state'], task, p)['contract_pass']}
        metrics['reference_regression_opportunities'] = len(all_regressions)
        metrics['fault_introductions'] = int(episode['direction'] == 'fault')
        metrics['revealing_fault_introductions'] = int(bool(all_regressions))
        detected_episode = False
        for pair in episode['selected_pairs']:
            old, new = pair['endpoints']
            regression = old['reference_pass'] and not new['reference_pass']
            alarm = old['current_pass'] and not new['current_pass']
            metrics['selected_pairs'] += 1
            metrics['selected_true_regressions'] += int(regression)
            metrics['detected_true_regressions'] += int(regression and alarm)
            metrics['reference_discordant_alarms'] += int(alarm and not regression)
            metrics['repair_alarms'] += int(alarm and not old['reference_pass'] and new['reference_pass'])
            metrics['selected_nonregression_pairs'] += int(not regression)
            detected_episode |= bool(regression and alarm)
            for endpoint in pair['endpoints']:
                metrics['endpoint_judgments'] += 1
                metrics['operational_false_failures'] += int(endpoint['reference_pass'] and not endpoint['current_pass'])
                metrics['operational_false_passes'] += int(not endpoint['reference_pass'] and endpoint['current_pass'])
        metrics['detected_fault_introductions'] = int(detected_episode)
        metrics['missed_reference_regressions'] = len(all_regressions) - metrics['detected_true_regressions']
        totals.update(metrics); episode_metrics.append({'episode_index': episode['episode_index'], **metrics})
    totals['distinct_case_detected'] = int(totals['detected_true_regressions'] > 0)
    return {'totals': dict(totals), 'per_episode': episode_metrics,
            'repeated_opportunities_are_not_independent_faults': True}


def factorial(bank, protocol):
    r = protocol['replay']
    require(set(r['methods']) == set(METHODS), 'All nine prospectively registered methods required')
    for cid, p, frame, level, impact, profile, endpoint, channel, mask, rank, method in itertools.product(
            bank.cases, range(3), r['frames'], range(len(r['request_budget_multipliers'])),
            r['impact_levels'], r['profile_reuse'], r['endpoint_reuse'], r['judgment_channels'],
            r['mask_seeds'], r['ranking_seeds'], r['methods']):
        yield run_trajectory(bank, protocol, case_id=cid, method=method, native_pass=p,
            frame=frame, budget_level=level, impact_level=impact, profile_reuse=profile,
            endpoint_reuse=endpoint, judgment_channel=channel, mask_seed=mask, ranking_seed=rank)


def summary_row(trajectory):
    row = {**trajectory['identity'], 'trajectory_id': trajectory['trajectory_id'], 'budget': trajectory['budget']}
    row.update(trajectory['metrics']['totals'])
    row.update({'cost_' + k: v for k, v in trajectory['costs'].items()})
    row['common_setup_seconds_separately_reported'] = trajectory['common_setup_seconds_separately_reported']
    return row


def run_to_directory(bank_data, protocol, output):
    output = Path(output)
    require(not output.exists(), 'Choose a fresh result directory')
    output.mkdir(parents=True)
    bank = BankIndex(bank_data)
    summaries = []; started = time.perf_counter()
    with gzip.open(output / 'TRAJECTORIES.jsonl.gz', 'wt', encoding='utf-8', compresslevel=6) as trace:
        for trajectory in factorial(bank, protocol):
            trace.write(json.dumps(trajectory, separators=(',', ':'), sort_keys=True) + '\n')
            summaries.append(summary_row(trajectory))
    keys = sorted({key for row in summaries for key in row})
    with (output / 'TRAJECTORY_METRICS.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=keys); writer.writeheader(); writer.writerows(summaries)
    result = {'status': 'COMPLETE_RECORDED_OUTCOME_COMPARISON', 'physical_bank_records': bank.raw_count,
        'distinct_upstream_cases': list(bank.cases), 'codebases': sorted({c['codebase'] for c in bank.cases.values()}),
        'counterfactual_trajectories': len(summaries), 'counterfactual_decisions': len(summaries) * protocol['replay']['episodes'],
        'guidance_sha256': GUIDANCE_SHA256, 'protocol_semantic_sha256': digest(protocol),
        'processing_clock_amendment': clock_amendment_receipt(),
        'new_native_or_model_calls': 0, 'analysis_wall_seconds': time.perf_counter() - started,
        'duration_frames': 'Recorded-cost deadline simulations, not fresh online application deadlines.',
        'history_scope': 'Authored recurring known fixed/buggy states with controlled judgment channels; no natural stale-history or unseen-version claim.',
        'reference_frame': 'Six newly prepared cases; original four-case comparison remains a separate preserved study.'}
    (output / 'EXECUTION_SUMMARY.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.bank.read_text(encoding='utf-8'))
    protocol = json.loads(args.protocol.read_text(encoding='utf-8'))
    print(json.dumps(run_to_directory(data, protocol, args.output), indent=2))
