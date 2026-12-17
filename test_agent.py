import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
from agent import IncidentAgent, unique_candidates, parse_gate


def response(text):
    return NS(choices=[NS(message=NS(content=text))])


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.memory = Mock()
        self.llm = Mock()
        self.memory.recall.return_value = NS(results=[NS(text='INC-101: cache eviction disabled')])
        self.llm.chat.completions.create.return_value = response('Check cache eviction')
        self.agent = IncidentAgent(self.memory, self.llm, 'demo', 'model')

    def test_baseline_no_recall(self):
        result = self.agent.analyze('OOMKilled', False)
        self.memory.recall.assert_not_called()
        self.assertEqual(result['memories'], [])
        self.assertEqual(result['memory_audit']['status'], 'disabled')
        self.assertEqual(self.llm.chat.completions.create.call_count, 1)

    def test_accepted_evidence_sent_to_diagnosis(self):
        self.llm.chat.completions.create.side_effect = [response('{"accepted_ids":[1],"reason":"Matching OOM"}'), response('Check cache eviction')]
        result = self.agent.analyze('OOMKilled cache growth', True)
        self.assertIn('INC-101', result['memories'][0])
        self.assertEqual(result['memory_audit']['accepted_count'], 1)
        payload = json.loads(self.llm.chat.completions.create.call_args.kwargs['messages'][1]['content'])
        self.assertEqual(payload['historical_evidence'], result['memories'])

    def test_rejected_evidence_never_sent_to_diagnosis(self):
        self.llm.chat.completions.create.side_effect = [response('{"accepted_ids":[],"reason":"Database connection refused, no OOM"}'), response('Check PostgreSQL')]
        result = self.agent.analyze('PostgreSQL connection refused; no cache anomalies', True)
        self.assertEqual(result['memories'], [])
        self.assertEqual(result['memory_audit']['rejected_count'], 1)
        self.assertEqual(result['memory_audit']['status'], 'validated')
        payload = json.loads(self.llm.chat.completions.create.call_args.kwargs['messages'][1]['content'])
        self.assertEqual(payload['historical_evidence'], [])
        self.assertNotIn('INC-101', json.dumps(payload))

    def test_invalid_gate_fails_closed(self):
        self.llm.chat.completions.create.side_effect = [response('{"accepted_ids":[99],"reason":"bad id"}'), response('Baseline diagnosis')]
        result = self.agent.analyze('OOMKilled', True)
        self.assertEqual(result['memories'], [])
        self.assertEqual(result['memory_audit']['status'], 'validation_failed')
        self.assertEqual(result['memory_audit']['rejected_count'], 1)

    def test_empty_recall_skips_classifier(self):
        self.memory.recall.return_value = NS(results=[])
        result = self.agent.analyze('OOMKilled', True)
        self.assertEqual(result['memory_audit']['status'], 'no_candidates')
        self.assertEqual(self.llm.chat.completions.create.call_count, 1)

    def test_duplicate_removal_preserves_richer_statement(self):
        self.assertEqual(unique_candidates(['Fact.', 'Fact. | When: 2026-12-17', 'fact.']), ['Fact. | When: 2026-12-17'])

    def test_boolean_id_not_valid(self):
        with self.assertRaises(ValueError):
            parse_gate('{"accepted_ids":[true],"reason":"x"}', 1)

    def test_feedback_retention(self):
        self.agent.learn('INC-101', 'OOMKilled', 'cache', 'eviction', 'resolved')
        self.assertIn('Observed outcome: resolved', self.memory.retain.call_args.kwargs['content'])

    def test_failed_feedback_retention(self):
        self.agent.learn('INC-102', 'OOMKilled', 'cache', 'increase limits', 'failed')
        self.assertIn('Observed outcome: failed', self.memory.retain.call_args.kwargs['content'])

    def test_invalid_outcome(self):
        with self.assertRaises(ValueError):
            self.agent.learn('1', 'x', 'y', 'z', 'unknown')
        self.memory.retain.assert_not_called()


if __name__ == '__main__':
    unittest.main()
