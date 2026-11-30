"""Integration tests for both engines behind the shared local origin."""
import http.client
import json
import threading

import pytest
from play import ClubServer


@pytest.fixture
def client():
    server = ClubServer(('127.0.0.1', 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    cookie = None

    def request(path, payload=None, extra=None):
        nonlocal cookie
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=15)
        headers = {'Content-Type': 'application/json'}
        if cookie:
            headers['Cookie'] = cookie
        headers.update(extra or {})
        connection.request('GET' if payload is None else 'POST', path,
                           None if payload is None else json.dumps(payload), headers)
        response = connection.getresponse()
        response_headers = dict(response.getheaders())
        if response.getheader('Set-Cookie'):
            cookie = response.getheader('Set-Cookie').split(';')[0]
        body = response.read()
        status = response.status
        connection.close()
        return status, response_headers, body

    yield request
    server.shutdown()
    server.server_close()
    thread.join()


def test_both_games_share_one_server(client):
    for path in ('/', '/club.js', '/club.css', '/caro/', '/caro/style.css', '/caro/game.js',
                 '/co-tuong/', '/co-tuong/style.css', '/co-tuong/app.js'):
        assert client(path)[0] == 200, path
    assert client('/caro')[1]['Location'] == '/caro/'
    assert client('/co-tuong')[1]['Location'] == '/co-tuong/'
    assert client('/co-tuong/../../pyproject.toml')[0] == 404


def test_caro_ai_and_xiangqi_sessions_are_independent(client):
    status, _, body = client('/caro/api/game', {'size': 3, 'moves': [], 'action': 'ai',
                                              'human': -1, 'difficulty': 'hard', 'seed': 7})
    assert status == 200
    caro = json.loads(body)
    assert caro['state']['remaining'] == 8
    assert caro['search']['move'] in range(9)
    status, headers, body = client('/co-tuong/api/state')
    assert status == 200
    assert headers['Set-Cookie'].startswith('boardclub-xiangqi=')
    assert 'Path=/co-tuong/' in headers['Set-Cookie']
    state = json.loads(body)
    assert state['moves'] == [] and len(state['board']) == 90
    for agent in ('minimax', 'mcts'):
        status, _, body = client('/co-tuong/api/new', {'mode': 'ai', 'human': -1,
                                                     'difficulty': 'easy', 'agent': agent})
        assert status == 200
        state = json.loads(body)
        status, _, body = client('/co-tuong/api/ai', {'revision': state['revision']})
        assert status == 200
        state = json.loads(body)
        assert len(state['moves']) == 1 and state['agent'] == agent
        assert state['analysis']['nodes'] > 0
    assert json.loads(client('/caro/api/game', {'size': 3, 'moves': [], 'action': 'state'})[2])['state']['remaining'] == 9


def test_shared_server_checks_host_and_origin(client):
    assert client('/', extra={'Host': 'untrusted.example'})[0] == 403
    assert client('/caro/api/game', {'size': 3}, {'Origin': 'https://untrusted.example'})[0] == 403
    assert client('/co-tuong/api/new', {'mode': 'local', 'human': 1, 'difficulty': 'easy'},
                  {'Origin': 'https://untrusted.example'})[0] == 403
