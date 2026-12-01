"""Independent saved-native audit: standard library, no application execution."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import argparse
import csv
import hashlib
import io
import json
import math
import re

WORKSPACE = Path(__file__).resolve().parents[3]
PHASE = WORKSPACE / 'experiment/comparison_v13_20261201'


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def lines(path):
    if not Path(path).exists():
        return []
    text = Path(path).read_text(encoding='utf-8')
    # Another owned collector may be appending its current line.
    if text and not text.endswith('\n'):
        text = text.rsplit('\n', 1)[0] + '\n'
    return [json.loads(line) for line in text.splitlines() if line]


def rendered(template, values):
    def replace(match):
        name, default = match.groups()
        return str(values[name]) if name in values else default if default is not None else ''
    return re.sub(r"{{\s*(\w+)\s*(?:\|\s*default\('([^']*)'\)\s*)?}}", replace, template)


def event(spec):
    kind, stamp = spec['kind'], spec['timestamp']
    if kind == 'session_started':
        return {'event': kind, 'timestamp': stamp}
    if kind == 'bot':
        return {'event': kind, 'timestamp': stamp, 'text': spec['text'], 'data': {}, 'metadata': {}}
    require(kind == 'user', 'Unknown authored event')
    return {'event': kind, 'timestamp': stamp, 'text': spec['text'], 'metadata': {},
        'input_channel': None, 'message_id': None,
        'parse_data': {'text': spec['text'], 'intent': {'name': spec['intent']},
                      'entities': [], 'message_id': None, 'metadata': {}}}


def vanna_truth(spec, label, task, raw):
    common = spec['common']
    if label == 'memory':
        operations = {op['label']: op for op in raw['api_operations']}
        def result(name):
            op = operations.get(name, {})
            return op.get('output') if op.get('ok') else None
        def values(name, field):
            rows = result(name)
            return [row.get(field) for row in rows] if isinstance(rows, list) else None
        tools = [item['question'] for item in common['tool_inputs']]
        texts = common['text_inputs']; action = task['action']
        conditions = [raw['persistent_sqlite']['exists'], all(op['ok'] for op in raw['api_operations'])]
        if action == 'mixed_recent': conditions += [values('recent_tools', 'question') == tools[::-1]]
        elif action == 'text_only_recent_tools': conditions += [result('recent_tools') == []]
        elif action == 'tool_only_recent': conditions += [values('recent_tools', 'question') == tools[-1:]]
        elif action in ('search_tool', 'search_text'):
            name, field, expected = ('search_tool', 'question', tools[1]) if action == 'search_tool' else ('search_text', 'content', texts[0])
            found = result(name)
            conditions += [isinstance(found, list) and any(row.get('memory', {}).get(field) == expected for row in found)]
        elif action == 'recent_text_limit': conditions += [values('recent_text', 'content') == texts[1:][::-1]]
        elif action == 'delete_clear_text': conditions += [result('delete_text') is True,
            values('remaining_text', 'content') == texts[1:2], result('clear') == 1, result('empty_text') == []]
        else: raise ValueError('Unknown memory action')
        return all(conditions), len(conditions)
    response = raw['response']; body = response['json']; stored = raw['cache_after']
    expected_rows = common['datasets'][task['dataset']]; replies = raw['external_provider_replies']
    conditions = [response['status'] == 200]; action = task['action']
    if action == 'csv':
        expected = [{'': str(i), 'category': str(item['category']), 'value': str(item['value'])} for i, item in enumerate(expected_rows)]
        conditions += [response['content_type'].startswith('text/csv'), list(csv.DictReader(io.StringIO(response['body']))) == expected, not replies]
    elif action == 'history':
        conditions += [isinstance(body, dict) and body.get('type') == 'question_history',
            isinstance(body, dict) and body.get('questions') == [{'id': common['cache_id'], 'question': common['question']}], not replies]
    elif action == 'config':
        conf = (body or {}).get('config', {})
        conditions += [body.get('type') == 'config', conf.get('debug') is False,
                       conf.get('chart') is True, conf.get('redraw_chart') is True, not replies]
    elif action == 'load':
        if task.get('sql_present', True) is False:
            conditions += [body == {'type': 'error', 'error': 'No sql found'}]
        else:
            body = body if isinstance(body, dict) else {}
            try: actual_rows = json.loads(body.get('df', 'null'))
            except (TypeError, ValueError): actual_rows = None
            figure = {'data': [{'type': 'bar', 'x': [row['category'] for row in expected_rows], 'y': [row['value'] for row in expected_rows]}]}
            expected_figure = json.dumps(figure, sort_keys=True) if task.get('figure_present') else None
            conditions += [body.get('type') == 'question_cache', body.get('id') == common['cache_id'],
                body.get('question') == common['question'], body.get('sql') == common['sql'], actual_rows == expected_rows,
                'fig' in body and body['fig'] == expected_figure,
                'summary' in body and body['summary'] == (common['summary'] if task.get('summary_present') else None)]
        conditions += [not replies]
    elif action == 'chart':
        if task.get('df_present', True) is False:
            conditions += [body == {'type': 'error', 'error': 'No df found'}, not replies]
        else:
            body = body if isinstance(body, dict) else {}
            try: chart = json.loads(body.get('fig', 'null'))['data']
            except (TypeError, ValueError, KeyError): chart = []
            first = chart[0] if chart else {}
            conditions += [body.get('type') == 'plotly_figure', body.get('id') == common['cache_id'],
                len(chart) == 1 and first.get('type') == 'bar', first.get('x') == [x['category'] for x in expected_rows],
                first.get('y') == [x['value'] for x in expected_rows], isinstance(body.get('fig'), str) and stored.get('fig_json') == body['fig'],
                stored.get('plotly_code') == common['plotly_code'], len(replies) == (1 if task.get('instructions') else 0)]
            if task.get('instructions'):
                prompt = json.dumps(replies[0]['prompt']) if replies else ''
                conditions += [bool(replies) and replies[0]['response'] == '```python\n' + common['plotly_code'] + '\n```',
                               all(value in prompt for value in (task['instructions'], common['question'], common['sql']))]
    else: raise ValueError('Unknown Flask action')
    return all(conditions), len(conditions)


def hr_truth(case, task, raw):
    result = raw.get('output') or {}; conditions = [raw.get('target_exception') is None]
    if case['codebase'] == 'rasa':
        if task['empty_target']:
            conditions += [result.get('tracker_is_none') is True, result.get('events') is None]
        else:
            specs = task['events']; current = specs[max(i for i, item in enumerate(specs) if item['kind'] == 'session_started'):]
            conditions += [result.get('events') == [event(item) for item in current],
                result.get('latest_user') == [x['text'] for x in current if x['kind'] == 'user'][-1],
                result.get('latest_bot') == [x['text'] for x in current if x['kind'] == 'bot'][-1]]
        return all(conditions), len(conditions)
    mode = task['mode']
    if mode in ('pipeline_answer', 'direct_answer'):
        expected_docs = [task['branches'][name] for name in task['connected'] if name in task['branches']] if mode == 'pipeline_answer' else task['documents']
        answers = result.get('answers', []); first = answers[0] if answers else {}
        conditions += [len(answers) == 1 and first.get('class') == 'GeneratedAnswer',
            first.get('query') == task['query'], first.get('data') == task['reply'],
            [(x['id'], x['content']) for x in first.get('documents', [])] == [(x['id'], x['content']) for x in expected_docs]]
    elif mode in ('pipeline_agent', 'chat_prompt_builder'):
        messages = result.get('messages', []); first = messages[0] if messages else {}
        conditions += [len(messages) == (2 if mode == 'pipeline_agent' else 1), first.get('text') == rendered(task['template'], task['prompt_inputs']),
            [x['role'] for x in messages] == (['user', 'assistant'] if mode == 'pipeline_agent' else ['user'])]
        if mode == 'pipeline_agent': conditions += [messages[-1]['text'] == task['reply'] if messages else False,
            result.get('last_message') == task['reply'], result.get('step_count') == 1, result.get('exit_reason') == 'text']
    elif mode == 'prompt_builder': conditions += [result.get('prompt') == rendered(task['template'], task['prompt_inputs'])]
    elif mode == 'document_joiner': conditions += [[(x['id'], x['content']) for x in result.get('documents', [])] == [(x['id'], x['content']) for group in task['document_groups'] for x in group]]
    else: raise ValueError('Unknown Haystack mode')
    return all(conditions), len(conditions)


def audit(allow_partial=False):
    ready = read(PHASE / 'READY_FREEZE.json'); public = ready['case_catalog']
    require(sha(PHASE/'PROTOCOL.json')==ready['common_protocol_sha256'], 'Common protocol changed')
    for section in ('root_code_sha256','execution_binding_sha256'):
        for name,expected in ready[section].items():
            require(sha(PHASE/name)==expected, 'Frozen root/manifest binding changed: '+name)
    vanna = read(PHASE / 'vanna/SUITES.json'); hr = read(PHASE / 'haystack_rasa/CATALOG.json')
    vanna_assets = read(PHASE/'vanna/FINAL_ASSET_MANIFEST.json')['files']
    hr_assets = read(PHASE/'haystack_rasa/EXECUTION_FREEZE.json')['bound_file_sha256']
    definitions = {x['case_id']: ('vanna', label, x) for label, x in vanna['cases'].items()}
    definitions.update({x['case_id']: ('haystack_rasa', None, x) for x in hr['cases']})
    reservations = {}; settlements = {}; previous = None; by_case = Counter()
    for item in lines(PHASE / 'METER/NATIVE_LEDGER.jsonl'):
        data = dict(item); observed = data.pop('event_sha256')
        require(data['previous_event_sha256'] == previous and digest(data) == observed, 'Broken root native ledger chain')
        previous = observed; identity = item['dispatch_id']
        if item['event'] == 'RESERVED':
            require(identity not in reservations, 'Duplicate native dispatch')
            reservations[identity] = item; by_case[item['case_id']] += 1
            require(item['phase_reserved_count'] == len(reservations), 'Nonsequential root reservation count')
            require(item['case_reserved_count'] == by_case[item['case_id']], 'Wrong root case reservation count')
        else:
            require(identity in reservations and identity not in settlements, 'Missing/duplicate root settlement')
            require(item['reservation_event_sha256'] == reservations[identity]['event_sha256'], 'Unbound root settlement')
            settlements[identity] = item
    require(len(reservations) <= 1500 and all(n <= 300 for n in by_case.values()), 'Physical budget cap exceeded')
    rows = []; bank_keys = set(); seen_dispatch = set(); counts = Counter(); guards = Counter()
    actual_files={}
    def checked_file(path,expected):
        if path not in actual_files: actual_files[path]=sha(path)
        require(actual_files[path]==expected, 'Observed production bytes changed: '+str(path))
    for owner in ('vanna', 'haystack_rasa'):
        for row in lines(PHASE / ('BANK_RECORDS_' + owner + '.jsonl')):
            key = (row['case_id'], row['task_id'], row['state'], row['pass_index'])
            require(key not in bank_keys, 'Duplicate primary bank cell'); bank_keys.add(key); rows.append(('bank', row))
    live_cells = []
    for path in sorted((PHASE / 'fresh_confirmation').glob('*/*/ACTUAL_OBSERVATIONS.jsonl')):
        for item in lines(path): rows.append(('confirmation', item['record']))
        tr = path.parent / 'TRAJECTORY.json'
        if tr.exists():
            trajectory = read(tr); cid = trajectory['identity']['case_id']; n = len(public[cid]['task_ids'])
            require(trajectory['identity']['fresh_native_bridge'] is True and trajectory['callback_kind'] == 'fresh_native', 'Fresh cell misclassified')
            require(trajectory['budget'] == 8*n and len(trajectory['episodes']) == 4, 'Wrong fresh comparison budget/horizon')
            require(trajectory['identity']['endpoint_reuse'] == 'none', 'Fresh endpoints unexpectedly cached')
            require(len(trajectory['live_observations']) == trajectory['live_callback_calls'] == trajectory['costs']['native_requests'], 'Fresh callback/native count mismatch')
            live_cells.append((cid, trajectory['identity']['method']))
    for frame, row in rows:
        cid = row['case_id']; owner, label, definition = definitions[cid]
        task = next(x for x in definition['tasks'] if x['task_id'] == row['task_id'])
        identity = row['root_dispatch_id']; require(identity not in seen_dispatch, 'One physical task counted twice'); seen_dispatch.add(identity)
        require(identity in settlements, 'Normalized observation is not physically settled')
        res, settled = reservations[identity], settlements[identity]
        require((res['case_id'], res['task_id'], res['state'], res['pass_index'], res['collection_phase']) == (cid, row['task_id'], row['state'], row['pass_index'], frame), 'Native meter/input mismatch')
        require(settled['return_code'] == 0 and not settled['timed_out'], 'Invalid native attempt promoted to valid observation')
        require(row['root_settlement_sha256'] == settled['event_sha256'], 'Normalized root receipt mismatch')
        path = PHASE / row['raw_relative_path']; require(sha(path) == row['raw_sha256'], 'Changed raw native observation')
        raw = read(path); require(raw['unhandled_exception'] is None, 'Unhandled environment failure in native result')
        require((raw['case_id'], raw['task_id'], raw['state'], raw['pass_index']) == (cid, row['task_id'], row['state'], row['pass_index']), 'Raw input identity mismatch')
        for name in ('elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds', 'startup_seconds', 'feature_seconds', 'checker_seconds'):
            require(type(row.get(name, 0)) in (int, float) and math.isfinite(row.get(name, 0)) and row.get(name, 0) >= 0, 'Invalid exclusive duration')
        require(row['elapsed_seconds'] > 0, 'Zero native entry duration')
        derived, predicates = vanna_truth(vanna, label, task, raw) if owner == 'vanna' else hr_truth(definition, task, raw)
        require(derived == raw['contract_pass'] == row['contract_pass'] == all(raw['checks'].values()), 'Frozen-input/raw-output contract disagreement')
        expected = (True if row['state'] == 'fixed' else task['expected_buggy_pass']) if owner == 'vanna' else not(row['state'] == 'buggy' and task['reference_role'] == 'affected')
        require(derived == expected, 'Observed source contrast differs from the registered hypothesis')
        if not derived:
            if owner == 'vanna' and label == 'memory':
                failed = [op for op in raw['api_operations'] if not op['ok']]
                require(len(failed) == 1 and failed[0]['label'] == 'recent_tools'
                    and failed[0]['exception']['type'] == 'KeyError'
                    and failed[0]['exception']['message'] == "'question'", 'Wrong memory failure mechanism')
            elif owner == 'vanna' and label == 'history':
                require(raw['response']['json'] == {'type':'error','error':'No fig_json found'}, 'Wrong history failure mechanism')
            elif owner == 'vanna':
                require(any(item['type'] == 'UnboundLocalError' and item['function'].endswith('generate_plotly_figure')
                    for item in raw['native_exceptions']), 'Wrong redraw failure mechanism')
            elif cid == 'HAYSTACK_JOINED_DEFAULT':
                exc = raw.get('target_exception') or {}
                require(exc.get('type') == 'PipelineRuntimeError' and "'NoneType' object has no attribute 'meta'" in exc.get('message','')
                    and 'answer_builder.py' in exc.get('traceback',''), 'Wrong pipeline-default failure mechanism')
            elif cid == 'HAYSTACK_AGENT_OPTIONAL_PROMPT':
                values = {name:None for name in re.findall(r'{{\s*(\w+)',task['template'])}
                values.update(task['prompt_inputs'])
                require(raw.get('target_exception') is None and raw['output']['messages'][0]['text'] == rendered(task['template'], values), 'Wrong prompt-omission failure mechanism')
            else:
                specs = task['events']; current = specs[max(i for i,x in enumerate(specs) if x['kind']=='session_started'):]
                actual = raw['output']['events']
                require(raw.get('target_exception') is None and len(actual)==len(current)
                    and Counter(digest(item) for item in actual)==Counter(digest(event(item)) for item in current), 'SQL fault is not the same-events ordering contrast')
        if owner == 'vanna':
            require(raw['environment_integrity_pass'] is True, 'Unqualified Vanna guard condition')
            prefix='sources/'+label+'/'+row['state']+'/'
            observed_tokens={'code:'+x['path'][len(prefix):]+'/'+x['function'] for x in raw['production_call_trace']
                if x['stage'] in ('setup','entry','cleanup') and x['path'].startswith(prefix)}
            if label!='memory': observed_tokens.add('code:route'+raw['request']['path'])
            require(sorted(observed_tokens)==row['observed_dependency_tokens']==raw['observed_dependency_tokens'], 'Vanna impact tokens differ from actual paid production trace')
            for name,expected in raw['executed_file_sha256'].items():
                require(vanna_assets[name]==expected,'Native executed file was not pre-frozen')
                checked_file(PHASE/owner/name,expected)
            for detail in raw['guard_details']:
                require(detail['event'] == 'socket.bind' and any(x['function'] == '_has_ipv6' and x['file'].replace('\\', '/').endswith('/urllib3/util/connection.py') for x in detail['stack']), 'Unexplained blocked Vanna operation')
            guards.update(raw['guard_attempts'])
        else:
            require(not raw['guard_attempts'], 'Unexpected blocked native operation')
            observed_tokens={'code:'+x['path']+'/'+x['function'] for x in raw['production_call_trace']}
            require(sorted(observed_tokens)==row['observed_dependency_tokens']==raw['observed_dependency_tokens'], 'H/R impact tokens differ from actual paid production trace')
            prefix=definition['source_roots'][row['state']]+'/'
            for name,expected in raw['executed_source_sha256'].items():
                require(hr_assets[prefix+name]==expected,'Native source was not pre-frozen')
                checked_file(PHASE/owner/prefix/name,expected)
            if raw.get('database_relative_path'):
                require(sha(PHASE / owner / raw['database_relative_path']) == raw['database_sha256'], 'Changed SQL database')
                require('INDEXED BY' not in raw['production_query'], 'Forced production SQL')
                require(('ORDER BY events.id' if row['state']=='fixed' else 'ORDER BY events.timestamp') in raw['production_query'], 'Wrong actual production SQL source')
        counts['valid_' + frame + '_observations'] += 1
        counts['direct_predicates_reconstructed'] += predicates
        counts['source_linked_buggy_contract_failures'] += int(not derived)
    wanted = {(cid, task, state, p) for cid, case in public.items() for task in case['task_ids'] for state in ('fixed','buggy') for p in (0,1,2)}
    require(bank_keys <= wanted, 'Unregistered bank cell')
    if not allow_partial:
        require(bank_keys == wanted and len(bank_keys) == 264, 'Incomplete primary bank')
        methods = read(PHASE / 'EFFECTIVE_PROTOCOL.json')['fresh_confirmation']['methods']
        require(set(live_cells) == {(cid,m) for cid in public for m in methods} and len(live_cells) == 18, 'Incomplete fresh comparison cells')
        require(len(reservations) == len(settlements) == len(rows), 'Unsettled, failed or unaccounted physical native work')
    return {'status':'PASS_PARTIAL_NATIVE_AUDIT' if allow_partial else 'PASS_COMPLETE_NATIVE_AUDIT',
        'checked_at_utc':datetime.now(timezone.utc).isoformat(), 'physical_reservations':len(reservations),
        'physical_settlements':len(settlements), 'pending_native_attempts':len(reservations)-len(settlements),
        'bank_cells_audited':len(bank_keys), 'bank_complete':bank_keys==wanted,
        'completed_fresh_cells':len(live_cells), 'counts':dict(counts),
        'physical_reservations_by_case':dict(by_case), 'retained_blocked_events':dict(guards),
        'executed_source_runtime_files_rehashed':len(actual_files),
        'ready_sha256':sha(PHASE/'READY_FREEZE.json'), 'independent_audit_code_sha256':sha(Path(__file__)),
        'reviewer_application_imports_or_native_or_model_calls':0,
        'scope':'Direct reconstruction from frozen authored input and saved actual outputs. Six known cases, repeated observations, controlled fixtures and guarded runtime limits; not external human replication.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-partial', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'Preserve previous audit snapshots')
    result = audit(args.allow_partial)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2, sort_keys=True))
