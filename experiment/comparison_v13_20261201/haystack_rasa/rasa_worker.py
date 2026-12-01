"""One exact-source Rasa task using actual SQL/memory persistence, no model."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import runpy
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--task', required=True)
    parser.add_argument('--state', choices=('fixed', 'buggy'), required=True)
    parser.add_argument('--pass-index', required=True, type=int)
    parser.add_argument('--frame', choices=('bank', 'live'), required=True)
    parser.add_argument('--request-label', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve every native receipt')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    catalog = json.loads((ROOT / 'CATALOG.json').read_text(encoding='utf-8'))
    case = next(c for c in catalog['cases'] if c['codebase'] == 'rasa')
    task = next(t for t in case['tasks'] if t['task_id'] == args.task)
    source = (ROOT / case['source_roots'][args.state]).resolve()
    guard = []
    bootstrap_processes = []
    bootstrap_phase = [True]
    def audit(event, values):
        if event == 'subprocess.Popen' and bootstrap_phase[0] and tuple(values[1]) == ('uname', '-p'):
            bootstrap_processes.append(['uname', '-p'])
            return
        if event in ('socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname', 'subprocess.Popen', 'os.system') or event.startswith('os.spawn'):
            guard.append(event)
            raise RuntimeError('External dispatch prohibited: ' + event)
    sys.addaudithook(audit)
    bootstrap_at = time.perf_counter()
    import platform
    import uuid
    platform_info = platform.uname()._asdict()
    bootstrap_phase[0] = False
    raw = {'case_id': case['case_id'], 'task_id': args.task, 'state': args.state,
           'pass_index': args.pass_index, 'frame': args.frame, 'request_label': args.request_label,
           'source_commit': case['commits'][args.state],
           'started_at_utc': datetime.now(timezone.utc).isoformat(),
           'bootstrap': {'python': sys.version, 'executable': sys.executable, 'pid': os.getpid(),
                         'platform': platform_info, 'read_only_processes': bootstrap_processes},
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
            if rel.startswith('rasa/'):
                name = frame.f_code.co_name
                if 'self' in frame.f_locals:
                    name = type(frame.f_locals['self']).__name__ + '.' + name
                elif isinstance(frame.f_locals.get('cls'), type):
                    name = frame.f_locals['cls'].__name__ + '.' + name
                traces[(rel, name)] += 1
    whole_at = time.perf_counter()
    try:
        sys.path.insert(0, str(source))
        import_at = time.perf_counter()
        import rasa
        import sqlite3
        import sqlalchemy as sa
        from rasa.core.tracker_store import SQLTrackerStore, InMemoryTrackerStore
        from rasa.shared.core.domain import Domain
        from rasa.shared.core.events import SessionStarted, UserUttered, BotUttered
        from rasa.shared.core.trackers import DialogueStateTracker
        raw['import_seconds'] = time.perf_counter() - import_at
        raw['startup_seconds'] = raw['import_seconds'] + (whole_at - bootstrap_at)
        raw['source_version'] = rasa.__version__
        raw['installed_rasa_distribution'] = importlib.metadata.version('rasa')
        raw['sqlite_version'] = sqlite3.sqlite_version
        raw['loaded_rasa_relative_path'] = Path(rasa.__file__).relative_to(source).as_posix()
        def events(specs):
            output = []
            for value in specs:
                if value['kind'] == 'session_started':
                    output.append(SessionStarted(timestamp=value['timestamp']))
                elif value['kind'] == 'user':
                    output.append(UserUttered(value['text'], {'name': value['intent']}, timestamp=value['timestamp']))
                else:
                    output.append(BotUttered(value['text'], timestamp=value['timestamp']))
            return output
        sql = []
        database = args.output.parent / (args.output.stem + '.sqlite')
        if database.exists():
            raise FileExistsError('Fresh task database required')
        sys.setprofile(profile)
        setup_at = time.perf_counter()
        domain = Domain.from_dict(case['domain'])
        if task['backend'] == 'memory':
            store = InMemoryTrackerStore(domain)
        else:
            store = SQLTrackerStore(domain, host='sqlite:///' + str(database))
            def query_trace(connection, cursor, statement, parameters, context, executemany):
                sql.append({'statement': statement, 'parameters': parameters, 'executemany': executemany})
            sa.event.listen(store.engine, 'before_cursor_execute', query_trace)
            if task['layout'] == 'indexed':
                with store.engine.begin() as connection:
                    connection.execute(sa.text(case['index_ddl']))
        tracker = None if task['empty_target'] else DialogueStateTracker.from_events(task['sender_id'], events(task['events']))
        foreign = case['foreign_sender']
        foreign_tracker = DialogueStateTracker.from_events(foreign['sender_id'], events(foreign['events']))
        raw['native_setup_seconds'] = time.perf_counter() - setup_at
        async def execute():
            if tracker is not None:
                await store.save(tracker)
            await store.save(foreign_tracker)
            return await store.retrieve(task['sender_id'])
        entry_at = time.perf_counter()
        try:
            actual = asyncio.run(execute())
        except Exception as exc:
            actual = None
            raw['target_exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        raw['elapsed_seconds'] = time.perf_counter() - entry_at
        sys.setprofile(None)
        raw['public_api_operations'] = {'tracker_store_constructor': 1, 'save': 1 if task['empty_target'] else 2, 'retrieve': 1}
        serialize_at = time.perf_counter()
        raw['output'] = {'tracker_is_none': actual is None,
                         'events': [event.as_dict() for event in actual.events] if actual else None,
                         'latest_user': actual.latest_message.text if actual else None,
                         'latest_bot': actual.latest_bot_utterance.text if actual else None}
        raw['response_serialization_seconds'] = time.perf_counter() - serialize_at
        feature_at = time.perf_counter()
        raw['observed_dependency_tokens'] = sorted({'code:' + path + '/' + name for path, name in traces})
        raw['production_call_trace'] = [{'path': path, 'function': name, 'calls': n} for (path, name), n in sorted(traces.items())]
        raw['feature_seconds'] = time.perf_counter() - feature_at
        checker_at = time.perf_counter()
        raw['checks'] = runpy.run_path(str(ROOT / 'contracts.py'))['rasa_checks'](task, raw)
        raw['contract_pass'] = bool(raw['checks']) and all(raw['checks'].values())
        raw['checker_seconds'] = time.perf_counter() - checker_at
        evidence_at = time.perf_counter()
        if task['backend'] == 'sql':
            with store.session_scope() as session:
                query = store._event_query(session, task['sender_id'], False)
                compiled = str(query.statement.compile(dialect=store.engine.dialect, compile_kwargs={'literal_binds': True}))
                raw['production_query'] = compiled
                raw['query_plan'] = [list(row) for row in session.execute(sa.text('EXPLAIN QUERY PLAN ' + compiled))]
                raw['database_rows'] = [{'id': row.id, 'sender_id': row.sender_id, 'timestamp': row.timestamp,
                                         'type_name': row.type_name, 'data': json.loads(row.data)}
                                        for row in session.query(store.SQLEvent).order_by(store.SQLEvent.id).all()]
            cleanup_at = time.perf_counter()
            store.engine.dispose()
            raw['native_cleanup_seconds'] = time.perf_counter() - cleanup_at
            raw['database_relative_path'] = database.relative_to(ROOT).as_posix()
            raw['database_sha256'] = sha(database)
        else:
            raw['native_memory_store_keys'] = sorted(store.store)
            raw['native_cleanup_seconds'] = 0.0
        raw['actual_sql_including_evidence'] = sql
        raw['research_evidence_seconds'] = max(0.0, time.perf_counter() - evidence_at - raw['native_cleanup_seconds'])
    except Exception as exc:
        raw['unhandled_exception'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        raw['contract_pass'] = False
    finally:
        sys.setprofile(None)
    hash_at = time.perf_counter()
    raw['executed_source_sha256'] = {path: sha(source / path) for path, name in traces}
    raw['installed_versions'] = {d.metadata.get('Name', str(d)): d.version for d in importlib.metadata.distributions()}
    raw['research_hash_seconds'] = time.perf_counter() - hash_at
    raw['guard_attempts'] = guard
    raw['worker_seconds'] = time.perf_counter() - whole_at
    raw['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    args.output.write_text(json.dumps(raw, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'case_id': case['case_id'], 'task_id': args.task, 'state': args.state,
                      'pass_index': args.pass_index, 'contract_pass': raw['contract_pass'],
                      'unhandled_exception': raw['unhandled_exception']}))


if __name__ == '__main__':
    main()
