import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from zipfile import ZipFile
from atlas.core import compare, load_catalogs, load_json
from atlas.catalog import search_remote
from atlas.extended import apply_review, make_bundle, verify_bundle, read_csv
from atlas.wizard import create_brief
from atlas.__main__ import render
from atlas.notices import NOTICE
BASE=Path(__file__).resolve().parents[1]/'examples'
class ExtendedTests(unittest.TestCase):
 def setUp(self):
  self.r=load_json(BASE/'requirements.json');self.items=load_catalogs([BASE/'catalog-primary.json'])
 def result(self,r=None,items=None):return compare(r or self.r,items or self.items)['results'][0]
 def test_license_conflict_blocks_pass(self):
  self.items[0][0]['license_observations']=[{'identifier':'OTHER'}]
  self.assertIn('license.conflict',self.result()['unknowns'])
 def test_review_requires_evidence(self):
  with self.assertRaises(ValueError):apply_review([self.items[0][0]],{'dataset_id':'candidate-complete'})
 def test_review_preserves_history_and_original(self):
  original=self.items[0][0]
  rev={'dataset_id':original['id'],'reviewer':'Test','reviewed_at':'2026-12-05','reason':'Document inspected','evidence_reference':'Local reference','changes':{'population':'Other'}}
  changed=apply_review([original],rev)[0]
  self.assertNotEqual(original['population'],changed['population'])
  self.assertEqual(changed['review_history'][0]['before']['population'],original['population'])
 def test_review_cannot_override_status(self):
  rev={'dataset_id':'candidate-complete','reviewer':'T','reviewed_at':'2026-12-05','reason':'r','evidence_reference':'e','changes':{'status':'pass'}}
  with self.assertRaises(ValueError):apply_review([self.items[0][0]],rev)
 def test_evidence_tampering(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'e.txt').write_text('changed')
   item=dict(self.items[0][0],csv='missing.csv',evidence_files=[{'path':'e.txt','sha256':'bad'}])
   x=self.result(items=[(item,p,'test')]);self.assertIn('evidence.0',x['failures'])
 def test_per_field_missing(self):
  r=copy.deepcopy(self.r);r['max_missing_rate']=1;r['fields']['quantity']['max_missing_rate']=0
  x=self.result(r, [self.items[1]])
  self.assertIn('field_missing.quantity',x['failures'])
 def test_observed_gap(self):
  r=dict(self.r,max_gap_days=5)
  self.assertIn('fit.gaps',self.result(r)['failures'])
 def test_group_minimum(self):
  r=dict(self.r,min_group_counts={'retail':100})
  self.assertIn('fit.group_count.retail',self.result(r)['failures'])
 def test_missing_unit_column(self):
  r=copy.deepcopy(self.r);r['fields']['quantity']['unit_field']='unit'
  self.assertIn('unit_values.quantity',self.result(r)['unknowns'])
 def test_wrong_unit_and_broken_relationship(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'main.csv').write_text('id,unit\nX,kg\n')
   (p/'parent.csv').write_text('id\nY\n')
   item=dict(self.items[0][0],csv='main.csv',tables={'parent':'parent.csv'})
   r=dict(self.r,fields={'id':{'type':'string','unit':'units','unit_field':'unit'}},primary_key='id')
   for k in ('date_field','available_field','prediction_field','group_field','required_groups','max_gap_days','min_group_counts'):r.pop(k,None)
   r['foreign_keys']=[{'field':'id','table':'parent','reference_field':'id'}]
   x=self.result(r,[(item,p,'test')])
   self.assertIn('unit_values.id',x['failures']);self.assertIn('quality.relationship.0',x['failures'])
 def test_missing_relationship_is_unknown(self):
  r=dict(self.r,foreign_keys=[{'field':'record_id','table':'parent','reference_field':'id'}])
  self.assertIn('quality.relationship.0',self.result(r)['unknowns'])
 def test_bundle_integrity_and_replay(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);original=compare(self.r,self.items);make_bundle(original,self.items,p/'replay.zip')
   self.assertGreater(verify_bundle(p/'replay.zip')['verified_files'],0)
   with ZipFile(p/'replay.zip') as z:z.extractall(p/'bundle')
   replay=compare(load_json(p/'bundle/requirements.json'),load_catalogs([p/'bundle/catalog.json']))
   self.assertEqual([(x['status'],x['checks'],x['profile']['sha256']) for x in original['results']],[(x['status'],x['checks'],x['profile']['sha256']) for x in replay['results']])
 def test_bundle_tampering(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'bad.zip'
   with ZipFile(p,'w') as z:z.writestr('x','changed');z.writestr('manifest.json',json.dumps({'x':'bad'}))
   with self.assertRaises(ValueError):verify_bundle(p)
 def test_catalog_pagination(self):
  calls=[]
  def fake(url):
   start=int(parse_qs(urlsplit(url).query)['start'][0]);calls.append(start)
   return {'success':True,'result':{'count':3,'results':[{'id':str(start),'title':'Source','organization':{'title':'Publisher'}}]}}
  x=search_remote('freight',limit=3,page_size=1,fetcher=fake)
  self.assertEqual(calls,[0,1,2]);self.assertEqual(x['returned'],3)
  self.assertNotIn('geographies',x['catalog'][0])
 def test_catalog_failure(self):
  with self.assertRaises(ValueError):search_remote('x',fetcher=lambda _: {'success':False})
 def test_catalog_repeated_page(self):
  with self.assertRaises(ValueError):search_remote('x',limit=3,page_size=1,fetcher=lambda _: {'success':True,'result':{'count':5,'results':[{'id':'same'}]}})
 def test_no_unknown_remote_provider(self):
  with self.assertRaises(ValueError):search_remote('x',provider='localhost')
 def test_notice_in_reports(self):
  r=compare(self.r,self.items)
  self.assertEqual(r['project_notice'],NOTICE)
  self.assertIn('FREE Community Evaluation Version',render(r));self.assertIn('statutory rights',render(r))
 def test_duplicate_json_keys(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'x.json';p.write_text('{"a":1,"a":2}')
   with self.assertRaises(ValueError):load_json(p)
 def test_wizard(self):
  answers=iter(['Question','Population','wholesale','NL','2026-12-05','2026-11-01','2026-12-01','id,event_date','string','date','id','event_date','CC0-1.0','10'])
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'requirements.json';create_brief(p,ask=lambda _:next(answers))
   self.assertEqual(load_json(p)['max_age_days'],10)
if __name__=='__main__':unittest.main()
