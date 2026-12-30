"""Tests of the MCP server: it speaks JSON-RPC over stdio and returns real data."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest

from common import ROOT

SERVER = ROOT / 'integrations' / 'mcp' / 'genealogia_pt_mcp.py'


def converse(requests: list[dict]) -> list[dict]:
    input_text = '\n'.join(json.dumps(p, ensure_ascii=False) for p in requests) + '\n'
    result = subprocess.run(
        [sys.executable, str(SERVER)],
        input=input_text.encode('utf-8'),
        capture_output=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr.decode('utf-8', 'replace'))
    responses = []
    for line in result.stdout.decode('utf-8').splitlines():
        line = line.strip()
        if line:
            responses.append(json.loads(line))
    return responses


class MCPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.responses = converse([
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
            {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call',
             'params': {'name': 'list_sources', 'arguments': {'region': 'Madeira'}}},
            {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call',
             'params': {'name': 'get_source', 'arguments': {'id': 'passaportes'}}},
            {'jsonrpc': '2.0', 'id': 5, 'method': 'resources/list'},
            {'jsonrpc': '2.0', 'id': 6, 'method': 'tools/call',
             'params': {'name': 'get_case', 'arguments': {'slug': 'oleiros'}}},
            {'jsonrpc': '2.0', 'id': 7, 'method': 'metodo/inexistente'},
        ])

    def response(self, request_id: int) -> dict:
        for r in self.responses:
            if r.get('id') == request_id:
                return r
        self.fail(f'no response for id {request_id}')

    def test_initialize(self):
        result = self.response(1)['result']
        self.assertEqual('genealogia-pt', result['serverInfo']['name'])
        self.assertIn('tools', result['capabilities'])
        self.assertTrue(result['protocolVersion'])

    def test_tools_list(self):
        tools_ = {f['name'] for f in self.response(2)['result']['tools']}
        for expected in ('list_sources', 'get_source', 'get_module', 'get_case'):
            with self.subTest(tool=expected):
                self.assertIn(expected, tools_)

    def test_list_sources_filters_by_region(self):
        text = self.response(3)['result']['content'][0]['text']
        self.assertIn('Madeira', text)
        self.assertNotIn('Arquivo Distrital de Beja', text)

    def test_get_source_returns_level_and_evidence(self):
        text = self.response(4)['result']['content'][0]['text']
        self.assertIn('Reading level', text)
        self.assertIn('What was checked', text)
        self.assertIn('passaporte', text.lower())

    def test_resources_list(self):
        resources = {r['uri'] for r in self.response(5)['result']['resources']}
        self.assertIn('genealogia://sources', resources)
        self.assertTrue(any(u.startswith('genealogia://metodo/') for u in resources))

    def test_get_case_returns_text(self):
        text = self.response(6)['result']['content'][0]['text']
        self.assertIn('Vale dos Pinheiros', text)

    def test_search_and_region_ignore_accents(self):
        def ask(name, arguments):
            return {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                    'params': {'name': name, 'arguments': arguments}}
        plain, accented, region, accented_region = (
            response['result']['content'][0]['text'].splitlines()[2:] for response in converse([
                ask('search_sources', {'term': 'evora'}), ask('search_sources', {'term': 'Évora'}),
                ask('list_sources', {'region': 'acores'}), ask('list_sources', {'region': 'Açores'})]))
        self.assertTrue(plain)
        self.assertEqual(accented, plain)
        self.assertTrue(region)
        self.assertEqual(accented_region, region)

    def test_unknown_method_returns_an_error(self):
        response = self.response(7)
        self.assertEqual(-32601, response['error']['code'])

    def test_invalid_json_does_not_crash(self):
        result = subprocess.run(
            [sys.executable, str(SERVER)],
            input=b'isto nao e json\n{"jsonrpc":"2.0","id":9,"method":"ping"}\n',
            capture_output=True, timeout=60,
        )
        self.assertEqual(0, result.returncode)
        lines = [json.loads(l) for l in result.stdout.decode('utf-8').splitlines() if l.strip()]
        self.assertEqual(-32700, lines[0]['error']['code'])
        self.assertEqual({}, lines[1]['result'])

    def test_valid_json_that_is_not_a_request_does_not_crash(self):
        responses = converse([
            [], 5,
            {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': ['list_sources']},
            {'jsonrpc': '2.0', 'method': 'notifications/cancelled', 'params': [1]},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'ping'},
        ])
        self.assertEqual([-32600, -32600, -32602],
                         [response['error']['code'] for response in responses[:3]])
        self.assertEqual([{'jsonrpc': '2.0', 'id': 2, 'result': {}}], responses[3:])


class PlannerIntegrationTests(unittest.TestCase):
    def test_read_only_plan(self):
        case = json.loads((ROOT / 'exemplos/pesquisa.json').read_text(encoding='utf-8'))
        response, = converse([{'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                               'params': {'name': 'plan_research', 'arguments': case}}])
        result = json.loads(response['result']['content'][0]['text'])
        self.assertEqual(result['check_next'], 'mother')
        self.assertEqual(result['candidates'][0]['candidate']['id'], 'B')


    def test_rejection_without_reason_or_date(self):
        case = json.loads((ROOT / 'exemplos/pesquisa.json').read_text(encoding='utf-8'))
        case['history'] = [{'status': 'rejected', 'query': 'A'}]
        response, = converse([{'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                               'params': {'name': 'plan_research', 'arguments': case}}])
        self.assertIn('error', response)


if __name__ == '__main__':
    unittest.main()
