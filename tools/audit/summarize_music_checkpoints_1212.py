"""Export just verification counts, addresses and hashes from two private trials."""
import json
from hashlib import sha256
from pathlib import Path
import summarize_parodius_compact_numeric_1212 as P

ROOT=P.ROOT
OUT=ROOT/'build/music-checkpoints-1212/receipt.json'
H=lambda b:sha256(b).hexdigest()


def main():
    pa=P.numeric_receipt()
    assert pa['raw_receipt_SHA256']=='df6463b8b737faf51b313b48acb311f17851236f4f67673ffa8fea92c8f48a33'
    d=json.loads(P.SOURCE.read_bytes())
    plan=d['adapter_plan']
    w=plan['production_prototype']
    assert plan['stable'] and plan['writer_stopped'] and not w['mounted']
    assert all(H((ROOT/k).read_bytes())==v for k,v in pa['source_bindings'].items())
    pa['prototype']=dict(core_bytes=int(w['core_bytes']),core_SHA256=w['core_SHA256'],
        writer_bytes=int(w['E_writer']['bytes']),bridge_bytes=int(w['E_bridge']['bytes']),
        writer_tests=int(plan['writer_ABI']['cases']),flags_tests=int(plan['API_input_I']['cases']))
    assert (pa['paired_calls'],pa['ordered_APU_stores'])==(87130,327289)
    data=(ROOT/'build/ryu-music-cycles-1212/receipt.json').read_bytes()
    r=json.loads(data)
    n=json.loads((ROOT/'docs/qa/ryu-cycles-native-1212.json').read_bytes())
    assert r['passed'] and r['writer_stopped'] and r['complete'] and n['passed']
    assert r['candidate_SHA256']==n['candidate_SHA256']
    assert all(H((ROOT/k).read_bytes())==h for k,h in r['bindings'].items())
    stages=r['stages']
    assert all(s['passed'] for s in stages.values())
    ry=dict(passed=True,installed=False,raw_receipt_SHA256=H(data),candidate_SHA256=r['candidate_SHA256'],
        original_calls=int(stages['component']['original_source_pairs']['paired_calls']),
        register_cases=int(stages['component']['six_cell_public_loan']['cases']),
        paired_NMI=int(stages['NMI_pairs']['total_pairs']),
        status_cases=sum(stages['lifetime']['status']['cases'].values()),
        IRQ=int(stages['IRQ']['unmasked_vectors']),
        sources={k:v for k,v in r['bindings'].items() if 'ryu' in k.lower() and k.endswith('1212.py')},
        Mesen=[dict(name=c['name'],lag=int(c['original']['native_lag_NMI']),
            peak_cycles=int(c['original']['max_API_cycles'])) for c in n['cases']])
    q=dict(passed=True,installed=False,Parodius=pa,Ninja_Gaiden=ry,
           source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PRIVATE_TRIALS',OUT.stat().st_size,H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
