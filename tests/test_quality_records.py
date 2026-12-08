import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import quality
from material_data import quality_status

class QualityRecordsTests(unittest.TestCase):
    def setUp(self):
        test_temp=Path(__file__).resolve().parents[1]/'build/test_tmp'
        test_temp.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=test_temp);self.root=Path(self.temp.name)
        (self.root/'quality_review').mkdir();(self.root/'build').mkdir()
        self.rows=[];mapping=[]
        for c in ['D','R','M','RM']:
            r={'review_id':c,'answer':'answer '+c,'question':'question','human_reference':'reference',
               'disambiguated_questions':['question'],'available_source_passages':[],
               'relevance':None,'factual_support':None,'completeness':None,'annotator_id':'','evidence_notes':''}
            self.rows.append(r);mapping.append({'review_id':c,'task_id':'task','condition':c})
        self.write(self.root/'quality_review/blind_template.jsonl',self.rows)
        (self.root/'build/quality_mapping_private.json').write_text(json.dumps(mapping),encoding='utf8')
    def tearDown(self):self.temp.cleanup()
    def write(self,path,rows):path.write_text('\n'.join(json.dumps(r) for r in rows)+'\n',encoding='utf8')
    def run_summary(self,rows):
        path=self.root/'input.jsonl';self.write(path,rows)
        with patch.object(quality,'ROOT',self.root),patch.object(quality,'config',return_value={'selection_seed':1}),contextlib.redirect_stdout(io.StringIO()):quality.summarize(path)
        return json.loads((self.root/'results/human_quality.json').read_text(encoding='utf8'))
    def test_float_bool_and_blank_evidence_are_rejected(self):
        for value in [True,2.0,3]:
            rows=copy.deepcopy(self.rows);rows[0].update(relevance=value,annotator_id='tester',evidence_notes='source')
            with self.assertRaises(ValueError):self.run_summary(rows)
        rows=copy.deepcopy(self.rows);rows[0].update(relevance=2,annotator_id='tester',evidence_notes=' ')
        with self.assertRaises(ValueError):self.run_summary(rows)
    def test_altered_evidence_rejected(self):
        rows=copy.deepcopy(self.rows);rows[0]['human_reference']='altered'
        with self.assertRaises(ValueError):self.run_summary(rows)
    def test_uncertain_missing_and_paired_denominators(self):
        rows=copy.deepcopy(self.rows[:2]);rows[0].update(relevance=1,factual_support='uncertain',annotator_id='tester',evidence_notes='source')
        rows[1].update(relevance=2,annotator_id='tester',evidence_notes='source')
        q=self.run_summary(rows)
        self.assertEqual(q['conditions']['D']['factual_support']['rated_n'],0)
        self.assertEqual(q['conditions']['D']['factual_support']['uncertain_n'],1)
        self.assertEqual(q['conditions']['M']['relevance']['missing_rows'],40)
        self.assertEqual(q['paired_comparisons']['relevance']['R-D']['n_pairs'],1)
        self.assertEqual(q['paired_comparisons']['relevance']['R-D']['mean_difference'],1)
        self.assertEqual(q['paired_comparisons']['factual_support']['R-D']['n_pairs'],0)
        self.assertEqual(quality_status(self.root)['status'],'partial')
    def test_no_file_is_pending(self):self.assertEqual(quality_status(self.root)['status'],'pending')

if __name__=='__main__':unittest.main()
