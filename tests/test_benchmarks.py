import copy
import csv
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path
from atlas.core import compare, load_catalogs, load_json, summarize, DIMENSIONS, CALENDAR_DATE_NOTICE
from atlas.__main__ import render
from atlas.benchmarks import run
ROOT=Path(__file__).resolve().parents[1]
class BenchmarkTests(unittest.TestCase):
 def test_exact_fraction_and_unknown_denominator(self):
  checks=[{'status':'pass'}]*23+[{'status':'unknown'}]*3+[{'status':'fail'}]
  self.assertEqual(summarize(checks),{'pass':23,'fail':1,'unknown':3,'total':27,'pass_rate':85.19})
  self.assertIsNone(summarize([])['pass_rate'])
 def test_pilot_candidate_d_actual_counts(self):
  r=compare(load_json(ROOT/'examples/requirements.json'),load_catalogs([ROOT/'examples/catalog-secondary.json']))
  d=next(x for x in r['results'] if x['id']=='candidate-sample')
  self.assertEqual(d['summary'],{'pass':24,'fail':0,'unknown':3,'total':27,'pass_rate':88.89})
 def test_all_scenarios_dimensions_math_and_gates(self):
  paths=sorted((ROOT/'scenarios').glob('*/requirements.json'));self.assertEqual(len(paths),7)
  for path in paths:
   with self.subTest(scenario=path.parent.name):
    report=compare(load_json(path),load_catalogs([path.parent/'catalog.json']))
    expected=load_json(path.parent/'expected.json')
    for result in report['results']:
     self.assertEqual(result['status'],expected[result['id']]['status'])
     checks=result['checks'];n=len(checks);passed=sum(c['status']=='pass' for c in checks)
     self.assertEqual(result['score'],round(100*passed/n,2))
     self.assertEqual(set(result['dimensions']),set(DIMENSIONS))
     self.assertTrue(all(d['total']>0 for d in result['dimensions'].values()))
     self.assertEqual(sum(d['total'] for d in result['dimensions'].values()),n)
     self.assertEqual(len({c['code'] for c in checks}),n)
     if result['id']=='baseline':
      self.assertEqual(result['score'],100)
      self.assertEqual((date.fromisoformat(report['as_of'])-date.fromisoformat(result['profile']['observed_end'])).days,4)
 def test_high_percentage_does_not_override_license_gate(self):
  base=ROOT/'scenarios/07-water';r=compare(load_json(base/'requirements.json'),load_catalogs([base/'catalog.json']))
  c=next(x for x in r['results'] if x['id']=='challenge')
  self.assertGreater(c['score'],90);self.assertEqual(c['status'],'excluded')
 def test_ml_baseline_contains_same_day_control(self):
  base=ROOT/'scenarios/06-ml-leakage'
  with (base/'baseline.csv').open(newline='') as f:rows=list(csv.DictReader(f))
  controls=[row for row in rows if row['available_date']==row['prediction_date']]
  self.assertEqual([row['record_id'] for row in controls],['3'])
  self.assertEqual(controls[0]['available_date'],'2026-12-02')
  report=compare(load_json(base/'requirements.json'),load_catalogs([base/'catalog.json']))
  baseline=next(x for x in report['results'] if x['id']=='baseline')
  self.assertEqual(baseline['status'],'meets_declared_checks')
  self.assertEqual(next(c for c in baseline['checks'] if c['code']=='fit.leakage')['status'],'pass')
 def test_ml_availability_before_same_and_after_prediction(self):
  base=ROOT/'scenarios/06-ml-leakage';requirements=load_json(base/'requirements.json')
  with (base/'baseline.csv').open(newline='') as f:
   reader=csv.DictReader(f);columns=reader.fieldnames;original=list(reader)
  cases=[('2026-12-01','pass','meets_declared_checks',0),
         ('2026-12-02','pass','meets_declared_checks',0),
         ('2026-12-03','fail','excluded',1)]
  with tempfile.TemporaryDirectory() as td:
   target=Path(td);shutil.copyfile(base/'reference.csv',target/'reference.csv')
   item=copy.deepcopy(load_json(base/'catalog.json')[0]);item['csv']='control.csv'
   for available,check_status,verdict,leakage_rows in cases:
    with self.subTest(available_date=available):
     rows=copy.deepcopy(original);rows[-1]['available_date']=available
     with (target/'control.csv').open('w',newline='') as f:
      writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader();writer.writerows(rows)
     result=compare(requirements,[(item,target,'control')])['results'][0]
     check=next(c for c in result['checks'] if c['code']=='fit.leakage')
     self.assertEqual(check['status'],check_status)
     self.assertEqual(result['status'],verdict)
     self.assertEqual(result['profile']['leakage_rows'],leakage_rows)
     self.assertEqual(result['failures'],['fit.leakage'] if leakage_rows else [])
 def test_ml_calendar_date_notice_is_visible_before_collapsed_checks(self):
  base=ROOT/'scenarios/06-ml-leakage'
  report=compare(load_json(base/'requirements.json'),load_catalogs([base/'catalog.json']))
  for result in report['results']:
   with self.subTest(candidate=result['id']):
    check=next(c for c in result['checks'] if c['code']=='fit.leakage')
    self.assertIn('Calendar dates only.',check['message'])
    self.assertIn('before prediction within the same day',check['message'])
    single=copy.deepcopy(report);single['results']=[result]
    visible=render(single).split('<details>',1)[0]
    self.assertIn(CALENDAR_DATE_NOTICE,visible)
 def test_report_without_availability_rule_has_no_calendar_date_notice(self):
  base=ROOT/'scenarios/06-ml-leakage';requirements=load_json(base/'requirements.json')
  del requirements['available_field'];del requirements['prediction_field']
  report=compare(requirements,load_catalogs([base/'catalog.json']))
  self.assertNotIn('Calendar dates only.',render(report))
 def test_freshness_boundary_and_period_endpoints(self):
  base=ROOT/'scenarios/01-inventory';r=load_json(base/'requirements.json');items=load_catalogs([base/'catalog.json'])[:1]
  r['max_age_days']=4;self.assertEqual(compare(r,items)['results'][0]['status'],'meets_declared_checks')
  r['max_age_days']=3;self.assertIn('fit.freshness',compare(r,items)['results'][0]['failures'])
  r['period_end']='2026-12-02';self.assertIn('fit.period',compare(r,items)['results'][0]['failures'])
 def test_missing_and_future_dates(self):
  base=ROOT/'scenarios/01-inventory';r=load_json(base/'requirements.json')
  import csv
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);item=copy.deepcopy(load_json(base/'catalog.json')[0]);item['csv']='data.csv'
   for event in ('','2026-12-06'):
    with (base/'baseline.csv').open() as f:reader=csv.DictReader(f);cols=reader.fieldnames;rows=list(reader)
    for row in rows:row['event_date']=event
    with (p/'data.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
    result=compare(r,[(item,p,'test')])['results'][0]
    check=next(c for c in result['checks'] if c['code']=='fit.freshness')
    self.assertEqual(check['status'],'unknown' if not event else 'fail')
 def test_repeatable_suite_and_html_counts(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td);run(ROOT/'scenarios',out)
   before={p.relative_to(out):p.read_bytes() for p in out.rglob('*') if p.is_file()}
   run(ROOT/'scenarios',out)
   self.assertEqual(before,{p.relative_to(out):p.read_bytes() for p in out.rglob('*') if p.is_file()})
   for path in out.glob('*/report.json'):
    r=load_json(path);page=path.with_suffix('.html').read_text()
    self.assertIn('<head>',page);self.assertIn('<body>',page)
    for x in r['results']:
     self.assertIn(f'{x["summary"]["pass"]}/{x["summary"]["total"]} checks passed',page)
     self.assertIn(f'{x["score"]:.2f}%',page)
if __name__=='__main__':unittest.main()
