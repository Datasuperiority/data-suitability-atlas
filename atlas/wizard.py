"""Guided local requirements entry, no network or AI account."""
import json
from datetime import date
from pathlib import Path
from .core import validate_requirements

def create_brief(output, ask=input):
    p=Path(output)
    if p.exists():raise ValueError('Output exists; choose a fresh path')
    def text(label,default=''):
        value=ask(label+(f' [{default}]' if default else '')+': ').strip() or default
        if not value:raise ValueError(label+' cannot be empty')
        return value
    r={}
    for key,label in [('question','Business question'),('population','Target population'),('industry','Industry'),('geography','Geography code')]:r[key]=text(label)
    r['as_of']=text('Assessment date YYYY-MM-DD',date.today().isoformat())
    r['period_start']=text('Required start YYYY-MM-DD')
    r['period_end']=text('Required end YYYY-MM-DD')
    names=[v.strip() for v in text('Required field names, comma separated').split(',')]
    if len(set(names))!=len(names) or not all(names):raise ValueError('Field names must be nonempty and unique')
    r['fields']={}
    for name in names:
        kind=text(f'Type of {name}: string, number or date','string')
        r['fields'][name]={'type':kind,'max_missing_rate':0}
    r['primary_key']=text('Primary key field')
    r['date_field']=text('Event date field')
    r['allowed_licenses']=[x.strip() for x in text('Licence IDs approved for this use, comma separated').split(',')]
    r['max_age_days']=int(text('Maximum data age in days','30'))
    r['max_missing_rate']=0;r['max_duplicate_rate']=0
    validate_requirements(r)
    p.write_text(json.dumps(r,indent=2),encoding='utf-8')
    print('Created '+str(p)+'. Review the brief; add optional coverage, units, relationships and leakage rules as needed.')
