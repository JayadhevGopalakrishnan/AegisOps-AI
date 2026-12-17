import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
import json
from agent import IncidentAgent, collect_candidates, recall_queries


def batch(*texts):
    return NS(results=[NS(text=t) for t in texts])


def response(text):
    return NS(choices=[NS(message=NS(content=text))])


class OutcomeRecallTests(unittest.TestCase):
    def setUp(self):
        self.memory, self.llm = Mock(), Mock()
        self.agent = IncidentAgent(self.memory, self.llm, 'demo', 'model')

    def test_queries_remove_case_id_and_preserve_symptoms(self):
        queries = recall_queries('INC-303 | checkout-worker | OOMKilled')
        self.assertEqual(len(queries), 3)
        for _, q in queries:
            self.assertIn('OOMKilled', q)
            self.assertNotIn('INC-303', q)
        self.assertNotIn('checkout-worker', queries[1][1])
        self.assertIn('checkout-worker', queries[2][1])

    def test_merge_both_outcomes_and_filter(self):
        self.memory.recall.side_effect = [batch('OOMKilled'), batch('INC-101 eviction restored; resolved'), batch('INC-202 restart failed', 'OOMKilled', 'Unrelated DB incident')]
        self.llm.chat.completions.create.side_effect = [response('{"accepted_ids":[1,2,3],"reason":"Relevant OOM outcomes"}'), response('Diagnosis')]
        r = self.agent.analyze('INC-303 | checkout-worker OOMKilled')
        self.assertEqual(self.memory.recall.call_count, 3)
        self.assertEqual(r['memory_audit']['retrieved_count'], 5)
        self.assertEqual(r['memory_audit']['duplicates_removed'], 1)
        self.assertEqual(r['memory_audit']['rejected_count'], 1)
        self.assertEqual(len(r['memory_audit']['recall_passes']), 3)
        payload=json.loads(self.llm.chat.completions.create.call_args.kwargs['messages'][1]['content'])
        self.assertEqual(payload['historical_evidence'], ['OOMKilled','INC-101 eviction restored; resolved','INC-202 restart failed'])

    def test_partial_recall_is_visible(self):
        self.memory.recall.side_effect = [batch('OOMKilled'), RuntimeError('provider down'), batch('restart failed')]
        self.llm.chat.completions.create.side_effect = [response('{"accepted_ids":[1,2],"reason":"Relevant"}'), response('Diagnosis')]
        r=self.agent.analyze('checkout-worker OOMKilled')
        self.assertEqual(r['memory_audit']['status'], 'validated_partial_recall')
        self.assertEqual(r['memory_audit']['recall_passes'][1]['status'],'failed')

    def test_all_recall_failed(self):
        self.memory.recall.side_effect = RuntimeError('provider down')
        self.llm.chat.completions.create.return_value = response('Diagnosis without history')
        r=self.agent.analyze('checkout-worker OOMKilled')
        self.assertEqual(r['memory_audit']['status'],'recall_incomplete')
        self.assertEqual(r['memories'],[])
        self.assertEqual(self.llm.chat.completions.create.call_count,1)

    def test_cap_per_pass(self):
        self.memory.recall.return_value = batch(*map(str, range(30)))
        raw, passes=collect_candidates(self.memory,'demo','OOMKilled')
        self.assertEqual(len(raw),72)
        self.assertEqual([p['count'] for p in passes],[24,24,24])

    def test_success_after_old_cutoff_is_available(self):
        self.memory.recall.side_effect = [batch('OOMKilled'), batch(*(['duplicate'] * 8), 'INC-101 resolved by restoring eviction'), batch('INC-202 restart failed')]
        raw, passes = collect_candidates(self.memory, 'demo', 'INC-303 | checkout-worker | OOMKilled')
        self.assertIn('INC-101 resolved by restoring eviction', raw)
        self.assertEqual(passes[1]['count'], 9)
        for call in self.memory.recall.call_args_list:
            self.assertEqual(call.kwargs['budget'], 'high')
            self.assertEqual(call.kwargs['max_tokens'], 4096)

if __name__=='__main__': unittest.main()
