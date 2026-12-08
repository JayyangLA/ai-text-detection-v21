"""Offline behavioral checks; mock outputs never enter experiment results."""
import sys
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import experiment as e
from common import config,read_jsonl

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        test_build=Path(__file__).resolve().parents[1]/'build/tests'
        test_build.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=test_build)
        self.root=Path(self.temp.name)
        self.root_patch=patch.object(e,'ROOT',self.root);self.root_patch.start()
        self.c=config();self.calls=[]
        self.task={'task_id':'unit','split':'dev','question':'Which planet has rings?', 'human_text':'PRIVATE_REFERENCE_NEVER_IN_ROLE_INPUT'}
        self.retrieval={'passages':[{'id':'p1','title':'Astronomy','text':'PRIVATE_EVIDENCE_RING_SYSTEM'}]}
        self.client=e.APIClient(self.c,self.root/'cache','dev',transport=self.transport,interval=0)

    def tearDown(self):
        self.root_patch.stop();self.temp.cleanup()

    def transport(self,url,**kwargs):
        payload=kwargs['json'];self.calls.append(payload)
        text='A useful answer about planets. '+str(len(self.calls))
        if payload.get('response_format'):
            text=json.dumps({'issues':[{'quote':'A useful answer about planets.','suggestion':'Specify which planet is being described.'}]})
        class Response:
            ok=True;status_code=200
            def json(self):
                return {'model':payload['model'],'id':'fixture','usage':{'prompt_tokens':100,'completion_tokens':10},'choices':[{'message':{'content':text},'finish_reason':'stop'}]}
        return Response()

    def test_six_calls_isolation_real_draft_communication_and_resume(self):
        rows=e.run_unit(self.client,self.task,self.retrieval,1729)
        self.assertEqual(len(self.calls),6)
        self.assertEqual({r['condition'] for r in rows},{'D','R','M','RM'})
        for i,p in enumerate(self.calls):
            msg=str(p['messages'])
            self.assertNotIn(self.task['human_text'],msg)
            self.assertEqual('PRIVATE_EVIDENCE_RING_SYSTEM' in msg,i>=3)
        self.assertIn(rows[0]['final_text'],self.calls[1]['messages'][1]['content'])
        self.assertIn('Specify which planet',self.calls[2]['messages'][1]['content'])
        self.assertIn('authoritative_length_check',self.calls[2]['messages'][1]['content'])
        resumed=e.run_unit(self.client,self.task,self.retrieval,1729)
        self.assertEqual(rows,resumed);self.assertEqual(len(self.calls),6)
        self.assertEqual(len(read_jsonl(self.client.ledger)),6)

    def test_cache_invalidated_by_actual_input_seed_and_model(self):
        msg=e.messages('original',[],'writer')
        self.client.request(self.task,'D','writer',1729,msg,[])
        self.client.request(self.task,'D','writer',2718,msg,[])
        self.client.request(self.task,'D','writer',1729,e.messages('changed',[],'writer'),[])
        self.c['model']['id']='different-date-model'
        self.client.request(self.task,'D','writer',1729,msg,[])
        self.assertEqual(len(self.calls),4)

    def test_failed_writer_skips_dependent_calls_and_does_not_retry_quality(self):
        def empty(url,**kw):
            response=self.transport(url,**kw)
            original=response.json
            def body():
                data=original();data['choices'][0]['message']['content']='';return data
            response.json=body;return response
        self.client.transport=empty
        rows=e.run_unit(self.client,self.task,self.retrieval,1729)
        self.assertEqual(len(self.calls),2)
        self.assertEqual([r['generation_status'] for r in rows],['empty','upstream_failure','empty','upstream_failure'])

    def test_budget_checked_before_network(self):
        self.c['budget_rmb']['development_limit']=0
        with self.assertRaisesRegex(RuntimeError,'Budget cap'):
            self.client.request(self.task,'D','writer',1729,e.messages('q',[],'writer'),[])
        self.assertEqual(self.calls,[])

    def test_invalid_and_capped_reviews_are_quarantined(self):
        from review_tools import validate_review
        for raw,finish in [('not-json','stop'),('{"issues":[]}', 'length')]:
            result=validate_review(raw,'short draft',finish)
            self.assertEqual(result['accepted_issues'],[])
            self.assertNotEqual(result['parse_status'],'valid')

    def test_fake_length_claim_and_unanchored_quote_cannot_reach_revision(self):
        from review_tools import validate_review,revision_feedback
        raw=json.dumps({'issues':[
            {'quote':'short draft','suggestion':'The draft exceeds 120 words.'},
            {'quote':'not in draft','suggestion':'Correct a date.'},
            {'quote':'short draft','suggestion':'Clarify the subject.'}]})
        result=validate_review(raw,'short draft')
        self.assertEqual(len(result['accepted_issues']),1)
        self.assertEqual(result['length_report']['word_count'],2)
        self.assertNotIn('exceeds',revision_feedback(result))

    def test_feedback_budget_is_enforced_without_cutting_a_sentence(self):
        from review_tools import validate_review
        result=validate_review(json.dumps({'issues':[{'quote':'draft','suggestion':'change '*90}]}),'draft')
        self.assertEqual(result['forwarded_word_count'],0)
        self.assertEqual(result['rejected_issues'][0]['reason'],'feedback_word_budget')

    def test_dependency_signature_tracks_real_curvature_implementation(self):
        from common import dependency_hashes
        self.assertIn('dependencies/shared/core.py',dependency_hashes())
        self.assertIn('dependencies/shared/retriever.py',dependency_hashes())

if __name__=='__main__':unittest.main()
