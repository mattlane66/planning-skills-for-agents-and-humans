#!/usr/bin/env python3
"""Render a read-only ontology view of a canonical PlanningPackage.

No decisions are made or persisted here. No check result is inferred from a plan.
"""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re

TEMPLATE = Path(__file__).with_name('ontology_view_template.html')


def _value(data, *fields):
    for name in fields:
        value = data.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ''


def _normalize_record(row):
    data = row.get('data', {}) if isinstance(row.get('data'), dict) else row
    kind = row.get('kind', 'requirement')
    ident = row.get('uid') or (kind + ':' + row.get('id', ''))
    title = _value(row, 'title') or _value(data, 'Requirement', 'Name', 'Title', 'Behavior', 'Decision', 'Summary') or row.get('id', ident)
    statement = _value(row, 'statement') or _value(data, 'Requirement', 'Statement', 'Description', 'Need', 'Meaning', 'Behavior', 'Why') or title
    status = row.get('status', 'working')
    return {
        'uid': ident, 'id': row.get('id', ident), 'kind': kind, 'title': str(title),
        'statement': str(statement), 'status': status, 'source': row.get('source', ''),
        'refs': row.get('resolved_refs') or row.get('refs') or [],
        'evidence': row.get('evidence') or [], 'verification': row.get('verification') or [],
        'approved_by': row.get('approved_by') or '',
        'alternatives': row.get('alternatives') or [],
        'reopen_when': row.get('reopen_when') or '',
    }


def project_package(package):
    if package.get('kind') != 'PlanningPackage':
        raise ValueError('Expected a compiled PlanningPackage, not a standalone intent guess')
    model = package.get('product_intent')
    if model is not None and (not isinstance(model, dict) or model.get('kind') != 'ProductIntentModel'):
        raise ValueError('Malformed product_intent; refusing to infer authority')
    shaping = package.get('shaping') or {}
    if model:
        records = [_normalize_record(x) for x in model.get('planning_records', []) + model.get('extension_records', [])]
        bindings = model.get('bindings', [])
    else:
        records = [_normalize_record({
            'kind': 'requirement', 'id': r.get('ID') or r.get('id') or '?',
            'status': 'accepted' if str((package.get('authority') or {}).get('requirements', '')).lower() == 'accepted' else 'working',
            'source': (package.get('sources') or {}).get('shaping', ''), 'data': r,
        }) for r in shaping.get('requirements', [])]
        bindings = []
        # Shaping already records a human-selected direction and its rationale.
        # Show that decision from canonical planning rather than fabricating a
        # second decision or treating unselected candidates as rejected.
        chosen = shaping.get('selected_shape')
        if chosen and shaping.get('decision_status') == 'selected':
            reasons = shaping.get('decision_rationale') or []
            records.append(_normalize_record({
                'kind': 'decision',
                'id': 'selected-shape-' + str(chosen),
                'status': 'accepted',
                'title': 'Why we chose direction ' + str(chosen),
                'statement': '; '.join(reasons) or 'The human-selected direction is ' + str(chosen) + '.',
                'source': (package.get('sources') or {}).get('shaping', ''),
                'refs': ['shape:' + str(chosen)],
                'evidence': ['Recorded human choice in canonical shaping'],
            }))
    if len({r['uid'] for r in records}) != len(records):
        raise ValueError('Duplicate ontology identifiers')
    return {
        'schema_version': 1,
        'title': str(package.get('title') or (model or {}).get('product') or 'Product'),
        'authority': package.get('authority') or {},
        'has_intent_model': bool(model),
        'selected_shape': shaping.get('selected_shape') or '',
        'selected_slice': (package.get('breadboard') or {}).get('active_slice') or '',
        'records': records,
        'bindings': bindings,
        'sources': package.get('sources') or {},
        'unlinked_accepted_requirements': (model or {}).get('unlinked_accepted_requirements') or [],
    }


