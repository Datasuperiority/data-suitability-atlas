"""Bounded CSV checks, evidence review and reproducible replay packaging."""
import copy
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, BadZipFile
from .validation import calendar_date, validate_catalog, text

MAX_FILE_BYTES = 25_000_000
MAX_ROWS = 100_000
MAX_CELLS = 2_000_000
MAX_BUNDLE_BYTES = 150_000_000


def read_bytes(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f'Input is not an accessible regular file: {path.name}')
    with path.open('rb') as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError('Input exceeds 25 MB limit')
    return raw


def read_csv_snapshot(path):
    """Hash the exact bytes parsed, with a single bounded file read."""
    raw = read_bytes(path)
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    cols = reader.fieldnames or []
    if not cols or len(set(cols)) != len(cols) or any(not c.strip() for c in cols):
        raise ValueError('CSV headers must be nonempty and unique')
    rows = []
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError('Malformed CSV row width')
        rows.append(row)
        if len(rows) > MAX_ROWS or len(rows) * len(cols) > MAX_CELLS:
            raise ValueError('CSV exceeds 100,000 rows or 2 million cells')
    return cols, rows, hashlib.sha256(raw).hexdigest()


def read_csv(path):
    cols, rows, _ = read_csv_snapshot(path)
    return cols, rows


def safe_relative(name):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or '\x00' in name:
        raise ValueError('Unsafe relative path')
    if PurePosixPath(name).is_absolute() or PureWindowsPath(name).drive:
        raise ValueError('Unsafe relative path')
    if any(part in ('', '.', '..') for part in name.split('/')):
        raise ValueError('Unsafe relative path')
    return name


def local_path(base, relative):
    safe_relative(relative)
    path = (Path(base) / relative).resolve()
    if not path.is_relative_to(Path(base).resolve()):
        raise ValueError('Evidence path escapes catalogue directory')
    return path


