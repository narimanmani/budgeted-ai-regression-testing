"""One frozen public Haystack task, exact upstream source, fresh process."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import runpy
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--case', required=True)
    parser.add_argument('--task', required=True)
    parser.add_argument('--state', required=True, choices=('fixed', 'buggy'))
    parser.add_argument('--pass-index', required=True, type=int)
    parser.add_argument('--frame', choices=('bank', 'live'), required=True)
    parser.add_argument('--request-label', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve every native receipt')
    catalog = json.loads((ROOT / 'CATALOG.json').read_text(encoding='utf-8'))
    case = next(c for c in catalog['cases'] if c['case_id'] == args.case)
    task = next(t for t in case['tasks'] if t['task_id'] == args.task)
    source = (ROOT / case['source_roots'][args.state]).resolve()
    for name in list(os.environ):
        if any(part in name.upper() for part in ('API_KEY', 'ACCESS_TOKEN', 'AUTH_TOKEN', 'OPENAI', 'ANTHROPIC', 'COHERE', 'GEMINI')):
            os.environ.pop(name, None)
    os.environ.update({'HAYSTACK_TELEMETRY_ENABLED': 'false', 'DO_NOT_TRACK': '1',
                       'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1',
                       'PYTHONDONTWRITEBYTECODE': '1'})
    scratch = args.output.parent / (args.output.stem + '-scratch')
    scratch.mkdir(parents=True, exist_ok=False)
    os.environ['TMP'] = str(scratch)
    os.environ['TEMP'] = str(scratch)
    bootstrap_at = time.perf_counter()
    bootstrap = {'python': sys.version, 'executable': sys.executable, 'prefix': sys.prefix,
                 'platform': platform.platform(), 'processor': platform.processor(), 'pid': os.getpid()}
    bootstrap_seconds = time.perf_counter() - bootstrap_at
    guard = Counter()
    def audit(event, values):
        if event in ('socket.connect', 'socket.connect_ex', 'socket.sendto', 'subprocess.Popen', 'os.system', 'os.posix_spawn'):
            guard[event] += 1
            raise RuntimeError('External dispatch blocked: ' + event)
    sys.addaudithook(audit)
    raw = {'case_id': args.case, 'task_id': args.task, 'state': args.state,
           'pass_index': args.pass_index, 'frame': args.frame, 'request_label': args.request_label,
           'source_commit': case['commits'][args.state],
           'started_at_utc': datetime.now(timezone.utc).isoformat(), 'bootstrap': bootstrap,
           'strict_guard_before_production_import': True, 'output': None,
           'target_exception': None, 'unhandled_exception': None,
           'public_api_operations': {}, 'external_fixture_operations': 0,
           'llm_provider_calls': 0, 'learned_model_assets': 0,
           'elapsed_seconds': 0.0, 'native_setup_seconds': 0.0,
           'feature_seconds': 0.0, 'checker_seconds': 0.0,
           'catalog_sha256': sha(ROOT / 'CATALOG.json'),
           'freeze_sha256': sha(ROOT / 'EXECUTION_FREEZE.json'),
           'common_protocol_sha256': sha(ROOT.parent / 'PROTOCOL.json')}
    traces = Counter()
    prefix = str(source).replace('\\', '/') + '/'
    def profile(frame, event, arg):
        if event != 'call':
            return
        filename = frame.f_code.co_filename.replace('\\', '/')
        if filename.startswith(prefix):
            rel = filename[len(prefix):]
            if rel.startswith('haystack/'):
                traces[(rel, frame.f_code.co_qualname)] += 1
    whole_start = time.perf_counter()
    try:
        sys.path.insert(0, str(source))
        imported_at = time.perf_counter()
        import haystack
        from haystack import Pipeline, Document, component
        from haystack.components.builders import AnswerBuilder, PromptBuilder, ChatPromptBuilder
        from haystack.components.agents import Agent
        from haystack.components.generators.chat import MockChatGenerator
        from haystack.components.joiners import DocumentJoiner
        from haystack.dataclasses import ChatMessage
        raw['import_seconds'] = time.perf_counter() - imported_at
        raw['startup_seconds'] = raw['import_seconds'] + bootstrap_seconds
        raw['source_version'] = haystack.__version__
        raw['loaded_haystack_relative_path'] = Path(haystack.__file__).relative_to(source).as_posix()
        def document(value):
            return Document(id=value['id'], content=value['content'], score=value.get('score'))
        def serialize_messages(messages):
            return [{'role': message.role.value, 'text': message.text, 'serialized': message.to_dict()} for message in messages]
        mode = task['mode']
        generator = None
        sys.setprofile(profile)
        setup_started = time.perf_counter()
        if mode == 'pipeline_answer':
            @component
            class DeclaredBranches:
                @component.output_types(left=Document, right=Document, third=Document)
                def run(self):
                    raw['external_fixture_operations'] += 1
                    return {name: document(value) for name, value in task['branches'].items()}
            runner = Pipeline()
            runner.add_component('branches', DeclaredBranches())
            runner.add_component('answer', AnswerBuilder())
            for branch in task['connected']:
                runner.connect('branches.' + branch, 'answer.documents')
            inputs = {'answer': {'query': task['query'], 'replies': [task['reply']]}}
        elif mode == 'direct_answer':
            runner = AnswerBuilder()
            inputs = {'query': task['query'], 'replies': [task['reply']], 'documents': [document(d) for d in task['documents']]}
        elif mode == 'pipeline_agent':
            generator = MockChatGenerator(responses=task['reply'])
            agent = Agent(chat_generator=generator, user_prompt=task['template'], required_variables=task['required_variables'])
            runner = Pipeline()
            runner.add_component('agent', agent)
            inputs = {'agent': {'messages': [], **task['prompt_inputs']}}
        elif mode == 'chat_prompt_builder':
            runner = ChatPromptBuilder(template=[ChatMessage.from_user(task['template'])], required_variables=task['required_variables'])
            inputs = task['prompt_inputs']
        elif mode == 'prompt_builder':
            runner = PromptBuilder(template=task['template'])
            inputs = task['prompt_inputs']
        elif mode == 'document_joiner':
            runner = DocumentJoiner(join_mode=task['join_mode'])
            inputs = {'documents': [[document(d) for d in group] for group in task['document_groups']]}
        else:
            raise ValueError('Unregistered native entry')
        raw['native_setup_seconds'] = time.perf_counter() - setup_started
        entry = 'Pipeline.run' if mode.startswith('pipeline_') else type(runner).__name__ + '.run'
        raw['public_api_operations'][entry] = 1
        entry_started = time.perf_counter()
        try:
            result = runner.run(inputs) if mode.startswith('pipeline_') else runner.run(**inputs)
        except Exception as exc:
            result = None
            raw['target_exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        raw['elapsed_seconds'] = time.perf_counter() - entry_started
        sys.setprofile(None)
        if generator is not None:
            raw['external_fixture_operations'] = generator._call_count
        response_at = time.perf_counter()
        if result is not None:
            if mode in ('pipeline_answer', 'direct_answer'):
                answers = result['answer']['answers'] if mode == 'pipeline_answer' else result['answers']
                raw['output'] = {'answers': [{'class': type(a).__name__, 'query': a.query, 'data': a.data,
                                             'documents': [d.to_dict() for d in a.documents], 'meta': a.meta} for a in answers]}
            elif mode == 'pipeline_agent':
                result = result['agent']
                raw['output'] = {'messages': serialize_messages(result['messages']), 'last_message': result['last_message'].text,
                                 'step_count': result['step_count'], 'exit_reason': result['exit_reason']}
            elif mode == 'chat_prompt_builder':
                raw['output'] = {'messages': serialize_messages(result['prompt'])}
            elif mode == 'document_joiner':
                raw['output'] = {'documents': [d.to_dict() for d in result['documents']]}
            else:
                raw['output'] = result
        raw['response_serialization_seconds'] = time.perf_counter() - response_at
        feature_at = time.perf_counter()
        raw['observed_dependency_tokens'] = sorted({'code:' + path + '/' + fn for path, fn in traces})
        raw['production_call_trace'] = [{'path': path, 'function': fn, 'calls': count} for (path, fn), count in sorted(traces.items())]
        raw['feature_seconds'] = time.perf_counter() - feature_at
        checker_at = time.perf_counter()
        raw['checks'] = runpy.run_path(str(ROOT / 'contracts.py'))['haystack_checks'](task, raw)
        raw['contract_pass'] = bool(raw['checks']) and all(raw['checks'].values())
        raw['checker_seconds'] = time.perf_counter() - checker_at
    except Exception as exc:
        raw['unhandled_exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        raw['contract_pass'] = False
    finally:
        sys.setprofile(None)
    hash_at = time.perf_counter()
    raw['executed_source_sha256'] = {path: sha(source / path) for path, fn in traces}
    raw['installed_versions'] = {d.metadata['Name']: d.version for d in importlib.metadata.distributions()}
    raw['research_hash_seconds'] = time.perf_counter() - hash_at
    raw['guard_attempts'] = dict(guard)
    raw['worker_seconds'] = time.perf_counter() - whole_start
    raw['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(raw, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'case_id': args.case, 'task_id': args.task, 'state': args.state, 'pass_index': args.pass_index,
                      'contract_pass': raw['contract_pass'], 'unhandled_exception': raw['unhandled_exception']}))


if __name__ == '__main__':
    main()
