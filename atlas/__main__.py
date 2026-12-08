import argparse
import html
import json
import tempfile
from pathlib import Path
from .core import load_json, load_catalogs, discover, compare, VERSION, CALENDAR_DATE_NOTICE

def render(report):
    esc = lambda v: html.escape(str(v), quote=True)
    cards = []
    for result in report['results']:
        counts = result['summary']
        checks = ''.join(f'<tr><th scope="row">{esc(c["code"])}</th><td class="{esc(c["status"])}">{esc(c["status"])}</td><td>{esc(c["message"])}</td></tr>' for c in result['checks'])
        dims = ''.join(f'<tr><th scope="row">{esc(d["label"])}</th><td>{d["pass"]}/{d["total"]}</td><td>{d["fail"]}</td><td>{d["unknown"]}</td></tr>' for d in result['dimensions'].values())
        reason = 'Excluded by mandatory failures: ' + ', '.join(result['failures']) if result['failures'] else ('Review required for missing or unresolved evidence: ' + ', '.join(result['unknowns']) if result['unknowns'] else 'All configured checks passed; this is not certification.')
        temporal_notice = f'<p class="lead">{esc(CALENDAR_DATE_NOTICE)}</p>' if any(c['code'] == 'fit.leakage' for c in result['checks']) else ''
        cards.append(f'<section><div class="tag">{esc(result["status"].replace("_", " "))}</div><h2>{esc(result["title"])}</h2><p><strong>{result["score"]:.2f}%</strong> · {counts["pass"]}/{counts["total"]} checks passed · {counts["fail"]} failed · {counts["unknown"]} unknown</p><p>{esc(reason)}</p>{temporal_notice}<p>{esc(result["profile"].get("rows", "unknown"))} rows inspected</p><div class="table-wrap"><table><caption>Seven evaluation dimensions — zero checks means not assessed</caption><thead><tr><th scope="col">Dimension</th><th scope="col">Passed / total</th><th scope="col">Failed</th><th scope="col">Unknown</th></tr></thead><tbody>{dims}</tbody></table></div><details><summary>Inspect individual checks and evidence</summary><div class="table-wrap"><table><caption>Auditable check results</caption><thead><tr><th scope="col">Check</th><th scope="col">Result</th><th scope="col">Evidence</th></tr></thead><tbody>{checks}</tbody></table></div></details></section>')
    limits = ''.join('<li>' + esc(x) + '</li>' for x in report['limitations'])
    from .notices import NOTICE
    notice_html = ''.join('<p>'+esc(paragraph)+'</p>' for paragraph in NOTICE.strip().split('\n\n'))
    question = esc(report['requirements']['question'])
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Data Suitability Atlas | Datasuperiority</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#081324;color:#eaf1fa;font:16px/1.6 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:48px 24px}.brand{letter-spacing:.18em;color:#82b5ec;font-size:12px}h1{font-size:clamp(34px,6vw,62px);line-height:1.05;max-width:750px}h2{font-size:24px}.lead{color:#bed0e5;max-width:760px}section{border:1px solid #2b405b;background:#102139;padding:24px;margin:20px 0;border-radius:12px}.tag{color:#e6c982;text-transform:uppercase;font-size:12px;letter-spacing:.1em}.table-wrap{overflow-x:auto}caption{text-align:left;color:#bed0e5}summary:focus-visible,a:focus-visible{outline:2px solid #82b5ec;outline-offset:4px}summary{cursor:pointer;color:#a6ceff}table{width:100%;border-collapse:collapse;font-size:13px;margin-top:18px}td,th{text-align:left;vertical-align:top;padding:10px;border-bottom:1px solid #31445d;overflow-wrap:anywhere}.pass{color:#8ce4c4}.fail{color:#ffa6a6}.unknown{color:#eed087}footer{color:#a7bbd1;font-size:13px}code{overflow-wrap:anywhere}a{color:#a6ceff}@media(max-width:600px){main{padding:24px 12px}section{padding:16px}td,th{padding:6px;font-size:11px}}
</style></head><body><main><div class="brand">DATASUPERIORITY / FREE COMMUNITY EVALUATION ''' + esc(report['engine_version']) + '''</div><h1>Data Suitability Atlas</h1><p class=tag>Free evaluation version · Feedback welcome · Under active development</p><p class="lead">From a business question to an inspectable dataset decision.</p>''' + f'<section><div class="tag">Decision brief · {esc(report["as_of"])}</div><h2>{question}</h2><p>Pass rate = passing checks ÷ all emitted checks × 100. Failed and unknown checks remain in the denominator. This is not a dimension-weighted score and percentages across different briefs are not directly comparable. Hard failures exclude a candidate. Missing evidence requires review. Scores never override these gates. Passing the declared checks is not proof of fitness for every use.</p></section>' + ''.join(cards) + f'<section><h2>Scope and uncertainty</h2><ul>{limits}</ul></section><section><h2>Free-version notice and disclaimer</h2>{notice_html}</section><footer>Report SHA-256: <code>{esc(report["report_sha256"])}</code><p>The default example uses fictional teaching fixtures. Imported third-party material retains its own terms. See the dataset evidence for provenance.</p></footer></main></body></html>'

def main():
    parser = argparse.ArgumentParser(description='Data Suitability Atlas — FREE community evaluation')
    sub = parser.add_subparsers(dest='command', required=True)
    search = sub.add_parser('search')
    search.add_argument('--catalog', nargs='+', required=True)
    search.add_argument('--query', default='')
    search.add_argument('--industry', default='')
    search.add_argument('--geography', default='')
    run = sub.add_parser('evaluate')
    run.add_argument('--catalog', nargs='+', required=True)
    run.add_argument('--requirements', required=True)
    run.add_argument('--output', default='output')
    run.add_argument('--bundle', action='store_true', help='Include complete input data in a replay ZIP')
    remote = sub.add_parser('discover')
    remote.add_argument('--query', required=True)
    remote.add_argument('--limit', type=int, default=20)
    remote.add_argument('--output', default='discovered')
    rev = sub.add_parser('review')
    rev.add_argument('--catalog', required=True)
    rev.add_argument('--review', required=True)
    rev.add_argument('--output', required=True)
    verify = sub.add_parser('verify-bundle')
    verify.add_argument('file')
    init = sub.add_parser('init')
    init.add_argument('--output', default='requirements.json')
    sub.add_parser('demo')
    benchmarks = sub.add_parser('benchmarks')
    benchmarks.add_argument('--output', default='output/benchmarks')
    args = parser.parse_args()
    try:
        if args.command == 'benchmarks':
            from .benchmarks import run
            run(Path(__file__).resolve().parents[1] / 'scenarios', Path(args.output))
            return
        if args.command == 'init':
            from .wizard import create_brief
            create_brief(args.output)
            return
        if args.command == 'discover':
            from .catalog import search_remote
            data=search_remote(args.query,limit=args.limit)
            out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
            (out/'catalog.json').write_text(json.dumps(data['catalog'],indent=2),encoding='utf-8')
            (out/'retrieval.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
            print(f'Retrieved {data["returned"]} candidate metadata records; no data files downloaded. Complete evidence review before evaluation.')
            return
        if args.command == 'review':
            from .extended import apply_review
            output=Path(args.output)
            if output.resolve()==Path(args.catalog).resolve():raise ValueError('Write review to a new file to preserve original evidence')
            if output.resolve().parent!=Path(args.catalog).resolve().parent:raise ValueError('Reviewed catalogue must remain in the same directory to preserve relative data paths')
            reviewed=apply_review(load_json(args.catalog),load_json(args.review))
            with output.open('x', encoding='utf-8') as stream:
                stream.write(json.dumps(reviewed,indent=2))
            print('Saved reviewed catalogue with change history; checks will be recomputed, not overridden.')
            return
        if args.command == 'verify-bundle':
            from .extended import verify_bundle
            print(json.dumps(verify_bundle(args.file),indent=2));return
        if args.command == 'demo':
            root=Path(__file__).resolve().parents[1]
            args.catalog=[str(root/'examples/catalog-primary.json'),str(root/'examples/catalog-secondary.json')]
            args.requirements=str(root/'examples/requirements.json');args.output='output';args.bundle=True
        items = load_catalogs(args.catalog)
        if args.command == 'search':
            print(json.dumps(discover(items,args.query,args.industry,args.geography),indent=2))
        else:
            report = compare(load_json(args.requirements), items)
            out = Path(args.output);out.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=out, prefix='atlas-') as staged:
                stage = Path(staged)
                (stage/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
                (stage/'report.html').write_text(render(report),encoding='utf-8')
                if args.bundle:
                    from .extended import make_bundle
                    make_bundle(report, items, stage/'replay-bundle.zip')
                    (stage/'replay-bundle.zip').replace(out/'replay-bundle.zip')
                else:
                    (out/'replay-bundle.zip').unlink(missing_ok=True)
                (stage/'report.html').replace(out/'report.html')
                (stage/'report.json').replace(out/'report.json')
            print(f'Created {out / "report.html"} and {out / "report.json"}')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))

if __name__ == '__main__':
    main()