def extra_checks(item, base, r, snapshot=None, input_digests=None):
    checks = []
    digests = input_digests if input_digests is not None else {}

    def add(code, status, message):
        checks.append({'code': code, 'status': status, 'message': message, 'mandatory': True})

    ids = {o['identifier'] for o in item.get('license_observations', [])}
    if item.get('license'):
        ids.add(item['license'])
    if len(ids) > 1:
        add('license.conflict', 'unknown', 'Conflicting licence identifiers: ' + ', '.join(sorted(ids)))
    for i, evidence in enumerate(item.get('evidence_files', [])):
        try:
            h = hashlib.sha256(read_bytes(local_path(base, evidence['path']))).hexdigest()
            digests['evidence:' + str(i)] = h
            add(f'evidence.{i}', 'pass' if h == evidence.get('sha256') else 'fail',
                'Stored evidence digest ' + h + '; matching content is not proof of authenticity')
        except (OSError, ValueError, KeyError) as exc:
            add(f'evidence.{i}', 'unknown', str(exc))
    if snapshot is None:
        return checks
    cols, rows, _ = snapshot
    n = len(rows)
    for field, spec in r['fields'].items():
        if 'max_missing_rate' in spec:
            rate = sum(not row.get(field, '').strip() for row in rows) / n if n else 1
            add('field_missing.' + field, 'pass' if rate <= spec['max_missing_rate'] else 'fail',
                f'{field}: {rate:.3%} missing; maximum {spec["max_missing_rate"]:.3%}')
        unit_col = spec.get('unit_field')
        if unit_col:
            if unit_col not in cols:
                add('unit_values.' + field, 'unknown', f'Missing row-level unit field: {unit_col}')
            else:
                observed = {row[unit_col].strip() for row in rows}
                add('unit_values.' + field, 'pass' if n and observed == {spec['unit']} else 'fail',
                    f'Observed units {sorted(observed)}; expected {spec["unit"]}; no automatic conversion')
    if 'max_gap_days' in r:
        dates = []
        for row in rows:
            try:
                dates.append(calendar_date(row.get(r['date_field'], '').strip()))
            except ValueError:
                pass
        dates = sorted(set(dates))
        if not dates:
            add('fit.gaps', 'unknown', 'No valid dates for gap assessment')
        else:
            largest = max(((b-a).days for a, b in zip(dates, dates[1:])), default=0)
            add('fit.gaps', 'pass' if largest <= r['max_gap_days'] else 'fail',
                f'Largest observed interval: {largest} days; endpoints are checked separately')
    for group, minimum in r.get('min_group_counts', {}).items():
        count = sum(row.get(r['group_field'], '').strip() == group for row in rows)
        add('fit.group_count.' + group, 'pass' if count >= minimum else 'fail',
            f'{group}: {count} rows; required {minimum}; counts alone do not prove representativeness')
    references = {}
    for i, rule in enumerate(r.get('foreign_keys', [])):
        try:
            ref = item.get('tables', {}).get(rule['table'])
            if not ref:
                raise ValueError('Reference table not supplied')
            if ref not in references:
                references[ref] = read_csv_snapshot(local_path(base, ref))
            parent_cols, parent, h = references[ref]
            digests['table:' + rule['table']] = h
            if rule['field'] not in cols or rule['reference_field'] not in parent_cols:
                raise ValueError('Relationship column missing')
            parent_keys = [row[rule['reference_field']].strip() for row in parent]
            values = set(parent_keys)
            bad = sum(not row[rule['field']].strip() or row[rule['field']].strip() not in values for row in rows)
            ambiguous = len(parent_keys) != len(values) or '' in values
            add(f'quality.relationship.{i}', 'pass' if n and bad == 0 and not ambiguous else 'fail',
                f'{bad} missing or unmatched keys in {rule["field"]} → {rule["table"]}.{rule["reference_field"]}; '
                f'blank or duplicate reference keys: {ambiguous}')
        except (OSError, ValueError, KeyError, csv.Error, UnicodeError) as exc:
            add(f'quality.relationship.{i}', 'unknown', str(exc))
    return checks


REVIEWABLE = {'publisher', 'source', 'collection_method', 'transformations', 'license',
              'license_evidence', 'restrictions', 'license_observations', 'industry',
              'population', 'geographies', 'units', 'scope', 'csv', 'tables', 'evidence_files'}


def apply_review(catalog, review):
    """Append-only history; no check verdict can be overwritten."""
    validate_catalog(catalog)
    if not isinstance(review, dict):
        raise ValueError('Review must be an object')
    for key in ('dataset_id', 'reviewer', 'reviewed_at', 'reason', 'evidence_reference'):
        text(review.get(key), 'Review ' + key)
    calendar_date(review['reviewed_at'])
    if not isinstance(review.get('changes'), dict) or not review['changes'] or not set(review['changes']) <= REVIEWABLE:
        raise ValueError('Unsupported or empty review changes')
    result = copy.deepcopy(catalog)
    found = next((x for x in result if x['id'] == review['dataset_id']), None)
    if found is None:
        raise ValueError('Review dataset ID not found')
    before = {k: found.get(k) for k in review['changes']}
    found.update(copy.deepcopy(review['changes']))
    found.setdefault('review_history', []).append({**copy.deepcopy(review), 'before': before})
    validate_catalog(result)
    return result


