import tempfile
import unittest
from pathlib import Path
from atlas.core import compare, load_catalogs, load_json, discover, validate_requirements, profile
from atlas.__main__ import render
BASE=Path(__file__).resolve().parents[1]/'examples'
class AtlasTests(unittest.TestCase):
 def setUp(self):
  self.r=load_json(BASE/'requirements.json')
  self.items=load_catalogs([BASE/'catalog-primary.json',BASE/'catalog-secondary.json'])
 def results(self): return {x['id']:x for x in compare(self.r,self.items)['results']}
 def test_requirements_missing_question(self):
  del self.r['question']
  with self.assertRaises(ValueError): validate_requirements(self.r)
 def test_invalid_period(self):
  self.r['period_start']='2027-01-01'
  with self.assertRaises(ValueError): validate_requirements(self.r)
 def test_invalid_threshold(self):
  self.r['max_missing_rate']=1.1
  with self.assertRaises(ValueError): validate_requirements(self.r)
 def test_search_across_catalogs(self):
  x=discover(self.items,'inventory forecasting','wholesale','NL')
  self.assertEqual(len(x),4);self.assertEqual(len({i['catalog'] for i in x}),2)
 def test_search_filters(self):
  self.assertEqual(discover(self.items,geography='DE'),[])
  self.assertEqual(discover(self.items,query='nonexistent'),[])
 def test_duplicate_catalog_ids(self):
  with self.assertRaises(ValueError): load_catalogs([BASE/'catalog-primary.json']*2)
 def test_complete_fixture(self):
  x=self.results()['candidate-complete']
  self.assertEqual(x['status'],'meets_declared_checks');self.assertEqual(x['score'],100)
 def test_provenance_unknown(self): self.assertIn('provenance.collection_method',self.results()['candidate-sample']['unknowns'])
 def test_license_hard_exclusion(self):
  x=self.results()['candidate-restricted'];self.assertEqual(x['status'],'excluded');self.assertIn('license.identifier',x['failures'])
 def test_missing_license_evidence(self): self.assertIn('license.evidence',self.results()['candidate-sample']['unknowns'])
 def test_quality_defects(self):
  for code in ('quality.missing','quality.validity','quality.duplicates'):self.assertIn(code,self.results()['candidate-flawed']['failures'])
 def test_fit_defects(self):
  for code in ('fit.freshness','fit.period','fit.groups','fit.leakage'):self.assertIn(code,self.results()['candidate-flawed']['failures'])
 def test_sample_never_whole_dataset_pass(self):
  x=self.results()['candidate-sample'];self.assertEqual(x['status'],'review_required');self.assertIn('data.scope',x['unknowns'])
 def test_deterministic_reports(self):self.assertEqual(compare(self.r,self.items),compare(self.r,self.items))
 def test_changed_requirements_change_hash(self):
  a=compare(self.r,self.items)['report_sha256'];self.r['max_age_days']=20
  self.assertNotEqual(a,compare(self.r,self.items)['report_sha256'])
 def test_report_escapes_catalogue_text(self):
  self.items[0][0]['title']='<script>alert(1)</script>';h=render(compare(self.r,self.items))
  self.assertNotIn('<script>',h);self.assertIn('&lt;script&gt;',h)
 def test_no_path_traversal(self):
  self.items[0][0]['csv']='../pyproject.toml'
  self.assertIn('data.access',self.results()['candidate-complete']['unknowns'])
 def test_nonfinite_numbers(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'test.csv').write_text('record_id,event_date,available_date,prediction_date,quantity,segment\n1,2026-12-01,2026-12-02,2026-12-03,NaN,retail\n')
   self.assertEqual(profile(dict(self.items[0][0],csv='test.csv'),p,self.r)['invalid_cells'],1)
 def test_empty_data(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'test.csv').write_text('record_id\n')
   x=compare(self.r,[(dict(self.items[0][0],csv='test.csv'),p,'test')])['results'][0]
   self.assertIn('data.nonempty',x['failures'])
 def test_malformed_csv(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'test.csv').write_text('a,b\n1,2,3\n')
   with self.assertRaises(ValueError):profile(dict(csv='test.csv'),p,self.r)
if __name__=='__main__':unittest.main()
