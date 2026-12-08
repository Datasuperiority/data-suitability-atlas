"""Deterministically rebuild seven synthetic teaching scenarios. No external data."""
import csv
import json
from copy import deepcopy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
# Different questions, schemas, thresholds, reference tables and injected failures.
SPECS = [
 ('01-inventory','Inventory demand forecasting','wholesale','NL','Dutch wholesale orders','quantity','units','segment',['industrial','retail'],'Missing quantities bias demand estimates.','missing'),
 ('02-energy','Building energy baseline comparison','energy','DE','German commercial meter readings','consumption','kWh','building',['office','warehouse'],'Mixed energy units distort building comparisons.','unit'),
 ('03-maintenance','Machine maintenance signal selection','manufacturing','BE','Belgian factory sensor readings','vibration','mm/s','machine',['press','lathe'],'Unmatched machine identifiers break asset joins.','relation'),
 ('04-freight','Freight transit benchmark selection','logistics','FR','French carrier delivery records','transit','hours','route',['north','south'],'Stale events fail the monitoring window despite valid structure.','stale'),
 ('05-agent-retrieval','AI agent retrieval corpus selection','enterprise AI','EU','Synthetic enterprise document snapshots','length','tokens','collection',['manuals','policies'],'Incomplete transformation evidence prevents tracing agent knowledge.','lineage'),
 ('06-ml-leakage','ML training feature availability','machine learning','EU','Synthetic customer support prediction features','response_time','seconds','queue',['billing','technical'],'Features recorded after prediction time leak future information.','leakage'),
 ('07-water','Water sensor comparison for research','environment','ES','Spanish synthetic water monitoring readings','temperature','Celsius','station',['upstream','downstream'],'A disallowed reuse identifier blocks the proposed research workflow.','licence'),
]
def write_json(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def build():
 for slug,title,industry,geo,pop,value,unit,group,groups,problem,defect in SPECS:
  base=ROOT/'scenarios'/slug;base.mkdir(parents=True,exist_ok=True)
  fields={'record_id':{'type':'string'},'event_date':{'type':'date'},'available_date':{'type':'date'},'prediction_date':{'type':'date'},value:{'type':'number','min':0,'unit':unit,'unit_field':'measurement_unit','max_missing_rate':0},group:{'type':'string'}}
  r=dict(question=title+' — which candidate meets the declared brief?',industry=industry,geography=geo,population=pop,as_of='2026-12-05',period_start='2026-11-01',period_end='2026-12-01',max_age_days=7,max_gap_days=15,fields=fields,primary_key='record_id',date_field='event_date',available_field='available_date',prediction_field='prediction_date',group_field=group,required_groups=groups,min_group_counts={g:1 for g in groups},allowed_licenses=['CC0-1.0'],max_missing_rate=0,max_duplicate_rate=0,foreign_keys=[{'field':group,'table':'reference','reference_field':group}])
  rows=[dict(zip([*fields,'measurement_unit'],[str(i+1),day,day,'2026-12-02',str(10+i),groups[i%2],unit])) for i,day in enumerate(['2026-11-01','2026-11-16','2026-12-01'])]
  if defect=='leakage':
   # Equality is a calendar-date control, not evidence of within-day ordering.
   rows[-1]['available_date']=rows[-1]['prediction_date']
  def csvwrite(name,data,columns):
   with (base/name).open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=columns);w.writeheader();w.writerows(data)
  csvwrite('reference.csv',[{group:g} for g in groups],[group])
  csvwrite('baseline.csv',rows,[*fields,'measurement_unit'])
  bad=deepcopy(rows)
  if defect=='missing':bad[0][value]=''
  if defect=='unit':bad[0]['measurement_unit']='MWh'
  if defect=='relation':bad[0][group]='unknown-machine'
  if defect=='stale':
   for row in bad:row['event_date']=row['event_date'].replace('2026','2025')
  if defect=='leakage':bad[0]['available_date']='2026-12-03'
  csvwrite('challenge.csv',bad,[*fields,'measurement_unit'])
  item=dict(id='baseline',title=title+' — complete synthetic baseline',description=problem,industry=industry,population=pop,geographies=[geo],publisher='Datasuperiority synthetic fixtures',source='Locally constructed fictional records; not an external catalogue',collection_method='Deterministic teaching fixture',transformations='None; generated directly',license='CC0-1.0',license_evidence='Fictional licence assertion for evaluator testing; actual distribution governed by repository terms',restrictions=[],units={value:unit},scope='full',csv='baseline.csv',tables={'reference':'reference.csv'})
  challenge=deepcopy(item);challenge.update(id='challenge',title=title+' — '+defect+' challenge',csv='challenge.csv')
  expected='excluded';code={'missing':'field_missing.'+value,'unit':'unit_values.'+value,'relation':'quality.relationship.0','stale':'fit.freshness','lineage':'provenance.transformations','leakage':'fit.leakage','licence':'license.identifier'}[defect]
  if defect=='lineage':del challenge['transformations'];expected='review_required'
  if defect=='licence':challenge['license']='CUSTOM-NO-REUSE'
  review=deepcopy(item);review.update(id='unverified',title=title+' — sample with unresolved reuse',scope='sample',restrictions=['Terms need human review'])
  write_json(base/'requirements.json',r);write_json(base/'catalog.json',[item,challenge,review])
  write_json(base/'expected.json',{'baseline':{'status':'meets_declared_checks'},'challenge':{'status':expected,'check':code,'check_status':'unknown' if defect=='lineage' else 'fail'},'unverified':{'status':'review_required'}})
  (base/'README.md').write_text(f'# {title}\n\n{problem}\n\nSynthetic teaching benchmark, not industry validation. Region: {geo}; population: {pop}. The agent example checks document metadata, not retrieval accuracy or agent safety. The ML example checks explicit dates, not hidden leakage.\n\nAll seven dimensions are configured: full-file scope, per-field missingness, domain/date coverage, reuse evidence, lineage assertions, schema/key/reference joins, and declared/row-level units.\n\nBaseline must pass; challenge must be `{expected}` on `{code}`; unverified must require review. See expected.json. Dates are frozen at 2026-12-05: newest baseline event is 2026-12-01 (four days old); endpoint coverage does not prove continuity.\n\nRun from the repository root:\n\n```sh\npython -m atlas evaluate --requirements scenarios/{slug}/requirements.json --catalog scenarios/{slug}/catalog.json --output output/{slug}\n```\n',encoding='utf-8')
  if defect=='leakage':
   with (base/'README.md').open('a',encoding='utf-8') as f:
    f.write('\n## Calendar-date controls\n\n'
            '- Before prediction: baseline records 1 and 2 have earlier availability dates.\n'
            '- Same-day control: baseline record 3 has `available_date = prediction_date = 2026-12-02`. It passes the calendar-date comparison.\n'
            '- After prediction: challenge record 1 is available on `2026-12-03`, after prediction on `2026-12-02`, and fails `fit.leakage`. The challenge retains the same-day control in record 3.\n\n'
            '**Calendar dates only.** A passing result does not establish whether the feature was available before prediction within the same day. For example, availability at 15:00 is too late for a 09:00 prediction on that date, but these date-only inputs cannot distinguish that ordering. A separate timestamp-aware check is needed.\n\n'
            'The same-day control is part of the existing baseline, so the suite still contains seven workflows and 21 candidate evaluations. The HTML report displays the date-resolution limitation beside each result that includes `fit.leakage`, and the JSON check message carries the same notice.\n')
if __name__=='__main__':build()
