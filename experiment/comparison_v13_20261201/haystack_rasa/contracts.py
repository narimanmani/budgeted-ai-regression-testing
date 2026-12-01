"""Functional references reconstructed solely from frozen task inputs and outputs."""
import re


def render(template, values):
    pattern = r"{{\s*(\w+)\s*(?:\|\s*default\('([^']*)'\)\s*)?}}"
    def value(match):
        name, default = match.groups()
        if name in values:
            return str(values[name])
        return default if default is not None else ''
    return re.sub(pattern, value, template)


def haystack_checks(task, raw):
    result = raw.get('output') or {}
    checks = {'no_target_exception': raw.get('target_exception') is None}
    mode = task['mode']
    if mode in ('pipeline_answer', 'direct_answer'):
        documents = ([task['branches'][name] for name in task['connected'] if name in task['branches']]
                     if mode == 'pipeline_answer' else task['documents'])
        answers = result.get('answers', [])
        checks.update({
            'one_generated_answer': len(answers) == 1 and answers[0]['class'] == 'GeneratedAnswer',
            'query_and_reply_preserved': len(answers) == 1 and answers[0]['query'] == task['query'] and answers[0]['data'] == task['reply'],
            'documents_match_inputs': len(answers) == 1 and [(d['id'], d['content']) for d in answers[0]['documents']] == [(d['id'], d['content']) for d in documents]
        })
    elif mode in ('pipeline_agent', 'chat_prompt_builder'):
        messages = result.get('messages', [])
        expected_prompt = render(task['template'], task['prompt_inputs'])
        wanted = 2 if mode == 'pipeline_agent' else 1
        checks['prompt_matches_frozen_inputs'] = len(messages) == wanted and messages[0]['text'] == expected_prompt
        checks['message_roles'] = [m['role'] for m in messages] == (['user', 'assistant'] if mode == 'pipeline_agent' else ['user'])
        if mode == 'pipeline_agent':
            checks['declared_reply_preserved'] = len(messages) == 2 and messages[-1]['text'] == task['reply'] and result.get('last_message') == task['reply']
            checks['one_step_text_exit'] = result.get('step_count') == 1 and result.get('exit_reason') == 'text'
    elif mode == 'prompt_builder':
        checks['prompt_matches_inputs'] = result.get('prompt') == render(task['template'], task['prompt_inputs'])
    elif mode == 'document_joiner':
        expected = [(d['id'], d['content']) for group in task['document_groups'] for d in group]
        checks['joined_documents_match_inputs'] = [(d['id'], d['content']) for d in result.get('documents', [])] == expected
    else:
        raise ValueError('Unregistered public task mode')
    return checks


def event_dictionary(spec):
    kind = spec['kind']
    if kind == 'session_started':
        return {'event': kind, 'timestamp': spec['timestamp']}
    if kind == 'user':
        return {'event': kind, 'timestamp': spec['timestamp'], 'text': spec['text'],
                'metadata': {}, 'input_channel': None, 'message_id': None,
                'parse_data': {'text': spec['text'], 'intent': {'name': spec['intent']},
                               'entities': [], 'message_id': None, 'metadata': {}}}
    if kind == 'bot':
        return {'event': kind, 'timestamp': spec['timestamp'], 'text': spec['text'], 'data': {}, 'metadata': {}}
    raise ValueError('Unknown frozen native event kind')


def rasa_checks(task, raw):
    output = raw.get('output') or {}
    if task['empty_target']:
        return {'no_target_exception': raw.get('target_exception') is None,
                'absent_sender_returns_none': output.get('tracker_is_none') is True,
                'no_foreign_events_returned': output.get('events') is None}
    specs = task['events']
    start = max(i for i, event in enumerate(specs) if event['kind'] == 'session_started')
    current = specs[start:]
    expected = [event_dictionary(event) for event in current]
    users = [event['text'] for event in current if event['kind'] == 'user']
    bots = [event['text'] for event in current if event['kind'] == 'bot']
    return {'no_target_exception': raw.get('target_exception') is None,
            'native_event_sequence': output.get('events') == expected,
            'native_event_count': isinstance(output.get('events'), list) and len(output['events']) == len(expected),
            'latest_user': output.get('latest_user') == users[-1],
            'latest_bot': output.get('latest_bot') == bots[-1]}
