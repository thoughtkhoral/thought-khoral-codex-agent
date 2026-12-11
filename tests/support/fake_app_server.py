#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic external protocol executable; synthetic data only, no inference."""
import argparse, json, os, signal, subprocess, sys, time
parser = argparse.ArgumentParser()
parser.add_argument('--scenario', default='success')
parser.add_argument('--capture', required=True)
parser.add_argument('--version', action='store_true')
parser.add_argument('--persistent', action='store_true')
args, _ = parser.parse_known_args()
if args.version:
    print('codex-cli 0.160.0')
    sys.exit(0)

def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)

def response(request, value):
    result = {'id': request['id'], 'result': value}
    if args.scenario == 'timestamp_response':
        result['emittedAtMs'] = 1
    emit(result)

def note(method, params):
    if method == 'item/completed':
        params = {**params, 'completedAtMs': 2}
    emit({'method': method, 'params': params})

def turn(status='inProgress', items=None):
    return {'id': native_turn_id, 'items': items or [], 'status': status, 'error': None}

def model(id='model-a', name='gpt-6.1-sol'):
    return {'id': id, 'model': name, 'displayName': 'Synthetic model', 'description': 'Synthetic catalog', 'hidden': False, 'isDefault': True, 'defaultReasoningEffort': 'medium', 'supportedReasoningEfforts': [{'reasoningEffort': 'medium', 'description': 'Synthetic medium'}, {'reasoningEffort': 'high', 'description': 'Synthetic high'}]}
def startup_notifications():
    warning = {'method': 'configWarning', 'params': {'summary': 'Codex could not find bubblewrap on PATH. Install bubblewrap with your OS package manager. See the sandbox prerequisites: https://developers.openai.com/codex/concepts/sandboxing#prerequisites. Codex will use the bundled bubblewrap in the meantime.', 'details': None}, 'emittedAtMs': 1795440000000}
    remote = {'method': 'remoteControl/status/changed', 'params': {'installationId': 'synthetic-installation', 'serverName': 'synthetic-server', 'status': 'disabled'}, 'emittedAtMs': 1795440000001}
    variant = args.scenario.split(':')[-1]
    if variant == 'security_warning':
        warning['params']['summary'] = 'Sandbox security controls are unsupported'
    elif variant == 'warning_details':
        warning['params']['details'] = 'Unsupported security controls'
    elif variant == 'warning_path':
        warning['params']['path'] = '/synthetic/config.toml'
    elif variant == 'warning_type':
        warning['params']['summary'] = 42
    elif variant == 'warning_extra':
        warning['params']['securityDisabled'] = True
    elif variant in ('remote_connecting', 'remote_connected', 'remote_errored', 'remote_unknown'):
        remote['params']['status'] = variant.removeprefix('remote_')
    elif variant == 'remote_missing':
        del remote['params']['installationId']
    elif variant == 'remote_extra':
        remote['params']['extra'] = True
    elif variant == 'environment':
        remote['params']['environmentId'] = 'synthetic-environment'
    elif variant == 'timestamp_string':
        warning['emittedAtMs'] = '1795440000000'
    elif variant == 'timestamp_fraction':
        warning['emittedAtMs'] = 1.5
    elif variant == 'timestamp_null':
        warning['emittedAtMs'] = None
    elif variant == 'timestamp_overflow':
        warning['emittedAtMs'] = 9223372036854775808
    elif variant == 'extra_envelope':
        warning['extra'] = True
    elif variant == 'unknown':
        warning['method'] = 'unknown/notification'
    elif variant == 'unknown_without_timestamp':
        warning['method'] = 'unknown/notification'
        del warning['emittedAtMs']
    elif variant == 'timestamp_boolean':
        warning['emittedAtMs'] = True
    elif variant == 'warning_range':
        warning['params']['range'] = {'start': {'line': 1, 'character': 0}, 'end': {'line': 1, 'character': 1}}
    elif variant == 'client_request':
        warning['id'] = 'synthetic-client-request'
    elif variant == 'tool_request':
        warning.update({'id': 'synthetic-tool', 'method': 'item/tool/call'})
    elif variant == 'without_timestamp':
        del warning['emittedAtMs']
        del remote['emittedAtMs']
    elif variant == 'negative_timestamp':
        warning['emittedAtMs'] = -1
    emit(warning)
    emit(remote)

