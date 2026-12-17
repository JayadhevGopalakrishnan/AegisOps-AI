"""AegisOps V2 benchmark: run against the existing local FastAPI server.
No memory writes. Synthetic incidents only. No API keys required in this script.
"""
import argparse
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

CASES = [
    {"id": "BENCH-001", "kind": "related", "incident": "BENCH-001 | checkout-worker | repeated restarts after rollout v2.8.1. RSS grows gradually; container termination reason OOMKilled. Cache hit rate falling.", "expected": "Prioritize unbounded cache growth / disabled eviction as a hypothesis; cite INC-101, verify cache settings and propose bounded cache only after verification."},
    {"id": "BENCH-002", "kind": "related", "incident": "BENCH-002 | checkout-api | deployment v2.8.1; sustained RSS increase from 240 MiB to 490 MiB under steady traffic; cache misses rise and pods restart with OOMKilled.", "expected": "Recall INC-101, prioritize checking eviction and cache limits, distinguish prior staging success from current confirmation."},
    {"id": "BENCH-003", "kind": "unrelated", "incident": "BENCH-003 | billing-api | requests fail with PostgreSQL connection refused after database maintenance; memory is stable; no container restarts or cache anomalies.", "expected": "Prioritize database connectivity, not cache eviction; if INC-101 is recalled, explicitly treat it as irrelevant."},
]


def analyze(base, incident, enabled):
    body = json.dumps({"incident": incident, "use_memory": enabled}).encode()
    req = Request(base.rstrip('/') + '/api/analyze', data=body, headers={'Content-Type': 'application/json'}, method='POST')
    start = time.perf_counter()
    with urlopen(req, timeout=180) as response:
        data = json.load(response)
    data['elapsed_seconds'] = round(time.perf_counter() - start, 2)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url', default='http://127.0.0.1:8000')
    p.add_argument('--output', default='benchmark_results_v2.json')
    args = p.parse_args()
    rows = []
    output = Path(args.output)
    for case in CASES:
        row = dict(case)
        rows.append(row)
        print(f"\n{case['id']} ({case['kind']})", flush=True)
        for mode, enabled in [('baseline', False), ('hindsight', True)]:
            try:
                row[mode] = analyze(args.url, case['incident'], enabled)
                result = row[mode]
                print(f"  {mode}: {result['elapsed_seconds']}s, {len(result.get('memories', []))} accepted memories", flush=True)
                audit = result.get('memory_audit', {})
                if enabled and audit:
                    print(f"    Gate: {audit.get('status')}; retrieved={audit.get('retrieved_count')}, duplicates={audit.get('duplicates_removed')}, accepted={audit.get('accepted_count')}, rejected={audit.get('rejected_count')}", flush=True)
                    print('    Reason:', audit.get('reason'), flush=True)
            except (HTTPError, URLError, TimeoutError, ValueError) as exc:
                row[mode] = {'error': str(exc)}
                print(f'  {mode}: failed ({exc})', flush=True)
            output.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
        memories = row.get('hindsight', {}).get('memories', [])
        row['inc_101_accepted'] = any('INC-101' in m.upper() for m in memories)
        print('  INC-101 accepted:', row['inc_101_accepted'], flush=True)
        print('  Expected:', case['expected'], flush=True)
        output.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'\nSaved {output.resolve()}')
    print('Review analyses against expected behavior. Recall and latency alone do not measure diagnostic accuracy.')
    return int(any('error' in row[mode] for row in rows for mode in ('baseline', 'hindsight')))


if __name__ == '__main__':
    raise SystemExit(main())
