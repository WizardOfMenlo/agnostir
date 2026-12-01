#!/usr/bin/env python3
"""Regenerate the paper's analytical results and compare measurements with references.

Default: numerical analysis and searches using the recovered base grid, followed
by explicitly labelled saved-evidence comparisons. No Rust benchmark is run.
--full-search also regenerates the sparse-base grid. Supplying a measurement
directory requires its actual proof files, whose SHA-256 values are recomputed.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import statistics
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class Checks:
    def __init__(self):
        self.items = []

    def equal(self, label, expected, observed, *, tolerance=None):
        matches = expected == observed if tolerance is None else (
            isinstance(observed, (int, float)) and math.isfinite(observed)
            and abs(expected - observed) <= tolerance)
        self.items.append(dict(check=label, expected=expected, observed=observed,
                               tolerance=tolerance, passed=matches))
        return matches

    @property
    def passed(self):
        return all(item['passed'] for item in self.items)


def table1(reference, planner, checks):
    rows = []
    for db, expected_row in zip(reference['base_distances'], reference['values'], strict=True):
        for repetition, expected in zip(reference['repetitions'], expected_row, strict=True):
            log_block = reference['message_log'] + math.log2(
                repetition * reference['base_inverse_rate'])
            c = planner.ERA.compute_c_from_q_bound(
                repetition, reference['security_bits'], db, log_block, reference['field_log'])
            if c is None:
                raise ValueError(f'No feasible c for Table 1 db={db}, r={repetition}')
            gamma = planner.ERA.compute_gamma_from_n_bound(
                repetition, c, reference['security_bits'], log_block)
            result = planner.ERA.solve_details(c, repetition, gamma, db)
            if result is None:
                raise ValueError(f'CalcDist failed for Table 1 db={db}, r={repetition}')
            decimals = reference['printed_decimals']
            printed = f"{math.floor(result['delta'] * 10**decimals) / 10**decimals:.{decimals}f}"
            checks.equal(f'Table 1 db={db}, r={repetition} (rounded down to {decimals} decimals)',
                         f'{expected:.{decimals}f}', printed)
            rows.append(dict(base_distance=db, repetition=repetition, paper=expected,
                             regenerated=result['delta'], printed=printed,
                             log_block_length=log_block))
    return rows


def analytical_args(model, message_log, *, min_basefold_k_exp=None):
    arguments = [
        '--optimize-k0', '--universal-message-exp', str(message_log),
        '--min-codeswitches', '1', '--max-codeswitches', '1',
        '--min-k-exp', '19', '--final-message-exp', '12',
        '--eta-min-exp', '4', '--eta-max-exp', '14',
        '--era-r-min', '4', '--era-r-max', '16',
        '--basefold-c-min', '2', '--basefold-c-max', '16']
    if min_basefold_k_exp is not None:
        arguments += ['--min-basefold-k-exp', str(min_basefold_k_exp)]
    return model.build_parser().parse_args(arguments)


def analytic_candidate(model, era, basefold, message_log, *, min_basefold_k_exp=None):
    args = analytical_args(model, message_log, min_basefold_k_exp=min_basefold_k_exp)
    budget = int(model.BUDGET_SCALE * (1 << message_log)
                 * model.ERA_BLOCK_INV_RATE_HINT * model.FIXED_ERA_STAGE0_R)
    best, _ = model.optimize(args, era, basefold, [budget], conjecture=False)
    candidate = best[budget]
    baseline = model.optimize_baseline(args, basefold, budget, conjecture=False)
    if candidate is None or baseline is None:
        raise ValueError(f'No analytical candidate at message exponent {message_log}')
    return candidate, baseline


def analytical_results(reference, checks):
    model = load_module('paper_current_estimator', ROOT / 'proof-size-estimate.py')
    legacy_path = ROOT / 'artifact/paper-results/legacy-estimator-e508d24.py'
    legacy = load_module('paper_legacy_estimator', legacy_path)
    metadata, _, _ = model.read_distance_table(ROOT / 'precomputed_distances.txt')
    checks.equal('Analytical cache version', '3', metadata.get('distance_table_version'))
    # Fill terminal BaseFold entries below the ERA minimum in memory. The
    # historical cache remains unchanged for the exact legacy reproducer.
    args = analytical_args(model, max(row['message_log'] for row in reference['figure7']))
    args.distance_table_path = ROOT / 'precomputed_distances.txt'
    era, basefold = model.get_or_build_distance_tables(args)
    figure_rows = []
    worked_example = None
    for expected in reference['figure7']:
        log = expected['message_log']
        candidate, baseline = analytic_candidate(model, era, basefold, log)
        restricted, _ = analytic_candidate(model, era, basefold, log, min_basefold_k_exp=19)
        old_candidate, _ = analytic_candidate(legacy, era, basefold, log)
        actual = model.candidate_proof_size_kb(candidate)
        old = legacy.candidate_proof_size_kb(old_candidate)
        restricted_size = model.candidate_proof_size_kb(restricted)
        baseline_size = model.baseline_proof_size_kb(baseline)
        for label, wanted, observed in [
            ('current strict ERA', expected['corrected_era_kb'], actual),
            ('strict ERA with terminal minimum 19', expected['restricted_era_kb'], restricted_size),
            ('historical relaxed ERA', expected['historical_era_kb'], old),
            ('BaseFold', expected['baseline_kb'], baseline_size),
        ]:
            checks.equal(f'Figure 7 exponent {log}: {label} (decimal KB)',
                         wanted, observed, tolerance=.0005)
        checks.equal(f'Figure 7 exponent {log}: current chain strictly shrinks', True,
                     all(a > b for a, b in zip(candidate.k_exponents, candidate.k_exponents[1:])))
        figure_rows.append(dict(message_log=log, baseline_kb=baseline_size,
                                historical_era_kb=old, corrected_era_kb=actual,
                                restricted_era_kb=restricted_size,
                                difference_kb=actual-old,
                                historical_chain=list(old_candidate.k_exponents),
                                corrected_chain=list(candidate.k_exponents),
                                restricted_chain=list(restricted.k_exponents),
                                historical_eta=old_candidate.eta, corrected_eta=candidate.eta,
                                historical_satisfies_strict_shrink=all(
                                    a > b for a, b in zip(old_candidate.k_exponents, old_candidate.k_exponents[1:]))))
        if log == 32:
            worked_example = {
                'era': dict(proof_kb=actual, field_elements=candidate.field_elements,
                            hashes=candidate.hashes, eta=candidate.eta,
                            k_exponents=list(candidate.k_exponents),
                            basefold_inverse_rate=candidate.basefold.c,
                            basefold_distance=math.floor(candidate.basefold.delta*1e6)/1e6,
                            era_inverse_rate=candidate.era_path[0].inv_rate,
                            era_distance=math.floor(candidate.era_path[0].delta*1e6)/1e6,
                            terminal_message_exp=12),
                'basefold': dict(proof_kb=baseline_size, field_elements=baseline.field_elements,
                                 hashes=baseline.hashes, eta=baseline.eta,
                                 k0_exp=baseline.k0_exp, basefold_inverse_rate=baseline.basefold.c,
                                 basefold_distance=math.floor(baseline.basefold.delta*1e6)/1e6,
                                 terminal_message_exp=12),
            }
    for code, fields in reference['table5'].items():
        for key, expected in fields.items():
            checks.equal(f'Table 5 {code}: {key}', expected, worked_example[code][key],
                         tolerance=.0005 if key == 'proof_kb' else None)
    return dict(table5=worked_example, figure7=figure_rows,
                cache_sha256=sha256(ROOT / 'precomputed_distances.txt'),
                current_script_sha256=sha256(ROOT / 'proof-size-estimate.py'),
                legacy_script_sha256=sha256(legacy_path),
                search_parameters=dict(min_k_exp=19, min_basefold_k_exp=18,
                                       restricted_min_basefold_k_exp=19, final_message_exp=12,
                                       eta_exponents=[4, 14], codeswitch_count=1,
                                       era_repetitions=[4, 16], basefold_inverse_rates=[2, 4, 8, 16],
                                       fixed_initial_repetition=4, initial_inverse_rate=4.84,
                                       budget_scale=model.BUDGET_SCALE, query_security_bits=model.SECPARAM,
                                       conjecture=False),
                scope='Historical analytical model and cached distances; not serialized proof lengths. '
                      'All historical ERA points use equal-size chains outside the stated strict-shrink construction. '
                      'The current search permits terminal BaseFold exponent 18 while ERA stages remain at least 19; '
                      'the earlier restricted strict search used 19 for both. '
                      'e508d24 is an exact recoverable reproducer, not a proven original producer revision.')


def compare_parameters(label, expected, case, keys, checks):
    for key in keys:
        if key in expected:
            checks.equal(f'{label}: {key}', expected[key], case.get(key),
                         tolerance=1e-12 if key == 'distance' else None)


def parameter_selections(reference, planner, output, full_search, checks):
    selected = {}
    for expected in reference['table4']:
        code = expected['code']
        result = planner.optimize(28, f'interleaved-{code}', 16, .15)
        case = result['best']
        if case is None:
            raise ValueError(f'No Table 4 selection for {code}')
        compare_parameters(f'Table 4 {code}', expected, case,
                           ['message_log', 'eta', 'queries', 'block_length', 'distance'], checks)
        selected[code] = dict(best=case, candidates_checked=len(result['candidates']),
                              rejected=len(result['rejected']))
    baseline = planner.optimize(28, 'basefold-local', 16, .15)['best']
    expected_baseline = next(row for row in reference['table6'] if row['code'] == 'basefold-local')
    compare_parameters('Table 6 BaseFold selection', expected_baseline, baseline,
                       ['message_log', 'eta', 'queries', 'terminal_log', 'block_length', 'distance'], checks)

    data = load_module('paper_search_data', ROOT / 'artifact/search/data.py')
    saved_joint = data.load_grid('joint-grid')
    search_base = load_module('paper_search_base', ROOT / 'scripts/search_era_base.py')
    search_joint = load_module('paper_search_joint', ROOT / 'scripts/search_era_joint.py')
    with tempfile.TemporaryDirectory(prefix='era-paper-search-') as temporary:
        if full_search:
            print('Regenerating the complete sparse-base grid (no Rust benchmark)...', flush=True)
            base = search_base.search(28, 16, reference['search']['memory_budget_gib'])
            base_path = output / 'regenerated-base-grid.json'
            base_path.write_text(json.dumps(base, indent=2, allow_nan=False) + '\n')
            mode = 'full base-grid numerical search followed by joint wire-size search'
        else:
            base_path = data.materialize_grid('base-grid', Path(temporary))
            base = json.loads(base_path.read_text())
            mode = 'joint wire-size search rerun over recovered base grid; numerical base checks reused'
        joint = search_joint.search(base_path, reference['search']['memory_budget_gib'])
        checks.equal('Table 6 passing base-grid candidates', reference['search']['base_candidates'],
                     len(base['candidates']))
        checks.equal('Table 6 joint candidates', reference['search']['joint_candidates'], joint['candidates_checked'])
        checks.equal('Table 6 base groups', reference['search']['base_groups'], joint['base_groups'])
        era_case = joint['chosen']['case'] if joint['chosen'] else None
        if era_case is None:
            raise ValueError('No fitting ERA joint-search candidate')
        expected_era = next(row for row in reference['table6'] if row['code'] == 'era-corrected')
        keys = ['message_log', 'eta', 'queries', 'terminal_queries', 'output_log', 'output_log_rate',
                'terminal_log', 'index_rows', 'online_rows', 'block_length', 'distance', 'base_parameters']
        compare_parameters('Table 6 ERA selection', expected_era, era_case, keys, checks)
        for key in keys:
            checks.equal(f'Table 6 ERA versus recovered joint grid: {key}',
                         saved_joint['chosen']['case'].get(key), era_case.get(key))
        # The declared input-plan parameters must agree with the regenerated choices.
        plan = json.loads((ROOT / 'artifact/evaluation-plan.json').read_text())['results']['28']
        for code, record in selected.items():
            for key in ['eta', 'queries', 'block_length']:
                checks.equal(f'Submitted plan Table 4 {code}: {key}', record['best'][key],
                             plan['interleaved']['protocols'][f'interleaved-{code}']['best'][key])
        for code, case in [('era-codeswitch', era_case), ('basefold-local', baseline)]:
            for key in ['eta', 'queries', 'terminal_log']:
                checks.equal(f'Submitted plan Table 6 {code}: {key}', case[key],
                             plan['codeswitching']['protocols'][code]['best'][key])
        return dict(table4=selected, table6=dict(era=era_case, basefold=baseline),
                    search_mode=mode, base_grid_sha256=sha256(base_path),
                    joint_candidates=joint['candidates_checked'], base_groups=joint['base_groups'],
                    scope='Expected serialized-size optimization within the recorded finite grid and memory allowance; '
                          'not a global optimum, measured proof, or full soundness certificate.')


def recorded_digests(directory):
    result = {}
    names = {'proof-validation.json', 'proof-manifest.json'}
    for path in directory.rglob('*.json'):
        if path.name not in names:
            continue
        records = json.loads(path.read_text())
        if not isinstance(records, list):
            continue
        for record in records:
            if 'sha256' in record and 'bytes' in record:
                result.setdefault(int(record['bytes']), set()).add(record['sha256'])
    return result


def locate_proof(csv_path, code):
    for path in [csv_path.parent / 'proof.bin', csv_path.parent / f'{code}.proof',
                 csv_path.parent / 'proofs' / f'{code}.proof']:
        if path.is_file():
            return path
    return None


def command_queries(csv_path, code):
    path = csv_path.parent / 'command.json'
    if not path.exists():
        return {}
    command = json.loads(path.read_text())
    if not isinstance(command, list):
        return {}
    names = {'--era-queries': 'queries', '--basefold-queries': 'queries', '--terminal-queries': 'terminal_queries'}
    return {names[value]: int(command[i+1]) for i, value in enumerate(command[:-1]) if value in names}


def compare_measurements(expected_rows, directory, fresh, checks, table):
    directory = Path(directory)
    grouped = {}
    for path in sorted(directory.rglob('*.csv')):
        with path.open() as stream:
            reader = csv.DictReader(stream)
            if not {'accepted', 'proof_bytes', 'commit_ms', 'prove_ms', 'verify_ms'}.issubset(reader.fieldnames or []):
                continue
            for row in reader:
                code = row.get('code') or row.get('protocol')
                key = (code, int(row['message_log']), int(row['eta']))
                grouped.setdefault(key, []).append((path, row))
    digest_records = {} if fresh else recorded_digests(directory)
    comparisons = []
    for expected in expected_rows:
        code = expected['code']
        key = (code, expected['message_log'], expected['eta'])
        samples = grouped.get(key, [])
        checks.equal(f'{table} {code}: accepted samples present', True, bool(samples))
        if not samples:
            continue
        observed = dict(code=code, message_log=key[1], eta=key[2], samples=len(samples),
                        source='new supplied run' if fresh else 'saved reference evidence; no benchmark rerun',
                        csv_paths=sorted({str(path) for path, _ in samples}))
        for path, row in samples:
            checks.equal(f'{table} {code}: accepted', 'true', row['accepted'])
            checks.equal(f'{table} {code}: proof bytes', expected['proof_bytes'], int(row['proof_bytes']))
            for field in ['queries', 'terminal_queries', 'output_log', 'output_log_rate',
                          'terminal_log', 'index_rows', 'online_rows']:
                if field in expected and row.get(field) not in [None, '']:
                    checks.equal(f'{table} {code}: {field}', expected[field], int(row[field]))
                    observed[field] = int(row[field])
            for field, count in command_queries(path, code).items():
                checks.equal(f'{table} {code}: recorded {field}', expected[field], count)
                observed[field] = count
            proof = locate_proof(path, code) if fresh else None
            if fresh:
                checks.equal(f'{table} {code}: proof payload present', True, proof is not None)
                if proof is None:
                    continue
                checks.equal(f'{table} {code}: saved payload bytes', expected['proof_bytes'], proof.stat().st_size)
                digest = sha256(proof)
                observed['hash_check'] = 'SHA-256 recomputed from proof payload; Rust run must verify cryptographically'
            else:
                candidates = digest_records.get(int(row['proof_bytes']), set())
                checks.equal(f'{table} {code}: unambiguous recorded SHA-256', 1, len(candidates))
                digest = next(iter(candidates)) if len(candidates) == 1 else None
                observed['hash_check'] = 'recorded SHA-256 compared; compact evidence omits proof payload'
            checks.equal(f'{table} {code}: proof SHA-256', expected['proof_sha256'], digest)
            observed['proof_sha256'] = digest
        observed['proof_bytes'] = int(samples[0][1]['proof_bytes'])
        observed['timings_ms'] = {}
        for field in ['commit_ms', 'prove_ms', 'verify_ms']:
            value = statistics.median(float(row[field]) for _, row in samples)
            observed['timings_ms'][field] = dict(paper=expected[field], observed=value,
                                                difference=value-expected[field], ratio=value/expected[field])
        observed['total_prover_ms'] = statistics.median(
            float(row['commit_ms']) + float(row['prove_ms']) for _, row in samples)
        if fresh:
            checks.equal(f'{table} {code}: query count recorded', True, 'queries' in observed)
            if 'terminal_queries' in expected:
                checks.equal(f'{table} {code}: terminal query count recorded', True, 'terminal_queries' in observed)
        observed['expected'] = expected
        comparisons.append(observed)
    return dict(directory=str(directory), mode='supplied run' if fresh else 'saved reference evidence',
                rows=comparisons, timing_policy='Timings are displayed with differences/ratios, not exact-match assertions.')


def saved_directory(table):
    candidates = {
        'table3': ['evidence/container-validation/validation/paper22',
                   'artifact_results/2026-10-16-submission-validation/validation/paper22'],
        'table4': ['evidence/interleaved28', 'artifact_results/2026-10-15-aws-r7a4x-n28'],
        'table6': ['evidence/codeswitch28', 'artifact_results/2026-10-16-era-compact'],
    }[table]
    for relative in candidates:
        if (ROOT / relative).is_dir():
            return ROOT / relative
    raise FileNotFoundError(f'No saved evidence for {table}; supply a measurement directory')


def write_figure(rows, directory):
    path = directory / 'figure7.csv'
    fields = ['message_log', 'baseline_kb', 'historical_era_kb', 'corrected_era_kb',
              'restricted_era_kb', 'restricted_chain',
              'difference_kb', 'historical_chain', 'corrected_chain', 'historical_eta',
              'corrected_eta', 'historical_satisfies_strict_shrink']
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value) if isinstance(value, list) else value
                             for key, value in row.items()})
    # Self-contained SVG keeps the analytical reproduction independent of a
    # plotting package or system graphics installation.
    def x(log): return 88 + (log-24) * 60.25
    def y(kb): return 366 - kb / 11000 * 310
    def segment(x1, y1, x2, y2, color):
        length = math.hypot(x2-x1, y2-y1)
        ox, oy = -(y2-y1)/length*1.25, (x2-x1)/length*1.25
        points = [(x1+ox, y1+oy), (x1-ox, y1-oy), (x2-ox, y2-oy), (x2+ox, y2+oy)]
        coordinates = ' '.join(f'{px:.3f},{py:.3f}' for px, py in points)
        return f'<polygon points="{coordinates}" fill="{color}"/>'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="620" height="440" viewBox="0 0 620 440">',
           '<title>Corrected Figure 7: strict-shrink analytical proof-size model</title>',
           '<desc>All five ERA points regenerated with strictly decreasing message sizes. '
           'Terminal BaseFold exponent may reach 18 while ERA exponents remain at least 19. '
           'ERA is smaller than BaseFold at all five sampled sizes. Decimal KB; not measured proof bytes.</desc>',
           '<rect width="620" height="440" fill="white"/>',
           '<g font-family="sans-serif" font-size="13" fill="#17212b">']
    for kb in range(0, 10001, 2000):
        svg += [f'<rect x="88" y="{y(kb):.3f}" width="482" height="1" fill="#dde2e8"/>',
                f'<text x="77" y="{y(kb)+4:.3f}" text-anchor="end">{kb}</text>']
    svg += ['<rect x="87" y="56" width="1" height="310" fill="#17212b"/>',
            '<rect x="88" y="366" width="482" height="1" fill="#17212b"/>']
    for row in rows:
        svg.append(f'<text x="{x(row["message_log"]):.3f}" y="389" text-anchor="middle">{row["message_log"]}</text>')
    for field, color, label in [('baseline_kb', '#c53732', 'Optimized BaseFold'),
                                 ('corrected_era_kb', '#205cc4', 'ERA, strict shrinking')]:
        for first, second in zip(rows, rows[1:]):
            svg.append(segment(x(first['message_log']), y(first[field]),
                               x(second['message_log']), y(second[field]), color))
        for row in rows:
            svg.append(f'<circle cx="{x(row["message_log"]):.3f}" cy="{y(row[field]):.3f}" r="4" fill="{color}"/>')
    svg.append('<rect x="106" y="67" width="238" height="68" fill="white"/>')
    for legend_y, color, label in [(88, '#c53732', 'Optimized BaseFold'), (114, '#205cc4', 'ERA, strict shrinking')]:
        svg += [f'<rect x="120" y="{legend_y-1.25}" width="26" height="2.5" fill="{color}"/>',
                f'<text x="157" y="{legend_y+4}">{escape(label)}</text>']
    svg += ['<text x="329" y="416" text-anchor="middle">Message length (log2 field elements)</text>',
            '<text x="88" y="51" font-size="12">Proof size (decimal KB)</text>',
            '<text x="88" y="31" font-size="16">Strict-shrink analytical model</text>', '</g></svg>']
    (directory / 'figure7.svg').write_text('\n'.join(svg) + '\n')


def markdown_report(report):
    lines = ['# Paper reproduction comparison', '',
             f"Numeric checks: **{'PASS' if report['passed'] else 'FAIL'}** ({len(report['checks'])} checks).", '',
             'No Rust benchmark is started by this command. Saved evidence is labelled below; '
             'supplied run directories are checked against actual proof payloads. Timing differences do not fail reproduction.', '']
    if 'table1' in report:
        lines += ['## Table 1', '', 'Comparisons round the numerical candidate down to the four decimals printed in the paper; raw values remain in report.json.', '',
                  '| Base distance | Repetition | Paper | Regenerated |', '|---:|---:|---:|---:|']
        lines += [f"| {r['base_distance']} | {r['repetition']} | {r['paper']:.4f} | {r['printed']} |" for r in report['table1']]
    if 'analytical' in report:
        lines += ['', '## Table 5', '', '| Protocol | Paper KB | Regenerated KB | Fields | Hashes |', '|---|---:|---:|---:|---:|']
        for name, row in report['analytical']['table5'].items():
            expected = report['reference']['table5'][name]
            lines.append(f"| {name} | {expected['proof_kb']:.3f} | {row['proof_kb']:.3f} | {row['field_elements']:.0f} | {row['hashes']:.0f} |")
        lines += ['', 'The ERA selection has 64 rows, ERA row exponent 26, inverse rate 4.84, '
                  'distance 0.221817, and a switch to BaseFold exponent 25, inverse rate 8, distance 0.742531. '
                  'The BaseFold baseline has 32 rows, row exponent 27, inverse rate 2, and distance 0.152454. '
                  'Both terminate at message exponent 12. These choices are checked against the published reference.']
        lines += ['', '## Figure 7 correction', '',
                  'All five historical ERA points used equal-size chains, outside the paper’s stated strict-shrink construction. '
                  'The new search keeps ERA exponents at least 19 but permits terminal BaseFold exponent 18. '
                  'At 2^24 this gives 2599.616 KB with chain [19, 18], below BaseFold’s 3376.288 KB; '
                  'restricting both minima to 19 gives the previous 5362.784 KB result. '
                  'The strict ERA estimate is smaller at all five sampled sizes. '
                  'These are analytical estimates, not measured wire lengths.', '',
                  '| Message exponent | Published ERA KB | Strict ERA, BF minimum 19 KB | Strict ERA, BF minimum 18 KB | BaseFold KB | Old chain | New strict chain |',
                  '|---:|---:|---:|---:|---:|---|---|']
        lines += [f"| {r['message_log']} | {r['historical_era_kb']:.3f} | {r['restricted_era_kb']:.3f} | {r['corrected_era_kb']:.3f} | {r['baseline_kb']:.3f} | {r['historical_chain']} | {r['corrected_chain']} |" for r in report['analytical']['figure7']]
        lines += ['', 'e508d24 is an exact recovered reproducer; the literal original producer revision and plotting command are not proven.']
    if 'parameter_selections' in report:
        selections = report['parameter_selections']
        lines += ['', '## Tables 4 and 6 parameter choices', '', selections['search_mode'] + '.', '',
                  '| Table | Protocol | eta (log2 rows) | Queries | Output exponent | Terminal exponent | Tail queries |',
                  '|---|---|---:|---:|---:|---:|---:|']
        cases = [('4', code, record['best']) for code, record in selections['table4'].items()]
        cases += [('6', code, case) for code, case in selections['table6'].items()]
        for table, code, case in cases:
            lines.append(f"| {table} | {code} | {case['eta']} | {case['queries']} | {case.get('output_log', '—')} | {case.get('terminal_log', '—')} | {case.get('terminal_queries', '—')} |")
    for table, result in report.get('measurements', {}).items():
        lines += ['', f'## {table}: {result["mode"]}', '',
                  'Each timing cell shows paper → observed milliseconds, followed by the observed/paper ratio.', '',
                  '| Protocol | Queries: paper → observed | Proof bytes: paper → observed | Commit ms | Prove ms | Verify ms |',
                  '|---|---:|---:|---:|---:|---:|']
        hash_notes = []
        for row in result['rows']:
            timings = [f"{v['paper']:.3f} → {v['observed']:.3f} ({v['ratio']:.3f}×)" for v in row['timings_ms'].values()]
            query_text = f"{row['expected']['queries']} → {row.get('queries', 'not recorded')}"
            if 'terminal_queries' in row['expected']:
                query_text += f"; tail {row['expected']['terminal_queries']} → {row.get('terminal_queries', 'not recorded')}"
            lines.append(f"| {row['code']} | {query_text} | {row['expected']['proof_bytes']} → {row['proof_bytes']} | " + ' | '.join(timings) + ' |')
            hash_notes.append(f"- `{row['code']}` SHA-256: `{row.get('proof_sha256')}`. {row.get('hash_check', 'No payload/hash record available')}.")
        lines += [''] + hash_notes
    failed = [item for item in report['checks'] if not item['passed']]
    if failed:
        lines += ['', '## Failed checks', '']
        lines += [f"- {item['check']}: expected `{item['expected']}`, observed `{item['observed']}`." for item in failed]
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory for comparison JSON/Markdown and corrected Figure 7')
    parser.add_argument('--full-search', action='store_true', help='recompute the numerical base grid, rather than reuse its recovered checks')
    parser.add_argument('--paper22-results', type=Path, help='Table 3 run directory containing CSVs and proof payloads')
    parser.add_argument('--interleaved28-results', type=Path, help='Table 4 run directory containing CSVs and proof payloads')
    parser.add_argument('--codeswitch28-results', type=Path, help='Table 6 run directory containing CSVs and proof payloads')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    checks = Checks()
    reference_bytes = (ROOT / 'artifact/paper-reference.json').read_bytes()
    reference = json.loads(reference_bytes)
    report = dict(reference=reference, measurements={}, errors=[],
                  reference_sha256=hashlib.sha256(reference_bytes).hexdigest(),
                  reproduction_script_sha256=sha256(Path(__file__)), python=sys.version)
    import plan_large_iopp as planner
    tasks = [
        ('table1', lambda: table1(reference['table1'], planner, checks)),
        ('analytical', lambda: analytical_results(reference, checks)),
        ('parameter_selections', lambda: parameter_selections(reference, planner, args.output, args.full_search, checks)),
    ]
    for name, task in tasks:
        print(f'Regenerating {name}...', flush=True)
        try:
            report[name] = task()
        except Exception as error:
            report['errors'].append(dict(component=name, error=str(error)))
            checks.equal(f'{name}: completed', True, False)
            print(f'{name}: {error}', file=sys.stderr)
    for table, supplied in [('table3', args.paper22_results), ('table4', args.interleaved28_results),
                            ('table6', args.codeswitch28_results)]:
        try:
            report['measurements'][table] = compare_measurements(
                reference[table], supplied if supplied else saved_directory(table), bool(supplied), checks, table)
        except Exception as error:
            report['errors'].append(dict(component=table, error=str(error)))
            checks.equal(f'{table}: measurement comparison completed', True, False)
    if 'analytical' in report:
        write_figure(report['analytical']['figure7'], args.output)
    report.update(checks=checks.items, passed=checks.passed,
                  search_mode='full numerical base search' if args.full_search else 'recovered base-grid checks reused')
    (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    markdown = markdown_report(report)
    (args.output / 'report.md').write_text(markdown)
    print(markdown)
    return 0 if checks.passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
