"""Meaningful integration checks: official no-answer, span masks and overflow logic."""
import unittest
import numpy as np
from evaluate import Rows,postprocess_qa_predictions,official
class AdapterTests(unittest.TestCase):
 def test_normalization_and_partial_f1(self):
  self.assertEqual(official._compute_exact('The Eiffel Tower.','eiffel tower'),1)
  self.assertAlmostEqual(official._compute_f1('Eiffel Tower','Tower'),2/3)
  self.assertEqual(official._compute_exact('Paris',''),0)
 def test_question_tokens_masked_and_no_answer_threshold(self):
  examples=Rows([{'id':'x','context':'Paris'}]);features=[{'example_id':'x','offset_mapping':[None,None,(0,5),None]}]
  def predict(logit):return postprocess_qa_predictions(examples,features,(np.array([logit]),np.array([logit])),version_2_with_negative=True)['x']
  self.assertEqual(predict([0,99,5,-10]),'Paris') # high question token must not leak
  self.assertEqual(predict([6,99,5,-10]),'') # official null comparison
 def test_overflow_context_uses_best_span_and_minimum_null(self):
  examples=Rows([{'id':'x','context':'London Paris'}]);features=[{'example_id':'x','offset_mapping':[None,(0,6)]},{'example_id':'x','offset_mapping':[None,(7,12)]}]
  logits=np.array([[20,1],[0,5]])
  pred=postprocess_qa_predictions(examples,features,(logits,logits),version_2_with_negative=True)
  self.assertEqual(pred['x'],'Paris')
 def test_question_weighted_not_subquestion_pooled(self):
  data={'a':{'qa_pairs':[{'short_answers':['yes']}]},'b':{'qa_pairs':[{'short_answers':['no']},{'short_answers':['no']},{'short_answers':['no']}]}}
  scores=official.score_qa_accuracy({'a_0':'yes','b_0':'','b_1':'','b_2':''},data)
  self.assertEqual(scores['QA-EM'],50)
if __name__=='__main__':unittest.main()
