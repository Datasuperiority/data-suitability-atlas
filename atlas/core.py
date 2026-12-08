import csv
import hashlib
import json
import math
from datetime import date
from pathlib import Path

from . import __version__ as VERSION
from .validation import validate_requirements, validate_item, validate_catalog, calendar_date
from .extended import read_csv_snapshot, extra_checks, local_path
PROVENANCE = ('publisher', 'source', 'collection_method', 'transformations')
CALENDAR_DATE_NOTICE = ('Calendar dates only. A passing result does not establish whether the feature '
                        'was available before prediction within the same day.')

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def load_json(path):
    p = Path(path)
    if p.stat().st_size > 5_000_000: raise ValueError('JSON input exceeds 5 MB limit')
    def pairs(values):
        out = {}
        for k,v in values:
            if k in out: raise ValueError('Duplicate JSON key: '+k)
            out[k] = v
        return out
    def bad(v): raise ValueError('Nonfinite JSON number: '+v)
    def finite_float(v):
        parsed = float(v)
        if not math.isfinite(parsed): raise ValueError('Nonfinite JSON number: '+v)
        return parsed
    return json.loads(p.read_text(encoding='utf-8'), object_pairs_hook=pairs, parse_constant=bad, parse_float=finite_float)

def load_catalogs(paths):
    out, seen = [], set()
    for path in paths:
        path = Path(path).resolve()
        for item in validate_catalog(load_json(path)):
            if not isinstance(item.get('id'), str) or not item['id'] or item['id'] in seen:
                raise ValueError('Dataset IDs must be nonempty and globally unique')
            seen.add(item['id'])
            out.append((item, path.parent, path.name))
    return out

def discover(items, query='', industry='', geography=''):
    tokens = query.casefold().split()
    found = []
    for item, base, catalog in items:
        text = ' '.join(str(item.get(k, '')) for k in ('title', 'description', 'tags')).casefold()
        if industry and (item.get('industry') or '').casefold() != industry.casefold():
            continue
        if geography and geography not in (item.get('geographies') or []):
            continue
        matches = [t for t in tokens if t in text]
        if tokens and len(matches) != len(tokens):
            continue
        found.append({'id': item['id'], 'title': item.get('title', item['id']), 'catalog': catalog,
                      'matched_terms': matches, 'reason': 'All query terms matched title/description/tags; supplied filters matched.'})
    return sorted(found, key=lambda x: x['id'])

def profile(item, base, r, snapshot=None):
    # Catalogue files are local, but cannot read outside their directory tree.
    raw_path = item.get('csv')
    if not raw_path:
        raise ValueError('No local CSV supplied')
    path = local_path(base, raw_path)
    cols, rows, content_hash = snapshot if snapshot is not None else read_csv_snapshot(path)
    missing_columns = sorted(set(r['fields']) - set(cols))
    missing = invalid = duplicate = leakage = date_errors = missing_keys = 0
    missing_by_field = {name: 0 for name in r['fields']}
    invalid_by_field = {name: 0 for name in r['fields']}
    seen, periods, groups = set(), [], set()
    for row in rows:
        for name, spec in r['fields'].items():
            value = row.get(name, '').strip()
            if not value:
                missing += 1
                missing_by_field[name] += 1
                continue
            try:
                if spec['type'] == 'number':
                    parsed = float(value)
                    if not math.isfinite(parsed) or ('min' in spec and parsed < spec['min']) or ('max' in spec and parsed > spec['max']):
                        raise ValueError()
                if spec['type'] == 'date':
                    calendar_date(value)
                if 'allowed' in spec and value not in spec['allowed']:
                    raise ValueError()
            except (ValueError, TypeError):
                invalid += 1
                invalid_by_field[name] += 1
        pk = r.get('primary_key')
        identity = row.get(pk, '').strip() if pk else tuple(sorted(row.items()))
        if pk and not identity: missing_keys += 1
        if identity:
            duplicate += identity in seen
            seen.add(identity)
        if r.get('date_field'):
            try:
                periods.append(calendar_date(row.get(r['date_field'], '').strip()))
            except ValueError:
                date_errors += 1
        if r.get('group_field'):
            groups.add(row.get(r['group_field'], '').strip())
        if r.get('available_field'):
            try:
                available = calendar_date(row.get(r['available_field'], '').strip())
                prediction = calendar_date(row.get(r['prediction_field'], '').strip())
                leakage += available > prediction
            except ValueError:
                date_errors += 1
    n = len(rows)
    total = n * len(r['fields'])
    return {'rows': n, 'scope': item.get('scope', 'unknown'), 'sha256': content_hash,
            'missing_columns': missing_columns, 'missing_cells': missing, 'missing_by_field': missing_by_field,
            'invalid_cells': invalid, 'invalid_by_field': invalid_by_field, 'duplicates': duplicate, 'missing_primary_keys': missing_keys,
            'missing_rate': missing / total if total else 1, 'duplicate_rate': duplicate / n if n else 1,
            'leakage_rows': leakage, 'date_errors': date_errors,
            'observed_start': min(periods).isoformat() if periods else None,
            'observed_end': max(periods).isoformat() if periods else None,
            'missing_groups': sorted(set(r.get('required_groups', [])) - groups)}

