"""Reference contracts from frozen task input and actual native outputs.

This module imports only the standard library. It is also used by independent
saved-record reconstruction; recorded check flags are never reference inputs.
"""
import csv
import io
import json


def evaluate(spec, label, task, raw):
    common = spec['common']
    if label == 'memory':
        ops = {op['label']: op for op in raw['api_operations']}
        def output(name):
            row = ops.get(name, {})
            return row.get('output') if row.get('ok') else None
        def items(name, key):
            value = output(name)
            return [row.get(key) for row in value] if isinstance(value, list) else None
        tools = [row['question'] for row in common['tool_inputs']]
        texts = common['text_inputs']
        action = task['action']
        checks = {'persistent_native_backend': raw['persistent_sqlite']['exists']}
        if action == 'mixed_recent':
            checks['only_tools_returned_in_reverse_order'] = items('recent_tools', 'question') == tools[::-1]
        elif action == 'text_only_recent_tools':
            checks['text_records_excluded_from_tool_result'] = output('recent_tools') == []
        elif action == 'tool_only_recent':
            checks['tool_limit_and_order'] = items('recent_tools', 'question') == tools[-1:]
        elif action == 'search_tool':
            result = output('search_tool')
            checks['exact_saved_tool_returned'] = isinstance(result, list) and any(row.get('memory', {}).get('question') == tools[1] for row in result)
        elif action == 'search_text':
            result = output('search_text')
            checks['exact_saved_text_returned'] = isinstance(result, list) and any(row.get('memory', {}).get('content') == texts[0] for row in result)
        elif action == 'recent_text_limit':
            checks['text_limit_and_order'] = items('recent_text', 'content') == texts[1:][::-1]
        elif action == 'delete_clear_text':
            checks['delete_success'] = output('delete_text') is True
            checks['other_text_preserved'] = items('remaining_text', 'content') == texts[1:2]
            checks['clear_count'] = output('clear') == 1
            checks['clear_empty_result'] = output('empty_text') == []
        else:
            raise ValueError('Unregistered memory action')
        checks['no_unexpected_api_exception'] = not [row for row in raw['api_operations'] if not row['ok']]
        return checks

    rows = common['datasets'][task['dataset']]
    response = raw['response']['json']
    cache = raw['cache_after']
    replies = raw['external_provider_replies']
    checks = {'http_status': raw['response']['status'] == 200}
    action = task['action']
    if action == 'csv':
        parsed = list(csv.DictReader(io.StringIO(raw['response']['body'])))
        expected = [{'': str(i), 'category': str(row['category']), 'value': str(row['value'])} for i, row in enumerate(rows)]
        checks['csv_content_type'] = raw['response']['content_type'].startswith('text/csv')
        checks['csv_values'] = parsed == expected
        checks['no_external_reply'] = replies == []
    elif action == 'history':
        checks['history_type'] = isinstance(response, dict) and response.get('type') == 'question_history'
        checks['question_history'] = isinstance(response, dict) and response.get('questions') == [{'id': common['cache_id'], 'question': common['question']}]
        checks['no_external_reply'] = replies == []
    elif action == 'config':
        checks['config_type'] = isinstance(response, dict) and response.get('type') == 'config'
        config = response.get('config', {}) if isinstance(response, dict) else {}
        checks['declared_configuration'] = config.get('debug') is False and config.get('chart') is True and config.get('redraw_chart') is True
        checks['no_external_reply'] = replies == []
    elif action == 'load':
        if task.get('sql_present', True) is False:
            checks['required_sql_rejected'] = response == {'type': 'error', 'error': 'No sql found'}
        else:
            response = response if isinstance(response, dict) else {}
            checks['cache_response_type'] = response.get('type') == 'question_cache'
            checks['identity'] = response.get('id') == common['cache_id']
            checks['question_and_sql'] = response.get('question') == common['question'] and response.get('sql') == common['sql']
            try:
                actual_rows = json.loads(response.get('df', 'null'))
            except (TypeError, ValueError):
                actual_rows = None
            checks['dataframe_values'] = actual_rows == rows
            figure = {'data': [{'type': 'bar', 'x': [row['category'] for row in rows], 'y': [row['value'] for row in rows]}]}
            checks['optional_figure'] = 'fig' in response and response.get('fig') == (json.dumps(figure, sort_keys=True) if task.get('figure_present') else None)
            checks['optional_summary'] = 'summary' in response and response.get('summary') == (common['summary'] if task.get('summary_present') else None)
        checks['no_external_reply'] = replies == []
    elif action == 'chart':
        if task.get('df_present', True) is False:
            checks['required_dataframe_rejected'] = response == {'type': 'error', 'error': 'No df found'}
            checks['no_external_reply'] = replies == []
        else:
            response = response if isinstance(response, dict) else {}
            checks['chart_response_type'] = response.get('type') == 'plotly_figure'
            checks['identity'] = response.get('id') == common['cache_id']
            try:
                data = json.loads(response.get('fig', 'null'))['data']
            except (ValueError, TypeError, KeyError):
                data = []
            first = data[0] if data else {}
            checks['actual_bar_chart'] = len(data) == 1 and first.get('type') == 'bar'
            checks['chart_data_x'] = first.get('x') == [row['category'] for row in rows]
            checks['chart_data_y'] = first.get('y') == [row['value'] for row in rows]
            checks['figure_cached'] = isinstance(response.get('fig'), str) and cache.get('fig_json') == response['fig']
            checks['code_cached'] = cache.get('plotly_code') == common['plotly_code']
            wanted = 1 if task.get('instructions') else 0
            checks['external_reply_count'] = len(replies) == wanted
            if wanted:
                expected_reply = '```python\n' + common['plotly_code'] + '\n```'
                checks['fixed_external_reply'] = len(replies) == 1 and replies[0]['response'] == expected_reply
                prompt = json.dumps(replies[0]['prompt']) if replies else ''
                checks['instructions_reach_prompt'] = task['instructions'] in prompt and common['question'] in prompt and common['sql'] in prompt
    else:
        raise ValueError('Unregistered Flask action')
    return checks