initialized = False
native_turn_id = 'turn-exact'
resume_usage = None
resuming = False
thread_id = 'thread-exact'
for line in sys.stdin:
    request = json.loads(line)
    with open(args.capture, 'a', encoding='utf-8') as stream:
        stream.write(json.dumps({'request': request, 'environment': {'operatorSecretPresent': 'TASK4_OPERATOR_SECRET' in os.environ, 'hasProviderKey': 'OPENAI_API_KEY' in os.environ}, 'pid': os.getpid()}) + '\n')
    method = request['method']
    params = request.get('params', {})
    if method == 'initialize':
        assert not initialized
        response(request, {'userAgent': 'codex-cli/0.160.0', 'codexHome': os.environ.get('CODEX_HOME', '/synthetic'), 'platformFamily': 'unix', 'platformOs': 'linux'})
    elif method == 'initialized':
        initialized = True
        if args.scenario.startswith('startup:'):
            startup_notifications()
    else:
        assert initialized
        if method == 'model/list':
            if params.get('cursor') is None:
                data = [model()]
                next_cursor = 'page-two'
                if args.scenario == 'duplicate_catalog':
                    data.append(model())
            else:
                assert params['cursor'] == 'page-two'
                data = [{**model('model-hidden', 'hidden-native'), 'hidden': True}, model('blocked', 'gpt-6-sol')]
                next_cursor = None
                if args.scenario == 'cycle_catalog':
                    next_cursor = 'page-two'
            response(request, {'data': data, 'nextCursor': next_cursor})
        elif method in ('thread/start', 'thread/resume'):
            resuming = method == 'thread/resume'
            if args.persistent:
                from pathlib import Path
                storage = Path(os.environ['CODEX_HOME']) / 'sessions'
                storage.mkdir(exist_ok=True)
                if method == 'thread/start':
                    thread_id = 'thread-' + str(os.getpid())
                    (storage / (thread_id + '.jsonl')).write_text('synthetic native history')
                elif not (storage / (params['threadId'] + '.jsonl')).is_file():
                    emit({'id':request['id'],'error':{'code':-32000,'message':'synthetic missing native file'}})
                    continue
            if method == 'thread/resume':
                thread_id = params['threadId']
                if args.scenario.startswith('resume_usage:'):
                    resume_usage = args.scenario.split(':')[1]
                if resume_usage != 'reused_turn':
                    native_turn_id = f'turn-resumed-{os.getpid()}'
            thread = {'id': thread_id, 'cliVersion': '0.160.0', 'createdAt': 1, 'updatedAt': 1, 'cwd': params['cwd'], 'ephemeral': False, 'modelProvider': 'openai', 'preview': '', 'projectId': None, 'sessionId': 'synthetic-session', 'source': 'appServer', 'status': {'type': 'idle'}, 'turns': []}
            response(request, {'thread': thread, 'model': params['model'], 'reasoningEffort': None if args.scenario == 'null_effort' else params['config']['model_reasoning_effort'], 'modelProvider': 'openai', 'approvalPolicy': 'never', 'approvalsReviewer': 'user', 'cwd': params['cwd'], 'sandbox': {'type': 'readOnly', 'networkAccess': False}})
        elif method == 'turn/start':
            if args.scenario == 'reused_historical_turn':
                context = json.loads(params['input'][0]['text'])['context']
                if context['baseRevision'] == 8:
                    native_turn_id = 'turn-exact'
            if args.scenario.startswith('feature_warning:'):
                variant = args.scenario.split(':')[1]
                message = ('Under-development features enabled: skip_host_skill_discovery. '
                           'Under-development features are incomplete and may behave unpredictably. '
                           'To suppress this warning, set `suppress_unstable_features_warning = true` '
                           f'in {os.environ["CODEX_HOME"]}/config.toml.')
                notice = {'message': message, 'threadId': thread_id}
                if variant == 'missing': del notice['threadId']
                if variant == 'null': notice['threadId'] = None
                if variant == 'foreign': notice['threadId'] = 'another-thread'
                if variant == 'extra': notice['extra'] = True
                if variant == 'path': notice['message'] = message.replace(os.environ['CODEX_HOME'], '/elsewhere')
                if variant == 'feature': notice['message'] = message.replace('skip_host_skill_discovery', 'other_feature')
                emit({'method': 'warning', 'params': notice, 'emittedAtMs': 1795440000000})
            if args.scenario == 'rpc_wrong_id':
                emit({'id': 999, 'result': {'turn': turn()}})
                continue
            if args.scenario == 'provider_denied':
                emit({'id':request['id'],'error':{'code':-32000,'message':'synthetic provider denial'}})
                continue
            if resume_usage:
                breakdown = {'totalTokens': 90, 'inputTokens': 80, 'outputTokens': 10,
                             'cachedInputTokens': 0, 'reasoningOutputTokens': 0}
                previous_usage = {
                    'threadId': 'wrong-thread' if resume_usage == 'wrong_thread' else thread_id,
                    'turnId': 'wrong-turn' if resume_usage == 'wrong_turn' else 'turn-exact',
                    'tokenUsage': {'last': breakdown, 'total': breakdown, 'modelContextWindow': 100},
                }
                if resume_usage == 'malformed':
                    previous_usage['tokenUsage'] = {}
                if resume_usage == 'old_reply':
                    note('item/completed', {'threadId': thread_id, 'turnId': 'turn-exact',
                                           'item': {'id': 'prior-answer', 'type': 'agentMessage',
                                                    'text': 'The previous answer.'}})
                elif resume_usage != 'late':
                    note('thread/tokenUsage/updated', previous_usage)
            response(request, {'turn': turn()})
            if resuming and args.scenario.startswith('model_warning:'):
                variant = args.scenario.split(':')[1]
                previous = 'gpt-6.1-sol' if variant != 'wrong_previous' else 'gpt-5.5'
                current = params['model'] if variant != 'wrong_current' else 'gpt-5.5'
                warning = {
                    'threadId': thread_id if variant != 'wrong_thread' else 'foreign-thread',
                    'message': (f'This session was recorded with model `{previous}` but is resuming with `{current}`. '
                                f'Consider switching back to `{previous}` as it may affect Codex performance.'),
                }
                if variant == 'extra':
                    warning['extra'] = True
                note('warning', warning)
            if resume_usage == 'late':
                note('thread/tokenUsage/updated', previous_usage)
            if args.scenario.startswith('turn_startup:'):
                startup_notifications()
            if args.scenario in ('hang', 'ignore_interrupt', 'descendant'):
                if args.scenario == 'descendant':
                    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
                    open(args.capture + '.child', 'w').write(str(child.pid))
                continue
            if args.scenario == 'early_exit':
                sys.exit(0)
            if args.scenario == 'malformed':
                print('{bad-json', flush=True)
                continue
            if args.scenario == 'duplicate_key':
                print('{"method":"turn/completed","method":"ignored","params":{}}', flush=True)
                continue
            if args.scenario == 'overflow':
                print('x' * 1048577, flush=True)
                continue
            if args.scenario == 'stderr_overflow':
                sys.stderr.write('x' * 4194305)
                sys.stderr.flush()
                continue
            if args.scenario == 'tool_request':
                emit({'id': 'tool-1', 'method': 'item/tool/call', 'params': {'threadId': thread_id, 'turnId': native_turn_id}})
                continue
            if args.scenario == 'approval':
                emit({'id': 'approval-1', 'method': 'item/commandExecution/requestApproval', 'params': {'threadId': thread_id, 'turnId': native_turn_id}})
                continue
            bound = 'wrong-thread' if args.scenario == 'wrong_thread' else thread_id
            notify = {'threadId': bound, 'turnId': 'wrong-turn' if args.scenario == 'wrong_turn' else native_turn_id}
            note('item/completed', {**notify, 'item': {'id': 'commentary-1', 'type': 'agentMessage', 'phase': 'commentary', 'text': 'Working privately'}})
            if args.scenario == 'delta_only':
                note('item/agentMessage/delta', {**notify, 'itemId': 'unfinished', 'delta': 'Not final'})
            elif args.scenario != 'commentary_only':
                message = {'id': 'final-1', 'type': 'agentMessage', 'text': 'Maya proposed green.'}
                if args.scenario != 'phase_missing':
                    message['phase'] = 'final_answer'
                if args.scenario == 'key_echo':
                    message['text'] = os.environ.get('OPENAI_API_KEY','missing-provider-key')
                if args.scenario == 'text_overflow':
                    message['text'] = 'é' * 32769
                note('item/completed', {**notify, 'item': message})
                if args.scenario == 'multiple_final':
                    note('item/completed', {**notify, 'item': {'id': 'final-2', 'type': 'agentMessage', 'phase': 'final_answer', 'text': 'Leo agreed.'}})
            if args.scenario in ('settings_switch', 'usage', 'reroute', 'compaction', 'wrong_reroute', 'unknown_reroute'):
                breakdown = {'totalTokens': 40, 'inputTokens': 30, 'outputTokens': 10, 'cachedInputTokens': 8, 'reasoningOutputTokens': 5}
                note('thread/tokenUsage/updated', {**notify, 'tokenUsage': {'last': breakdown, 'total': {**breakdown, 'totalTokens': 1000}, 'modelContextWindow': 100}})
                if args.scenario == 'settings_switch':
                    note('thread/settings/updated', {'threadId': thread_id, 'threadSettings': {'model': 'gpt-6-sol', 'modelProvider': 'openai', 'effort': 'medium', 'approvalPolicy': 'never', 'approvalsReviewer': 'user', 'cwd': params['cwd'], 'sandboxPolicy': {'type': 'readOnly', 'networkAccess': False}, 'collaborationMode': {'mode': 'default', 'settings': {'model': 'gpt-6-sol', 'reasoning_effort': 'medium', 'developer_instructions': None}}}})
                if args.scenario in ('reroute', 'wrong_reroute', 'unknown_reroute'):
                    note('model/rerouted', {**notify, 'turnId': 'wrong-turn' if args.scenario == 'wrong_reroute' else native_turn_id, 'fromModel': 'gpt-6.1-sol', 'toModel': 'unknown-unreviewed-model' if args.scenario == 'unknown_reroute' else 'gpt-6.1-sol', 'reason': 'highRiskCyberActivity'})
                if args.scenario == 'compaction':
                    note('thread/compacted', notify)
            if args.scenario == 'noise':
                note('item/reasoning/textDelta', {**notify, 'itemId': 'reason-1', 'contentIndex': 0, 'delta': 'Private reasoning'})
                note('item/reasoning/summaryTextDelta', {**notify, 'itemId': 'reason-1', 'summaryIndex': 0, 'delta': 'Private summary'})
                note('thread/status/changed', {'threadId': thread_id, 'status': {'type': 'active', 'activeFlags': []}})
            if args.scenario == 'incomplete':
                continue
            status = 'failed' if args.scenario == 'failed' else 'interrupted' if args.scenario == 'interrupted' else 'completed'
            final = turn(status)
            if status == 'failed':
                final['error'] = {'message': 'Synthetic failure', 'additionalDetails': None, 'codexErrorInfo': None}
            if args.scenario == 'delayed_success':
                import time
                time.sleep(0.5)
            if args.scenario.startswith('rate_limits:'):
                variant = args.scenario.split(':')[1]
                limits = dict.fromkeys(('limitName', 'normalModelSlug', 'primary', 'secondary',
                                        'credits', 'individualLimit', 'spendControlReached',
                                        'planType', 'rateLimitReachedType'))
                limits['limitId'] = 'codex'
                metadata = {'rateLimits': limits}
                if variant in ('full', 'nested_extra'):
                    limits['limitName'] = 'Synthetic private limit name'
                    limits['primary'] = {'usedPercent': 42, 'resetsAt': None, 'windowDurationMins': 300}
                    limits['credits'] = {'balance': 'Synthetic private balance', 'hasCredits': True, 'unlimited': False}
                if variant == 'nested_extra': limits['primary']['unexpected'] = True
                if variant == 'wrong_type': limits['limitId'] = 42
                if variant == 'snapshot_extra': limits['unexpected'] = True
                if variant == 'top_extra': metadata['unexpected'] = True
                if variant == 'request':
                    emit({'id': 29, 'method': 'account/rateLimits/updated', 'params': metadata})
                else:
                    emit({'method': 'account/rateLimits/updated', 'params': metadata,
                          'emittedAtMs': 1796843047558})
                if variant == 'failed_turn':
                    final = turn('failed')
                    final['error'] = {'message': 'Synthetic failure', 'additionalDetails': None, 'codexErrorInfo': None}
            note('turn/completed', {'threadId': bound, 'turn': final})
        elif method == 'turn/interrupt':
            assert params == {'threadId': thread_id, 'turnId': native_turn_id}
            if args.scenario != 'ignore_interrupt':
                response(request, {})
                note('turn/completed', {'threadId': thread_id, 'turn': turn('interrupted')})
        else:
            raise AssertionError('Unsupported fake request ' + method)