DIMENSIONS = {
    'scope': 'Data scope and existence',
    'missingness': 'Field missingness',
    'fit': 'Domain and temporal fit',
    'licensing': 'Licensing and reuse evidence',
    'provenance': 'Provenance and lineage',
    'structure': 'Structural and relational quality',
    'units': 'Unit consistency',
}

def dimension(code):
    if code.startswith('data.'): return 'scope'
    if code == 'quality.missing' or code.startswith('field_missing.'): return 'missingness'
    if code.startswith('fit.'): return 'fit'
    if code.startswith('license.'): return 'licensing'
    if code.startswith(('provenance.', 'evidence.')): return 'provenance'
    if code.startswith('quality.'): return 'structure'
    if code.startswith(('unit.', 'unit_values.')): return 'units'
    raise ValueError('Unmapped check: ' + code)

def summarize(checks):
    if any(c.get('status') not in ('pass', 'fail', 'unknown') for c in checks):
        raise ValueError('Unknown check status')
    counts = {status: sum(c['status'] == status for c in checks) for status in ('pass', 'fail', 'unknown')}
    total = len(checks)
    return {**counts, 'total': total, 'pass_rate': round(100 * counts['pass'] / total, 2) if total else None}

def evaluate(item, base, r):
    validate_item(item)
    checks = []
    def add(code, status, message, mandatory=True):
        checks.append(dict(code=code, status=status, message=message, mandatory=mandatory))
    def check(code, condition, message):
        add(code, 'pass' if condition else 'fail', message)
    for key in PROVENANCE:
        add('provenance.' + key, 'pass' if item.get(key) else 'unknown',
            f'{key}: {item.get(key) or "not supplied"}; catalogue assertion, not independently verified')
    license_id = item.get('license')
    add('license.identifier', 'unknown' if not license_id else ('pass' if license_id in r['allowed_licenses'] else 'fail'),
        f'Licence identifier {license_id or "missing"}; compared to your explicit allowlist')
    add('license.evidence', 'pass' if item.get('license_evidence') else 'unknown',
        'Licence evidence: ' + str(item.get('license_evidence', 'missing')))
    restrictions = item.get('restrictions')
    add('license.restrictions', 'unknown' if restrictions is None else ('pass' if restrictions == [] else 'unknown'),
        'Declared restrictions: ' + str(restrictions) + '; nonempty or missing restrictions require review')
    for name in ('industry', 'population'):
        add('fit.' + name, 'unknown' if not item.get(name) else ('pass' if item[name] == r[name] else 'fail'),
            f'Required {name}: {r[name]}; declared: {item.get(name, "missing")}')
    add('fit.geography', 'unknown' if not item.get('geographies') else ('pass' if r['geography'] in item['geographies'] else 'fail'),
        f'Required geography: {r["geography"]}; declared: {item.get("geographies", [])}')
    for field, spec in r['fields'].items():
        if spec.get('unit'):
            unit = item.get('units', {}).get(field)
            add('unit.' + field, 'unknown' if not unit else ('pass' if unit == spec['unit'] else 'fail'),
                f'{field}: expected {spec["unit"]}; declared {unit}')
    snapshot = None
    input_digests = {}
    try:
        if not item.get('csv'): raise ValueError('No local CSV supplied')
        snapshot = read_csv_snapshot(local_path(base, item['csv']))
        input_digests['csv'] = snapshot[2]
        p = profile(item, base, r, snapshot)
    except (OSError, ValueError, csv.Error, UnicodeError) as e:
        p = {'error': str(e)}
        add('data.access', 'unknown', str(e))
    else:
        check('data.nonempty', p['rows'] > 0, f'{p["rows"]} rows inspected')
        add('data.scope', 'pass' if p['scope'] == 'full' else 'unknown',
            f'Declared scope: {p["scope"]}; sample results cannot establish whole-dataset quality')
        check('quality.schema', not p['missing_columns'], f'Missing columns: {p["missing_columns"]}')
        check('quality.missing', p['missing_rate'] <= r.get('max_missing_rate', 0), f'Missing cell rate: {p["missing_rate"]:.3%}')
        check('quality.validity', p['invalid_cells'] == 0, f'Invalid cells: {p["invalid_cells"]}')
        check('quality.duplicates', p['duplicate_rate'] <= r.get('max_duplicate_rate', 0) and p['missing_primary_keys'] == 0, f'Duplicate row/key rate: {p["duplicate_rate"]:.3%}; blank primary keys: {p["missing_primary_keys"]}')
        if r.get('date_field'):
            if p['observed_end']:
                age = (date.fromisoformat(r['as_of']) - date.fromisoformat(p['observed_end'])).days
                check('fit.freshness', 0 <= age <= r.get('max_age_days', 30), f'Newest event {p["observed_end"]}; as of {r["as_of"]}; age {age} days; allowed 0–{r.get("max_age_days", 30)} days')
                check('fit.period', p['observed_start'] <= r['period_start'] and p['observed_end'] >= r['period_end'],
                      f'Observed endpoints: {p["observed_start"]} to {p["observed_end"]}; does not prove continuity')
            else:
                add('fit.freshness', 'unknown', 'No valid event dates')
                add('fit.period', 'unknown', 'No valid event dates')
        if r.get('required_groups'):
            check('fit.groups', not p['missing_groups'], f'Missing required groups: {p["missing_groups"]}; presence does not establish representativeness')
        if r.get('available_field'):
            check('fit.leakage', p['leakage_rows'] == 0 and p['date_errors'] == 0,
                  f'{CALENDAR_DATE_NOTICE} Temporal leakage rows: {p["leakage_rows"]}; date errors: {p["date_errors"]}')
    checks.extend(extra_checks(item, base, r, snapshot=snapshot, input_digests=input_digests))
    checks.sort(key=lambda c: c['code'])
    for c in checks: c['dimension'] = dimension(c['code'])
    summary = summarize(checks)
    dimensions = {key: {'label': label, **summarize([c for c in checks if c['dimension'] == key])} for key, label in DIMENSIONS.items()}
    failures = [x['code'] for x in checks if x['mandatory'] and x['status'] == 'fail']
    unknowns = [x['code'] for x in checks if x['mandatory'] and x['status'] == 'unknown']
    # Hard exclusions always override numerical scores.
    status = 'excluded' if failures else ('review_required' if unknowns else 'meets_declared_checks')
    return {'id': item['id'], 'title': item.get('title', item['id']), 'status': status,
            'score': summary['pass_rate'], 'summary': summary, 'dimensions': dimensions, 'score_definition': 'Equal-weight check pass percentage; unknown=0; not an accuracy or trust probability',
            'failures': failures, 'unknowns': unknowns, 'checks': checks, 'input_digests': input_digests, 'profile': p, 'metadata': item}

def compare(requirements, items):
    import copy
    r = validate_requirements(copy.deepcopy(requirements))
    items = [(copy.deepcopy(item), base, catalog) for item, base, catalog in items]
    validate_catalog([item for item, _, _ in items])
    results = [evaluate(item, base, r) for item, base, _ in items]
    priority = {'meets_declared_checks': 0, 'review_required': 1, 'excluded': 2}
    results.sort(key=lambda x: (priority[x['status']], -x['score'], x['id']))
    report = {'schema_version': 2, 'engine_version': VERSION, 'as_of': r['as_of'],
              'requirements': r, 'requirements_sha256': digest(r), 'results': results,
              'limitations': ['Local evaluation; optional Ireland catalogue discovery retrieves metadata, not datasets.',
                'Metadata and licensing statements are supplied evidence, not independently authenticated.',
                'No legal clearance, statistical representativeness certification, or hidden-leakage detection.',
                'CSV profiling covers supplied files; configured relationships, units and coverage indicators only.',
                'Input snapshots and hashes support repeatability, not proof of authenticity.']}
    from .notices import NOTICE
    report['project_notice'] = NOTICE
    report['report_sha256'] = digest(report)
    return report