def render_run_view(package, run):
    if run is None:
        return ''
    if not isinstance(run, dict) or run.get('evidence_class') != 'SYNTHETIC_DEVELOPMENT' or run.get('state_version') != 1:
        raise ValueError('Expected a version 1 synthetic AOI run report')
    canonical = json.dumps(package, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if run.get('planning_package_digest') != hashlib.sha256(canonical.encode('utf-8')).hexdigest():
        raise ValueError('AOI run belongs to a different PlanningPackage revision')

    def safe(value):
        return escape(str(value))

    def listing(items):
        return '<ul class="small-list">' + ''.join(f'<li>{safe(item)}</li>' for item in items) + '</ul>' if items else ''

    def fields(items):
        return '<dl class="aoi-metrics">' + ''.join(
            f'<div><dt>{safe(key)}</dt><dd>{safe(value)}</dd></div>' for key, value in items
        ) + '</dl>'

    receipts = []
    for batch in run['receipts']:
        title = f"Batch {batch['batch']} · {batch['topology']} · " + ', '.join(batch['tasks'])
        ownership = [f'{task} owned by {owner}' for task, owner in batch['owners'].items()]
        interfaces = [f'{key} at {revision}' for key, revision in batch['interface_revisions'].items()]
        interactions = [f"{entry['interface']} · {entry['mode'].replace('_', ' ')} · {entry['owner']}"
                        for entry in batch['interaction_recommendations']]
        refs = [f"{task}: {', '.join(names)}" for task, names in batch['intent_refs'].items()]
        metrics = fields((('Elapsed', f"{batch['elapsed_hours']} h"),
                          ('Review wait', f"{batch['review_wait_hours']} h"),
                          ('Direct cost', f"${batch['cash']}"),
                          ('Modeled gain vs serial', f"${batch['incremental_modeled_value']}")))
        checks = [f"{key} · passed simulated check" for key in batch['verified']]
        checks += [f"{key} · failed simulated check" for key in batch['failed']]
        receipts.append(f'<details><summary>{safe(title)}</summary><p>{safe(batch["reason"])}</p>{metrics}'
                        f'{listing(ownership + interfaces + interactions + refs + checks)}</details>')

    advice = []
    if run.get('research_advice'):
        research = run['research_advice']
        advice.extend([f"Lead User Research · {research['recommendation_status']}", research['recommendation'],
                       *research['contradictions'], *research['critical_uncertainties']])
    if run.get('information_advice'):
        info = run['information_advice']
        advice.append(f"Value of sample information · {info['recommendation']} · net ${info['net_value_dollars']}")
    sources = run.get('strategic_evidence') or {}
    if sources.get('underwriting'):
        under = sources['underwriting']
        advice.extend([f"Opportunity Underwriting · {under['advisory_disposition']}", under['reason'],
                       *under['contradictions']])
    for companion in sources.get('companion_runs', []):
        label = companion.get('owner', 'Companion').replace('-', ' ')
        advice.append(f"{label} · {companion['status']} · {companion['run_id']}")

    intervention = {
        'COMPLETE': 'Review the modeled outcome. Operational verification is pending.',
        'BLOCKED': 'Inspect failed checks and their blocked dependents.',
        'APPETITE_EXHAUSTED': 'Review the budget or time limit before changing scope.',
        'RESERVED': 'Inspect the reserved batch before resuming the simulation.',
        'ACTIVE': 'Inspect recorded batches and remaining dependencies.',
    }.get(run['status'])
    if intervention is None:
        raise ValueError('Unrecognized AOI run status')
    budget = run['budget']
    totals = fields((('Elapsed', f"{run['elapsed_hours']} / {budget['elapsed_hours']} h"),
                     ('Direct cost', f"${run['cash']} / ${budget['cash']}"),
                     ('Modeled delay cost', f"${run['delay_cost']}"),
                     ('Review wait', f"{run['review_wait_hours']} h"),
                     ('Workers / WIP', f"{budget['workers']} / {budget['wip']}")))
    pending = run.get('reservation')
    reservations = listing(['Reserved: ' + ', '.join(pending['tasks'])] if pending else [])
    dependencies = listing([f"{task} depends on {', '.join(edges)}" for task, edges in run['dependencies'].items() if edges])
    dependency_view = f'<details><summary>Dependencies</summary>{dependencies}</details>' if dependencies else ''
    blocked = listing([f'Blocked: {task}' for task in run['blocked_tasks']])
    advisory = f'<details><summary>Strategic advice</summary>{listing(advice)}</details>' if advice else ''
    return (f'<section class="panel aoi-run" aria-labelledby="aoi-title"><div class="panel-body">'
            f'<h2 id="aoi-title">AOI simulation</h2><p>{safe(run["project"])} · {safe(run["policy"].replace("_", " "))} '
            f'· {safe(run["status"].replace("_", " ").lower())}</p><p class="note">Synthetic development evidence. '
            f'{safe(intervention)}</p>{totals}{reservations}{blocked}'
            f'{dependency_view}'
            f'{"".join(receipts)}{advisory}</div></section>')


def render_html(package, aoi_run=None):
    data = project_package(package)
    # Escape script-breaking and HTML-significant characters in untrusted artifact text.
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    payload = payload.replace('&', r'\u0026').replace('<', r'\u003c').replace('>', r'\u003e').replace('\u2028', r'\u2028').replace('\u2029', r'\u2029')
    template = TEMPLATE.read_text(encoding='utf-8')
    token = '__ONTOLOGY_JSON_PAYLOAD__'
    run_token = '__AOI_RUN_VIEW__'
    if template.count(token) != 1 or template.count(run_token) != 1:
        raise ValueError('Ontology viewer template payload placeholder missing/duplicated')
    replacements = {token: payload, run_token: render_run_view(package, aoi_run)}
    pattern = '|'.join(map(re.escape, replacements))
    return re.sub(pattern, lambda match: replacements[match.group()], template)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Render product intent without inventing implementation status')
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--aoi-run', type=Path, help='Show a bound AOI simulation report')
    args = parser.parse_args(argv)
    package = json.loads(args.package.read_text(encoding='utf-8'))
    run = json.loads(args.aoi_run.read_text(encoding='utf-8')) if args.aoi_run else None
    result = render_html(package, run)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(result, encoding='utf-8')
    print(args.output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
