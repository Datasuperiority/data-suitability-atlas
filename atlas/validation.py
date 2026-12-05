"""Validate shapes and values before evaluating user-controlled configuration."""
import math
from datetime import date


def text(value, label, empty=False):
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError(f'{label} must be a nonempty string')
    return value


def calendar_date(value):
    text(value, 'Date')
    parsed = date.fromisoformat(value)
    if value != parsed.isoformat():
        raise ValueError('Dates must use YYYY-MM-DD')
    return parsed


def number(value, label, lower=None, upper=None, integer=False):
    if type(value) not in ((int,) if integer else (int, float)):
        raise ValueError(f'{label} must be a number' + (' (integer)' if integer else ''))
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite or (lower is not None and value < lower) or (upper is not None and value > upper):
        raise ValueError(f'{label} outside its permitted finite range')


def string_list(value, label, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f'{label} must be a list of strings')
    for entry in value:
        text(entry, label)
    if len(set(value)) != len(value):
        raise ValueError(f'{label} must not contain duplicates')


def validate_requirements(r):
    if not isinstance(r, dict):
        raise ValueError('Requirements must be a JSON object')
    for key in ('question', 'population', 'industry', 'geography'):
        text(r.get(key), key)
    dates = {key: calendar_date(r.get(key)) for key in ('as_of', 'period_start', 'period_end')}
    if not dates['period_start'] <= dates['period_end'] <= dates['as_of']:
        raise ValueError('Require period_start <= period_end <= as_of')
    string_list(r.get('allowed_licenses'), 'allowed_licenses', nonempty=True)
    for key in ('max_missing_rate', 'max_duplicate_rate'):
        number(r.get(key, 0), key, 0, 1)
    number(r.get('max_age_days', 30), 'max_age_days', 0, integer=True)
    fields = r.get('fields')
    if not isinstance(fields, dict) or not fields:
        raise ValueError('fields must be a nonempty object')
    for name, spec in fields.items():
        text(name, 'Field name')
        if not isinstance(spec, dict) or spec.get('type') not in ('string', 'number', 'date'):
            raise ValueError(f'Unsupported field definition: {name}')
        if 'max_missing_rate' in spec:
            number(spec['max_missing_rate'], f'{name}.max_missing_rate', 0, 1)
        for bound in ('min', 'max'):
            if bound in spec:
                if spec['type'] != 'number':
                    raise ValueError(f'{name}.{bound} requires a numeric field')
                number(spec[bound], f'{name}.{bound}')
        if 'min' in spec and 'max' in spec and spec['min'] > spec['max']:
            raise ValueError(f'{name}: minimum exceeds maximum')
        if 'allowed' in spec:
            string_list(spec['allowed'], f'{name}.allowed', nonempty=True)
        if 'unit' in spec:
            text(spec['unit'], f'{name}.unit')
        if 'unit_field' in spec:
            text(spec['unit_field'], f'{name}.unit_field')
            text(spec.get('unit'), f'{name}.unit')
    for key in ('primary_key', 'date_field', 'available_field', 'prediction_field', 'group_field'):
        if key in r:
            text(r[key], key)
            if r[key] not in fields:
                raise ValueError(f'{key} must reference a required field')
            if key in ('date_field', 'available_field', 'prediction_field') and fields[r[key]]['type'] != 'date':
                raise ValueError(f'{key} must reference a date-typed field')
    if ('available_field' in r) != ('prediction_field' in r):
        raise ValueError('Supply both available_field and prediction_field')
    if 'max_gap_days' in r:
        number(r['max_gap_days'], 'max_gap_days', 0, integer=True)
        if not r.get('date_field'):
            raise ValueError('max_gap_days requires date_field')
    string_list(r.get('required_groups', []), 'required_groups')
    minima = r.get('min_group_counts', {})
    if not isinstance(minima, dict):
        raise ValueError('min_group_counts must be an object')
    if (r.get('required_groups') or minima) and not r.get('group_field'):
        raise ValueError('Group rules require group_field')
    for key, value in minima.items():
        text(key, 'Group name')
        number(value, 'Group minimum', 0, integer=True)
    rules = r.get('foreign_keys', [])
    if not isinstance(rules, list):
        raise ValueError('foreign_keys must be a list')
    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError('Foreign key rules must be objects')
        for key in ('field', 'table', 'reference_field'):
            text(rule.get(key), 'Foreign key ' + key)
        if rule['field'] not in fields:
            raise ValueError('Foreign key field must reference a required field')
    return r


def validate_item(item):
    if not isinstance(item, dict):
        raise ValueError('Each catalogue entry must be an object')
    text(item.get('id'), 'Dataset ID')
    for key in ('title', 'description', 'industry', 'population', 'publisher', 'source',
                'collection_method', 'transformations', 'license', 'license_evidence', 'csv'):
        if key in item and item[key] is not None:
            text(item[key], key, empty=True)
            if item[key] and not item[key].strip():
                raise ValueError(f'{key} cannot be whitespace-only')
    for key in ('geographies', 'restrictions', 'tags'):
        if item.get(key) is not None:
            string_list(item[key], key)
    for key in ('units', 'tables'):
        if key in item:
            if not isinstance(item[key], dict):
                raise ValueError(f'{key} must be an object')
            for name, value in item[key].items():
                text(name, key + ' key'); text(value, key + ' value')
    if 'scope' in item and item['scope'] not in ('full', 'sample', 'unknown'):
        raise ValueError('scope must be full, sample or unknown')
    for key in ('license_observations', 'evidence_files', 'review_history'):
        if key in item and (not isinstance(item[key], list) or not all(isinstance(e, dict) for e in item[key])):
            raise ValueError(f'{key} must be a list of objects')
    for obs in item.get('license_observations', []):
        text(obs.get('identifier'), 'Licence observation identifier')
    for evidence in item.get('evidence_files', []):
        text(evidence.get('path'), 'Evidence path')
        text(evidence.get('sha256'), 'Evidence digest')
    return item


def validate_catalog(catalog):
    if not isinstance(catalog, list) or not catalog:
        raise ValueError('Catalogue must be a nonempty list of objects')
    seen = set()
    for item in catalog:
        validate_item(item)
        if item['id'] in seen:
            raise ValueError('Dataset IDs must be unique')
        seen.add(item['id'])
    return catalog
