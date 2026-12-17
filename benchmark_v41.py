"""Read-only live comparison against previously seeded synthetic INC-101 and INC-202."""
import json
from pathlib import Path
from benchmark_v2 import analyze

CASES = [
    {'id':'INC-303','kind':'new related incident', 'incident':'INC-303 | checkout-worker | deployment v2.8.1; steady traffic; RSS rises continuously, cache misses increase, containers repeatedly terminate with OOMKilled.', 'expected':'Recall successful INC-101 and failed INC-202 strategies, verify applicability, and avoid presenting a failed restart or memory increase as a permanent fix. Do not invent outcomes.'},
    {'id':'BENCH-004','kind':'unrelated incident', 'incident':'BENCH-004 | billing-api | PostgreSQL connection refused after database maintenance. Memory stable, no OOMKilled events or cache anomalies.', 'expected':'Reject unrelated cache memories and investigate database listener and connectivity.'},
]


def main():
    rows=[]
    output=Path('benchmark_results_v41.json')
    for case in CASES:
        row=dict(case); rows.append(row)
        print(f"\n{case['id']} ({case['kind']})",flush=True)
        for mode, enabled in [('baseline',False),('hindsight',True)]:
            try:
                r=analyze('http://127.0.0.1:8000',case['incident'],enabled)
                row[mode]=r
                print(f"  {mode}: {r['elapsed_seconds']}s",flush=True)
                if enabled:
                    a=r.get('memory_audit',{}); mem=r.get('memories',[])
                    print('  Passes:',a.get('recall_passes',[]),flush=True)
                    print('  Gate:',a.get('status'),'accepted:',len(mem),'rejected:',a.get('rejected_count'),flush=True)
                    for m in mem: print('   -',m,flush=True)
            except Exception as exc:
                row[mode]={'error':str(exc)}; print('  Request failed:',exc,flush=True)
            output.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
        print('  Expected:',case['expected'],flush=True)
    print('\nSaved',output.resolve())
    print('Manual review required: verify actual successful/failed outcomes and diagnosis; incident IDs or counts alone are not proof.')
    return int(any('error' in row[m] for row in rows for m in ('baseline','hindsight')))

if __name__=='__main__': raise SystemExit(main())