def write_zip(path, blobs):
    """Stable order and timestamps; same bytes produce the same archive."""
    with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(blobs.items()):
            info = ZipInfo(safe_relative(name), (2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


def make_bundle(report, items, out):
    """Bundle only complete unchanged inputs; never silently skip missing files."""
    from .core import digest
    signed = {k: v for k, v in report.items() if k != 'report_sha256'}
    if digest(signed) != report.get('report_sha256'):
        raise ValueError('Report has changed since evaluation')
    results = {x['id']: x for x in report['results']}
    catalog, blobs = [], {}
    if len(items) != len(results) or {i['id'] for i, _, _ in items} != set(results):
        raise ValueError('Bundle candidates differ from evaluated candidates')
    for index, (item, base, _) in enumerate(items):
        result = results[item['id']]
        if item != result['metadata']:
            raise ValueError('Catalogue changed since evaluation')
        record = copy.deepcopy(item)
        paths = [('csv', record['csv'])] if record.get('csv') else []
        paths += [('table:' + key, val) for key, val in record.get('tables', {}).items()]
        paths += [('evidence:' + str(i), e['path']) for i, e in enumerate(record.get('evidence_files', []))]
        for j, (kind, relative) in enumerate(paths):
            path = local_path(base, relative)
            raw = read_bytes(path)
            h = hashlib.sha256(raw).hexdigest()
            expected = result.get('input_digests', {}).get(kind)
            # Unassessed optional tables may be copied, but inspected inputs must match.
            if expected is not None and h != expected:
                raise ValueError('Input changed since evaluation: ' + relative)
            required = (kind == 'csv' or kind.startswith('evidence:') or
                        any(kind == 'table:' + rule['table'] for rule in report['requirements'].get('foreign_keys', [])))
            if required and expected is None:
                raise ValueError('Cannot bundle an uninspected input; evaluate available input first')
            target = f'inputs/{index}/{j}{path.suffix}'
            blobs[target] = raw
            if sum(map(len, blobs.values())) > MAX_BUNDLE_BYTES:
                raise ValueError('Bundle exceeds 150 MB verification limit')
            if kind == 'csv':
                record['csv'] = target
            elif kind.startswith('table:'):
                record['tables'][kind[6:]] = target
            else:
                record['evidence_files'][int(kind[9:])]['path'] = target
        catalog.append(record)
    blobs['requirements.json'] = json.dumps(report['requirements'], sort_keys=True, indent=2).encode()
    blobs['catalog.json'] = json.dumps(catalog, sort_keys=True, indent=2).encode()
    blobs['original-report.json'] = json.dumps(report, sort_keys=True, indent=2).encode()
    blobs['REPLAY.txt'] = b'Extract into a new directory. With the same engine version: python -m atlas evaluate --requirements requirements.json --catalog catalog.json --output replayed\nPaths are relocated: compare statuses, check codes/statuses and input digests, not path-sensitive messages or the top-level report hash.\n'
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in blobs.items()}
    blobs['manifest.json'] = json.dumps(manifest, sort_keys=True, indent=2).encode()
    if sum(map(len, blobs.values())) > MAX_BUNDLE_BYTES:
        raise ValueError('Bundle exceeds 150 MB verification limit')
    write_zip(out, blobs)


def verify_bundle(path):
    try:
        with ZipFile(path) as archive:
            names = archive.namelist()
            if len(set(names)) != len(names):
                raise ValueError('Duplicate bundle paths')
            for info in archive.infolist():
                safe_relative(info.filename)
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError('Symlink bundle member refused')
            if sum(i.file_size for i in archive.infolist()) > MAX_BUNDLE_BYTES:
                raise ValueError('Bundle exceeds verification limit')
            manifest = json.loads(archive.read('manifest.json'))
            if not isinstance(manifest, dict) or not all(isinstance(v, str) for v in manifest.values()):
                raise ValueError('Invalid bundle manifest')
            if set(names) != set(manifest) | {'manifest.json'}:
                raise ValueError('Bundle contents do not match manifest')
            for name, h in manifest.items():
                if hashlib.sha256(archive.read(name)).hexdigest() != h:
                    raise ValueError('Digest mismatch: ' + name)
    except (BadZipFile, KeyError, RuntimeError) as exc:
        raise ValueError('Invalid replay bundle: ' + str(exc)) from exc
    return {'verified_files': len(manifest), 'note': 'Content integrity verified, not publisher authenticity'}
