"""Offline scenario runner. Outcomes are independently declared in fixtures."""
import html
import json
from pathlib import Path
from .core import compare, load_json, load_catalogs, VERSION

SCENARIO_NAMES = (
    "01-inventory", "02-energy", "03-maintenance", "04-freight",
    "05-agent-retrieval", "06-ml-leakage", "07-water",
)
SCENARIO_FILES = {"baseline.csv", "challenge.csv", "reference.csv", "catalog.json",
                  "requirements.json", "expected.json", "README.md"}

def run(root, output):
    from .__main__ import render
    root = Path(root)
    if not root.is_dir() or {p.name for p in root.iterdir() if p.is_dir()} != set(SCENARIO_NAMES):
        raise ValueError('Scenario root must contain exactly the seven named scenario directories; run from the source checkout')
    results=[]
    for name in SCENARIO_NAMES:
        path = root / name / 'requirements.json'
        if not SCENARIO_FILES <= {p.name for p in path.parent.iterdir() if p.is_file()}:
            raise ValueError('Incomplete scenario layout: ' + path.parent.name)
        report=compare(load_json(path),load_catalogs([path.parent/'catalog.json']))
        expected=load_json(path.parent/'expected.json')
        if not isinstance(expected, dict) or set(expected) != {item['id'] for item in report['results']}:
            raise ValueError('Expected candidate set differs from actual results: ' + path.parent.name)
        for item in report['results']:
            exp=expected[item['id']]
            if not isinstance(exp, dict) or exp.get('status') not in ('excluded', 'review_required', 'meets_declared_checks'):
                raise ValueError('Invalid expected outcome')
            if item['status'] != exp['status']: raise ValueError(f'{path.parent.name}: unexpected verdict for {item["id"]}')
            if 'check' in exp and not any(c['code']==exp['check'] and c['status']==exp['check_status'] for c in item['checks']):
                raise ValueError('Expected challenge check did not trigger')
        results.append((path.parent.name,report))
    output.mkdir(parents=True, exist_ok=True)
    for slug, report in results:
        target=output/slug;target.mkdir(exist_ok=True)
        (target/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        (target/'report.html').write_text(render(report),encoding='utf-8')
    sections=[]
    for slug,report in results:
        sections.append('<section><h2>'+html.escape(report['requirements']['question'])+'</h2><p>Synthetic benchmark · '+html.escape(report['requirements']['geography'])+'</p>')
        for item in report['results']:
            c=item['summary'];sections.append(f'<p>{html.escape(item["id"])}: <strong>{html.escape(item["status"])}</strong> · {c["pass"]}/{c["total"]} = {item["score"]:.2f}% · {c["fail"]} failed · {c["unknown"]} unknown</p>')
        sections.append(f'<p><a href="{slug}/report.html">Inspect full report and seven dimensions</a></p></section>')
    from .notices import NOTICE
    dates = ', '.join(sorted({report['as_of'] for _, report in results}))
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Seven workflows | Data Suitability Atlas</title><style>body{background:#081324;color:#eaf1fa;font:16px/1.6 system-ui;margin:0}main{max-width:1000px;margin:auto;padding:32px}section{background:#102139;padding:24px;margin:20px 0;border-radius:12px}a{color:#a6ceff}h1{font-size:42px}pre{white-space:pre-wrap}</style></head><body><main><p>DATASUPERIORITY · FREE COMMUNITY EVALUATION '+html.escape(VERSION)+'</p><h1>Seven problems. Inspectable decisions.</h1><p>All scenarios are synthetic teaching examples, evaluated as of '+html.escape(dates)+'. They are separate workflows using one shared evaluation engine. They do not establish real-world model performance or legal clearance.</p><p>Percentage = pass / (pass + fail + unknown). A mandatory failure excludes; otherwise an unknown requires review. Different briefs can emit different checks: do not rank datasets across scenarios by percentage.</p>'+''.join(sections)+'<section><h2>Free-version notice and disclaimer</h2><pre>'+html.escape(NOTICE)+'</pre></section></main></body></html>'
    (output/'index.html').write_text(page,encoding='utf-8')
    print(f"Validated {len(results)} workflows / {sum(len(r['results']) for _, r in results)} candidates; wrote {output / 'index.html'}")
