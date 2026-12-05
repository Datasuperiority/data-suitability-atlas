"""Regressions for defects reproduced in the v0.3.0 source audit."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from atlas.core import compare, load_catalogs, load_json, validate_requirements, summarize, digest
from atlas.extended import read_csv, make_bundle, verify_bundle, apply_review
from atlas.catalog import search_remote
from atlas.benchmarks import run

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'examples'


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.r = load_json(BASE / 'requirements.json')
        self.item = load_catalogs([BASE / 'catalog-primary.json'])[0][0]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        shutil.copytree(BASE / 'data', self.base / 'data')

    def compare(self, item=None, r=None):
        return compare(r or self.r, [(item or self.item, self.base, 'test')])

    def change_rows(self, change):
        path = self.base / self.item['csv']
        with path.open(newline='') as stream:
            reader = csv.DictReader(stream)
            cols, rows = reader.fieldnames, list(reader)
        change(rows)
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=cols)
            writer.writeheader(); writer.writerows(rows)

    def test_overflow_json_rejected(self):
        path = self.base / 'bad.json'
        for value in ('1e999', '-1e999', 'NaN', 'Infinity'):
            with self.subTest(value=value):
                path.write_text('{"n":' + value + '}')
                with self.assertRaises(ValueError): load_json(path)

    def test_unclosed_csv_quotes_rejected(self):
        path = self.base / 'bad.csv'; path.write_text('id\n"unterminated\n')
        with self.assertRaises(csv.Error): read_csv(path)

    def test_allowlist_is_list_not_substring(self):
        self.r['allowed_licenses'] = 'CC0-1.0-other'
        with self.assertRaises(ValueError): self.compare()

    def test_invalid_requirements_have_clear_errors(self):
        for change in ({'fields': []}, {'max_age_days': True}, {'max_gap_days': 1.5},
                       {'min_group_counts': []}, {'max_missing_rate': float('nan')},
                       {'max_duplicate_rate': False}, {'foreign_keys': [None]},
                       {'group_field': 'undeclared'}, {'as_of': '20261205'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_requirements({**self.r, **change})

    def test_date_references_need_date_types(self):
        self.r['fields']['event_date']['type'] = 'string'
        with self.assertRaises(ValueError): self.compare()

    def test_invalid_catalogue_shapes_rejected(self):
        path = self.base / 'bad.json'
        for data in ({}, [], [None], [{'id': 'x', 'units': []}], [{'id': 'x', 'license': []}]):
            with self.subTest(data=data):
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError): load_catalogs([path])

    def test_whitespace_evidence_cannot_pass(self):
        self.item['collection_method'] = '   '
        with self.assertRaises(ValueError): self.compare()

    def test_blank_primary_keys_fail_even_with_relaxed_missingness(self):
        self.change_rows(lambda rows: [row.update(record_id='') for row in rows])
        self.r['max_missing_rate'] = 1
        result = self.compare()['results'][0]
        self.assertIn('quality.duplicates', result['failures'])
        self.assertEqual(result['profile']['missing_primary_keys'], 3)

    def test_ambiguous_reference_keys_fail(self):
        (self.base / 'data/segments.csv').write_text('segment\nretail\nretail\nindustrial\n')
        result = self.compare()['results'][0]
        self.assertIn('quality.relationship.0', result['failures'])

    def test_group_whitespace_normalized_consistently(self):
        self.change_rows(lambda rows: [row.update(segment=' '+row['segment']+' ') for row in rows])
        self.assertEqual(self.compare()['results'][0]['status'], 'meets_declared_checks')

    def test_invalid_summary_status_rejected(self):
        with self.assertRaises(ValueError): summarize([{'status': 'typo'}])

    def test_input_hash_matches_single_parsed_snapshot(self):
        from atlas.extended import read_csv_snapshot
        with patch('atlas.core.read_csv_snapshot', wraps=read_csv_snapshot) as reader:
            result = self.compare()['results'][0]
            self.assertEqual(reader.call_count, 1)
        expected = hashlib.sha256((self.base / self.item['csv']).read_bytes()).hexdigest()
        self.assertEqual(result['profile']['sha256'], expected)
        self.assertEqual(result['input_digests']['csv'], expected)
        self.assertIn('table:segments', result['input_digests'])

    def test_report_detached_from_mutable_inputs(self):
        report = self.compare()
        self.r['question'] = 'changed'; self.item['title'] = 'changed'
        self.assertNotEqual(report['requirements']['question'], 'changed')
        self.assertNotEqual(report['results'][0]['metadata']['title'], 'changed')
        self.assertEqual(report['report_sha256'], digest({k:v for k,v in report.items() if k != 'report_sha256'}))

    def test_changed_csv_replay_refused(self):
        report = self.compare()
        self.change_rows(lambda rows: rows[0].update(quantity='999'))
        with self.assertRaisesRegex(ValueError, 'changed since evaluation'):
            make_bundle(report, [(self.item, self.base, 'test')], self.base / 'bundle.zip')

    def test_changed_reference_replay_refused(self):
        report = self.compare()
        with (self.base / 'data/segments.csv').open('a') as stream: stream.write('another\n')
        with self.assertRaisesRegex(ValueError, 'changed since evaluation'):
            make_bundle(report, [(self.item, self.base, 'test')], self.base / 'bundle.zip')

    def test_missing_replay_input_not_silently_skipped(self):
        report = self.compare(); (self.base / self.item['csv']).unlink()
        with self.assertRaises(ValueError): make_bundle(report, [(self.item, self.base, 'test')], self.base / 'bundle.zip')

    def test_bundle_reproducible_bytes(self):
        report = self.compare(); items = [(self.item, self.base, 'test')]
        a, b = self.base / 'a.zip', self.base / 'b.zip'
        make_bundle(report, items, a); make_bundle(report, items, b)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertGreater(verify_bundle(a)['verified_files'], 0)

    def test_cross_platform_unsafe_bundle_names_refused(self):
        for name in ('C:/escape', 'C:escape', '../escape', 'a/../escape', 'a\\escape', '/absolute'):
            with self.subTest(name=name):
                path = self.base / 'bad.zip'; raw = b'x'
                with ZipFile(path, 'w') as archive:
                    archive.writestr(name, raw)
                    archive.writestr('manifest.json', json.dumps({name: hashlib.sha256(raw).hexdigest()}))
                with self.assertRaises(ValueError): verify_bundle(path)

    def test_invalid_bundle_error_is_readable(self):
        path = self.base / 'bad.zip'; path.write_text('not a zip')
        with self.assertRaisesRegex(ValueError, 'Invalid replay bundle'): verify_bundle(path)

    def test_malformed_catalogue_response_errors(self):
        for response in ([], {'success': True, 'result': []},
                         {'success': True, 'result': {'count': 1, 'results': [None]}},
                         {'success': True, 'result': {'count': -1, 'results': []}},
                         {'success': True, 'result': {'count': 1, 'results': [{'id': 'x', 'tags': None}]}}):
            with self.subTest(response=response), self.assertRaises(ValueError):
                search_remote('test', fetcher=lambda _: response)

    def test_missing_expected_candidate_stops_suite(self):
        target = self.base / 'scenarios'; shutil.copytree(ROOT / 'scenarios', target)
        path = target / '01-inventory/catalog.json'
        path.write_text(json.dumps(load_json(path)[:2]))
        output = self.base / 'reports'
        with self.assertRaisesRegex(ValueError, 'candidate set'): run(target, output)
        self.assertFalse(output.exists())

    def test_missing_scenario_file_stops_suite(self):
        target = self.base / 'scenarios'; shutil.copytree(ROOT / 'scenarios', target)
        (target / '07-water/README.md').unlink()
        output = self.base / 'reports'
        with self.assertRaisesRegex(ValueError, 'Incomplete scenario'): run(target, output)
        self.assertFalse(output.exists())

    def test_review_rejects_malformed_metadata(self):
        review = dict(dataset_id=self.item['id'], reviewer='T', reviewed_at='2026-12-05',
                      reason='Test', evidence_reference='Test', changes={'units': []})
        with self.assertRaises(ValueError): apply_review([self.item], review)

    def test_review_output_never_overwrites_existing_file(self):
        catalog = self.base / 'catalog.json'; catalog.write_text(json.dumps([self.item]))
        review = self.base / 'review.json'; review.write_text(json.dumps(dict(dataset_id=self.item['id'],
            reviewer='T', reviewed_at='2026-12-05', reason='Test', evidence_reference='Test', changes={'publisher': 'T'})))
        out = self.base / 'existing.json'; out.write_text('preserve me')
        result = subprocess.run([sys.executable, '-m', 'atlas', 'review', '--catalog', str(catalog),
                                 '--review', str(review), '--output', str(out)], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(out.read_text(), 'preserve me')
        self.assertNotIn('Traceback', result.stderr)

    def test_missing_requirements_file_stops_suite(self):
        target = self.base / 'scenarios'; shutil.copytree(ROOT / 'scenarios', target)
        (target / '07-water/requirements.json').unlink()
        with self.assertRaisesRegex(ValueError, 'Incomplete scenario'):
            run(target, self.base / 'reports')

    def test_uninspected_reference_cannot_silently_enter_bundle(self):
        path = self.base / 'data/segments.csv'; original = path.read_bytes(); path.unlink()
        report = self.compare(); path.write_bytes(original)
        with self.assertRaisesRegex(ValueError, 'uninspected'):
            make_bundle(report, [(self.item, self.base, 'test')], self.base / 'bundle.zip')

    def test_no_bundle_evaluation_removes_obsolete_bundle(self):
        catalog = self.base / 'catalog.json'; catalog.write_text(json.dumps([self.item]))
        requirements = self.base / 'requirements.json'; requirements.write_text(json.dumps(self.r))
        out = self.base / 'output'; out.mkdir(); (out / 'replay-bundle.zip').write_text('old bundle')
        result = subprocess.run([sys.executable, '-m', 'atlas', 'evaluate', '--catalog', str(catalog),
                                 '--requirements', str(requirements), '--output', str(out)],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((out / 'replay-bundle.zip').exists())


if __name__ == '__main__':
    unittest.main()
