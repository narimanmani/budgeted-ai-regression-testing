"""Fresh native task against an unchanged exact Vanna source state."""
from __future__ import annotations
import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import runpy
import sys
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(value):
    if hasattr(value, 'model_dump'):
        return value.model_dump(mode='json')
    if isinstance(value, (list, tuple)):
        return [dump(item) for item in value]
    if isinstance(value, dict):
        return {key: dump(item) for key, item in value.items()}
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--case', choices=('memory', 'history', 'redraw'), required=True)
    parser.add_argument('--task', required=True)
    parser.add_argument('--state', choices=('fixed', 'buggy'), required=True)
    parser.add_argument('--pass-index', type=int, required=True)
    parser.add_argument('--collection-phase', choices=('bank', 'confirmation'), default='bank')
    parser.add_argument('--dispatch-id', default=None)
    parser.add_argument('--reservation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve original raw evidence')
    args.output = args.output.resolve()
    if not args.output.is_relative_to(ROOT.parent):
        raise ValueError('Native evidence output must stay inside the new comparison phase')
    spec = json.loads((ROOT / 'SUITES.json').read_text(encoding='utf-8'))
    case = spec['cases'][args.case]
    task = next(row for row in case['tasks'] if row['task_id'] == args.task)
    meter = runpy.run_path(str(ROOT.parent / 'meter.py'))
    reservation = meter['validate_reservation'](args.reservation,
        case_id=case['case_id'], task_id=args.task, state=args.state, pass_index=args.pass_index)
    if args.dispatch_id != reservation['dispatch_id'] or args.collection_phase != reservation['collection_phase']:
        raise ValueError('Native worker invocation differs from the actual root reservation')
    common = spec['common']
    source = ROOT / 'sources' / args.case / args.state / 'src'
    sys.path.insert(0, str(source))
    for name in list(os.environ):
        if any(marker in name.upper() for marker in ('API_KEY', 'ACCESS_TOKEN', 'AUTH_TOKEN', 'OPENAI', 'ANTHROPIC', 'COHERE', 'GEMINI')):
            os.environ.pop(name, None)
    os.environ.update({'ANONYMIZED_TELEMETRY': 'False', 'DO_NOT_TRACK': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'PYTHONDONTWRITEBYTECODE': '1'})
    whole_start = time.perf_counter()
    bootstrap = {'pid': os.getpid(), 'python': sys.version, 'prefix': sys.prefix, 'executable': sys.executable, 'platform': platform.platform()}
    bootstrap_events = []
    loop = None
    if args.case == 'memory':
        active = {'bootstrap': True}
        def observe_bootstrap(event, values):
            if event == 'socket.connect' and active['bootstrap']:
                frame = sys._getframe(1)
                listener = frame.f_locals.get('lsock')
                address = values[1]
                verified = (frame.f_code.co_name == '_fallback_socketpair' and listener is not None
                            and frame.f_code.co_filename.replace('\\', '/').endswith('/Lib/socket.py')
                            and address[0] in ('127.0.0.1', '::1') and listener.getsockname() == address)
                bootstrap_events.append({'event': event, 'address': list(address), 'verified_same_stdlib_listener': verified})
                if not verified:
                    raise RuntimeError('Only genuine standard-library event-loop self-IPC is permitted before production imports')
        sys.addaudithook(observe_bootstrap)
        loop = asyncio.new_event_loop()
        active['bootstrap'] = False
    bootstrap_seconds = time.perf_counter() - whole_start
    guards = Counter()
    guard_details = []
    def audit(event, values):
        if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo', 'socket.sendto', 'socket.bind', 'subprocess.Popen', 'os.system', 'os.posix_spawn'):
            guards[event] += 1
            guard_details.append({'event': event, 'stack': [dict(file=f.filename, function=f.name, line=f.lineno) for f in traceback.extract_stack(limit=12)[:-1]]})
            raise PermissionError('New comparison forbids external dispatch: ' + event)
    sys.addaudithook(audit)
    stage = {'value': 'import'}
    calls = Counter()
    file_info = {}
    observed_files = set()
    entry_tokens = set()
    native_exceptions = []
    hook_seconds = {'value': 0.0}
    source_prefix = os.path.normcase(str(source)) + os.sep
    def classify(filename):
        if filename in file_info:
            return file_info[filename]
        normalized = os.path.normcase(filename)
        if normalized.startswith(source_prefix):
            info = (Path(filename).relative_to(ROOT).as_posix(), 'src/' + Path(filename).relative_to(source).as_posix(), True)
        elif any(marker in filename.replace('\\', '/') for marker in ('/site-packages/flask/', '/site-packages/plotly/', '/site-packages/chromadb/')):
            try:
                info = (Path(filename).relative_to(ROOT).as_posix(), None, False)
            except ValueError:
                info = None
        else:
            info = None
        file_info[filename] = info
        return info
    def profile(frame, event, arg):
        if event != 'call' or stage['value'] == 'import':
            return
        began = time.perf_counter()
        info = classify(frame.f_code.co_filename)
        if info:
            path, production_path, production = info
            observed_files.add(path)
            qualname = frame.f_code.co_qualname
            calls[(stage['value'], path, qualname)] += 1
        hook_seconds['value'] += time.perf_counter() - began
    def trace(frame, event, arg):
        if not os.path.normcase(frame.f_code.co_filename).startswith(source_prefix):
            return None
        if event == 'exception':
            typ, value, _ = arg
            if typ.__name__ in ('UnboundLocalError', 'KeyError'):
                native_exceptions.append({'type': typ.__name__, 'message': str(value), 'path': Path(frame.f_code.co_filename).relative_to(ROOT).as_posix(), 'function': frame.f_code.co_qualname, 'line': frame.f_lineno})
        return trace
    raw = {'schema_version': 'v13-vanna-native-task-1', 'case_id': case['case_id'], 'case_label': args.case,
           'task_id': args.task, 'state': args.state, 'pass_index': args.pass_index,
           'collection_phase': args.collection_phase, 'dispatch_id': args.dispatch_id,
           'root_reservation_event_sha256': reservation['event_sha256'],
           'root_ready_freeze_sha256': reservation['ready_freeze_sha256'],
           'root_common_protocol_sha256': reservation['common_protocol_sha256'],
           'source_commit': case['commits'][args.state], 'started_at_utc': datetime.now(timezone.utc).isoformat(),
           'bootstrap': bootstrap, 'stdlib_bootstrap_events': bootstrap_events,
           'guard_installed_before_production_imports': True, 'api_operations': [], 'external_provider_replies': [],
           'paid_provider_or_LLM_or_old_service_calls': 0, 'learned_model_assets': 0,
           'unhandled_exception': None, 'contract_pass': False, 'checks': {},
           'native_setup_seconds': 0.0, 'elapsed_seconds': 0.0}
    memory = None
    import_start = time.perf_counter()
    try:
        if args.case == 'memory':
            import numpy as np
            from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
            from sklearn.feature_extraction.text import HashingVectorizer
            from vanna.integrations.chromadb import ChromaAgentMemory
            from vanna.core.user import User
            from vanna.core.tool import ToolContext
            raw['import_seconds'] = time.perf_counter() - import_start
            raw['startup_seconds'] = bootstrap_seconds + raw['import_seconds']
            sys.setprofile(profile)
            threading.setprofile(profile)
            sys.settrace(trace)
            stage['value'] = 'setup'
            setup_start = time.perf_counter()
            params = common['embedding']
            class HashingCPUEmbedding(EmbeddingFunction[Documents]):
                def __init__(self):
                    self.vectorizer = HashingVectorizer(n_features=params['n_features'], alternate_sign=False, norm='l2', dtype=np.float32)
                    self.calls = 0
                def __call__(self, input: Documents) -> Embeddings:
                    self.calls += 1
                    return self.vectorizer.transform(list(input)).toarray().tolist()
                @staticmethod
                def name():
                    return 'v13_cpu_hashing_external_embedding'
                def get_config(self):
                    return {'n_features': 128, 'alternate_sign': False, 'norm': 'l2'}
                @staticmethod
                def build_from_config(configuration):
                    return HashingCPUEmbedding()
            embedding = HashingCPUEmbedding()
            storage = args.output.parent / 'chroma'
            if storage.exists():
                raise FileExistsError('Fresh native database already exists')
            memory = ChromaAgentMemory(persist_directory=str(storage), collection_name='v13_memories', embedding_function=embedding)
            context = ToolContext(user=User(id='v13_user', username='comparison', group_memberships=['user']), conversation_id='v13_conversation', request_id=args.task, agent_memory=memory, metadata={})
            raw['native_setup_seconds'] = time.perf_counter() - setup_start
            async def call(label, method, **kwargs):
                row = {'label': label, 'method': method, 'input': dump(kwargs), 'ok': False}
                raw['api_operations'].append(row)
                began = time.perf_counter()
                try:
                    value = await getattr(memory, method)(context=context, **kwargs)
                    row.update({'ok': True, 'output': dump(value)})
                    return value
                except Exception as exc:
                    row['exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
                    return None
                finally:
                    row['seconds'] = time.perf_counter() - began
            async def save_tool(index):
                data = common['tool_inputs'][index]
                return await call('save_tool_' + str(index), 'save_tool_usage', question=data['question'], tool_name=common['tool_name'], args=data['args'], success=True)
            async def save_text(index):
                return await call('save_text_' + str(index), 'save_text_memory', content=common['text_inputs'][index])
            async def execute():
                action = task['action']
                if action == 'mixed_recent':
                    await save_tool(0); await save_text(0); await save_tool(1)
                    await call('recent_tools', 'get_recent_memories', limit=10)
                elif action == 'text_only_recent_tools':
                    await save_text(0)
                    await call('recent_tools', 'get_recent_memories', limit=10)
                elif action == 'tool_only_recent':
                    await save_tool(0); await save_tool(1)
                    await call('recent_tools', 'get_recent_memories', limit=1)
                elif action == 'search_tool':
                    await save_tool(0); await save_tool(1)
                    await call('search_tool', 'search_similar_usage', question=common['tool_inputs'][1]['question'], limit=10, similarity_threshold=0.999, tool_name_filter=common['tool_name'])
                elif action == 'search_text':
                    await save_text(0); await save_text(1)
                    await call('search_text', 'search_text_memories', query=common['text_inputs'][0], limit=10, similarity_threshold=0.999)
                elif action == 'recent_text_limit':
                    await save_text(0); await save_text(1); await save_text(2)
                    await call('recent_text', 'get_recent_text_memories', limit=2)
                elif action == 'delete_clear_text':
                    first = await save_text(0); await save_text(1)
                    await call('delete_text', 'delete_text_memory', memory_id=first.memory_id)
                    await call('remaining_text', 'get_recent_text_memories', limit=10)
                    await call('clear', 'clear_memories')
                    await call('empty_text', 'get_recent_text_memories', limit=10)
            stage['value'] = 'entry'
            entry_start = time.perf_counter()
            loop.run_until_complete(execute())
            raw['elapsed_seconds'] = time.perf_counter() - entry_start
            stage['value'] = 'after'
            raw['persistent_sqlite'] = {'exists': (storage / 'chroma.sqlite3').is_file(), 'phase_relative_path': (storage / 'chroma.sqlite3').relative_to(ROOT.parent).as_posix()}
            raw['native_backend'] = {'client_class': type(memory._client).__module__ + '.' + type(memory._client).__name__, 'collection_class': type(memory._collection).__module__ + '.' + type(memory._collection).__name__, 'embedding_calls': embedding.calls, 'learned_embedding': False}
            raw['package_versions'] = {name: importlib.metadata.version(name) for name in ('chromadb', 'scikit-learn', 'numpy', 'pydantic')}
        else:
            import pandas as pd
            import vanna
            from vanna.base import VannaBase
            from vanna.flask import VannaFlaskApp, MemoryCache
            raw['import_seconds'] = time.perf_counter() - import_start
            raw['startup_seconds'] = bootstrap_seconds + raw['import_seconds']
            sys.setprofile(profile)
            sys.settrace(trace)
            stage['value'] = 'setup'
            setup_start = time.perf_counter()
            class ConfiguredExternalProvider(VannaBase):
                def system_message(self, message): return {'role': 'system', 'content': message}
                def user_message(self, message): return {'role': 'user', 'content': message}
                def assistant_message(self, message): return {'role': 'assistant', 'content': message}
                def submit_prompt(self, prompt, **kwargs):
                    reply = '```python\n' + common['plotly_code'] + '\n```'
                    raw['external_provider_replies'].append({'prompt': prompt, 'response': reply})
                    return reply
                def unavailable(self, *a, **kw): raise RuntimeError('Unused external-provider interface unexpectedly invoked')
                generate_embedding = get_similar_question_sql = get_related_ddl = get_related_documentation = unavailable
                add_question_sql = add_ddl = add_documentation = get_training_data = remove_training_data = unavailable
            provider = ConfiguredExternalProvider()
            cache = MemoryCache()
            cache_id = common['cache_id']
            rows = common['datasets'][task['dataset']]
            cache.set(cache_id, 'question', common['question'])
            if task.get('sql_present', True): cache.set(cache_id, 'sql', common['sql'])
            if task.get('df_present', True): cache.set(cache_id, 'df', pd.DataFrame(rows))
            if task.get('summary_present'): cache.set(cache_id, 'summary', common['summary'])
            if task.get('figure_present'):
                figure = {'data': [{'type': 'bar', 'x': [row['category'] for row in rows], 'y': [row['value'] for row in rows]}]}
                cache.set(cache_id, 'fig_json', json.dumps(figure, sort_keys=True))
            if task.get('warm_code'): cache.set(cache_id, 'plotly_code', common['plotly_code'])
            app = VannaFlaskApp(vn=provider, cache=cache, debug=False)
            client = app.flask_app.test_client()
            endpoint = {'load': '/api/v0/load_question', 'chart': '/api/v0/generate_plotly_figure', 'csv': '/api/v0/download_csv', 'history': '/api/v0/get_question_history', 'config': '/api/v0/get_config'}[task['action']]
            query = {'id': cache_id}
            if 'instructions' in task: query['chart_instructions'] = task['instructions']
            raw['request'] = {'method': 'GET', 'path': endpoint, 'query': query}
            raw['native_setup_seconds'] = time.perf_counter() - setup_start
            stage['value'] = 'entry'
            entry_start = time.perf_counter()
            response = client.get(endpoint, query_string=query)
            raw['elapsed_seconds'] = time.perf_counter() - entry_start
            stage['value'] = 'after'
            raw['response'] = {'status': response.status_code, 'content_type': response.content_type, 'body': response.get_data(as_text=True), 'json': response.get_json(silent=True)}
            raw['cache_after'] = {key: value.to_dict(orient='records') if isinstance(value, pd.DataFrame) else value for key, value in cache.cache[cache_id].items()}
            raw['package_versions'] = {name: importlib.metadata.version(name) for name in ('Flask', 'pandas', 'plotly', 'numpy')}
        stage['value'] = 'after'
        raw['loaded_vanna_sources'] = {name: {'path': Path(module.__file__).relative_to(ROOT).as_posix(), 'sha256': sha(module.__file__)} for name, module in list(sys.modules.items()) if name.startswith('vanna') and getattr(module, '__file__', None) and os.path.normcase(module.__file__).startswith(source_prefix)}
        checker_start = time.perf_counter()
        raw['checks'] = runpy.run_path(str(ROOT / 'contracts.py'))['evaluate'](spec, args.case, task, raw)
        raw['contract_pass'] = bool(raw['checks']) and all(raw['checks'].values())
        raw['checker_seconds'] = time.perf_counter() - checker_start
    except Exception as exc:
        raw['unhandled_exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        stage['value'] = 'cleanup'
        cleanup_start = time.perf_counter()
        if memory is not None: memory._executor.shutdown(wait=True)
        if loop is not None: loop.close()
        raw['native_cleanup_seconds'] = time.perf_counter() - cleanup_start if memory is not None else 0.0
        sys.setprofile(None)
        threading.setprofile(None)
        sys.settrace(None)
    feature_start = time.perf_counter()
    prefix = 'sources/' + args.case + '/' + args.state + '/'
    for (step, path, function), count in calls.items():
        if step in ('setup', 'entry', 'cleanup') and path.startswith(prefix):
            entry_tokens.add('code:' + path[len(prefix):] + '/' + function)
    if args.case != 'memory' and 'request' in raw:
        entry_tokens.add('code:route' + raw['request']['path'])
    raw['observed_dependency_tokens'] = sorted(entry_tokens)
    raw['production_call_trace'] = [{'stage': step, 'path': path, 'function': function, 'calls': count} for (step, path, function), count in sorted(calls.items())]
    raw['feature_seconds'] = time.perf_counter() - feature_start
    raw['profile_callback_seconds_included_in_native_timers'] = hook_seconds['value']
    raw['executed_file_sha256'] = {path: sha(ROOT / path) for path in sorted(observed_files)}
    raw['native_exceptions'] = native_exceptions
    raw['guard_attempts'] = dict(guards)
    raw['guard_details'] = guard_details
    raw['environment_integrity_pass'] = all(
        detail['event'] == 'socket.bind' and any(
            frame['function'] == '_has_ipv6' and frame['file'].replace('\\', '/').endswith('/urllib3/util/connection.py')
            for frame in detail['stack']) for detail in guard_details)
    raw['guard_condition'] = 'Only a dynamically identified blocked urllib3 IPv6-loopback import capability probe is tolerated. Other blocked operations invalidate native collection.'
    raw['task_native_seconds_including_fixture_setup'] = raw['elapsed_seconds'] + raw['native_setup_seconds'] + raw['native_cleanup_seconds']
    raw['whole_worker_seconds_including_imports_and_hashes'] = time.perf_counter() - whole_start
    raw['suites_sha256'] = sha(ROOT / 'SUITES.json')
    raw['execution_freeze_sha256'] = sha(ROOT / 'EXECUTION_FREEZE.json')
    raw['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    raw['source_linked_failure'] = any(not op['ok'] and op.get('exception', {}).get('type') == 'KeyError' and op.get('exception', {}).get('message') == "'question'" for op in raw['api_operations'])
    if args.case == 'history': raw['source_linked_failure'] = raw.get('response', {}).get('json') == {'type': 'error', 'error': 'No fig_json found'}
    if args.case == 'redraw': raw['source_linked_failure'] = any(row['type'] == 'UnboundLocalError' and row['function'].endswith('generate_plotly_figure') for row in native_exceptions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(raw, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'case': args.case, 'task': args.task, 'state': args.state, 'pass': args.pass_index, 'contract_pass': raw['contract_pass'], 'unhandled': raw['unhandled_exception'], 'guard_attempts': raw['guard_attempts']}), flush=True)
    return 0 if raw['unhandled_exception'] is None and raw['environment_integrity_pass'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
