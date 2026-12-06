"""Independently verify regenerated reports, HTML links, counts and documentation."""
import json
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from atlas import __version__
from atlas.core import digest
from atlas.notices import NOTICE
from atlas.benchmarks import SCENARIO_NAMES, SCENARIO_FILES


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.hrefs.extend(value for key, value in attrs if key == 'href')


def check_report(path):
    report = json.loads(path.read_text(encoding='utf-8'))
    require(report.get('project_notice') == NOTICE, 'Stale embedded project notice: ' + str(path))
    require(report['engine_version'] == __version__, 'Stale engine version: ' + str(path))
    require(report['requirements_sha256'] == digest(report['requirements']), 'Requirements hash mismatch')
    require(report['report_sha256'] == digest({k:v for k,v in report.items() if k != 'report_sha256'}), 'Report hash mismatch')
    require(report['as_of'] == report['requirements']['as_of'], 'Assessment dates disagree')
    page = path.with_suffix('.html').read_text(encoding='utf-8')
    for result in report['results']:
        checks = result['checks']
        require(len({c['code'] for c in checks}) == len(checks), 'Duplicate check codes')
        counts = {s: sum(c['status'] == s for c in checks) for s in ('pass', 'fail', 'unknown')}
        require(sum(counts.values()) == len(checks), 'Unrecognized check status')
        rate = round(100 * counts['pass'] / len(checks), 2)
        require(result['summary'] == {**counts, 'total': len(checks), 'pass_rate': rate}, 'Summary differs from check list')
        require(result['score'] == rate, 'Score differs from raw counts')
        failures = [c['code'] for c in checks if c['mandatory'] and c['status'] == 'fail']
        unknowns = [c['code'] for c in checks if c['mandatory'] and c['status'] == 'unknown']
        expected = 'excluded' if failures else ('review_required' if unknowns else 'meets_declared_checks')
        require(result['status'] == expected and result['failures'] == failures and result['unknowns'] == unknowns, 'Gate mismatch')
        require(sum(d['total'] for d in result['dimensions'].values()) == len(checks), 'Dimension denominator mismatch')
        for key, dimension in result['dimensions'].items():
            subset = [c for c in checks if c['dimension'] == key]
            for status in counts:
                require(dimension[status] == sum(c['status'] == status for c in subset), 'Dimension count mismatch')
            require(dimension['total'] == len(subset), 'Dimension size mismatch')
            expected_rate = round(100 * dimension['pass'] / len(subset), 2) if subset else None
            require(dimension['pass_rate'] == expected_rate, 'Dimension percentage mismatch')
        require(f'{counts["pass"]}/{len(checks)} checks passed' in page, 'HTML counts missing')
        require(f'{rate:.2f}%' in page, 'HTML percentage missing')
    return report


def check(root=ROOT):
    require((root / 'LICENSE').read_bytes() == (root / 'EVALUATION-LICENSE.md').read_bytes(), 'Licence mirror mismatch')
    require((root / 'DISCLAIMER.md').read_text(encoding='utf-8') == '# Project notice\n\n' + NOTICE, 'Disclaimer and report notice differ')
    index = root / 'output/benchmarks/index.html'
    parser = Links(); parser.feed(index.read_text(encoding='utf-8'))
    require(set(parser.hrefs) == {name+'/report.html' for name in SCENARIO_NAMES}, 'Index links do not match seven scenarios')
    candidates = 0
    for name in SCENARIO_NAMES:
        scenario = root / 'scenarios' / name
        require(SCENARIO_FILES <= {p.name for p in scenario.iterdir() if p.is_file()}, 'Incomplete fixture layout')
        path = index.parent / name / 'report.json'
        report = check_report(path)
        expected = json.loads((scenario / 'expected.json').read_text())
        require(set(expected) == {x['id'] for x in report['results']}, 'Scenario candidate set mismatch')
        for result in report['results']:
            require(result['status'] == expected[result['id']]['status'], 'Expected scenario gate differs')
            require(all(d['total'] for d in result['dimensions'].values()), 'Scenario did not exercise all dimensions')
        candidates += len(report['results'])
    require(candidates == 21, 'Expected 21 scenario candidates')
    pilot = check_report(root / 'output/report.json')
    scoring = (root / 'SCORING.md').read_text(encoding='utf-8')
    ids = {'candidate-complete': 'A', 'candidate-flawed': 'B', 'candidate-restricted': 'C', 'candidate-sample': 'D'}
    for result in pilot['results']:
        c = result['summary']
        row = f'| {ids[result["id"]]} | {c["pass"]} | {c["fail"]} | {c["unknown"]} | {c["total"]} | {result["score"]:.2f}% |'
        require(row in scoring, 'SCORING.md differs from generated pilot')
    reviewed = root / 'validation/reviewed/report.json'
    if reviewed.exists(): check_report(reviewed)
    print('Verified seven layouts, 21 candidates, pilot, report hashes, gate arithmetic, HTML values, index links and SCORING.md')


if __name__ == '__main__':
    check()
