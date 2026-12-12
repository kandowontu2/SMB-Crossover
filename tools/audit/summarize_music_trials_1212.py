"""Summarize full score proofs without exporting a single packed music stream."""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/music-trials-summary-1212/receipt.json'
H=lambda b:sha256(b).hexdigest()
FILES={
    'parodius-area-scores':'d8b814e39292bc2b8fbe8c6da2033e837eb3a72f1e048f18d02f41ce1256b262',
    'parodius-water-score':'c0219d0325a660c589749c1ff2aa674bfb8b69f68688f79073192a14b65104d1',
    'ff-music-cycles':'1b8f928104807152741fdc89e2a27f27712d652f370761f8599f49b385e738e0',
    'ryu-music-native':'861af8ba077209b13737366dd44a9b23d7029b3164656c838db207f076906cc6',
    'ryu-music-menu':'b90fe9a78f3f5730d089f289935c1cc54a7b4ba5dd01bc4952c9b40c0bfcda6d',
    'ryu-status-music':'06aa78b700d72a864a3360c35dea18c1f9aabb451affafe4d74672f847d08d70',
}


def main():
    summary=dict(files=FILES,source_SHA256=H(Path(__file__).read_bytes()),private_only=True,parodius={})
    count=0
    for name,digest in FILES.items():
        p=ROOT/'build'/(name+'-1212')/'receipt.json'
        data=p.read_bytes()
        assert H(data)==digest,name
        d=json.loads(data)
        assert d['passed'] and d.get('writer_stopped',True)
        for key,h in d['bindings'].items():
            assert H((ROOT/key).read_bytes())==h,key
            count+=1
        if name.startswith('parodius'):
            assert len(d['tracks'])==4
            for r in d['tracks']:
                assert len(r['compiled_streams'])==2
                for part in r['compiled_streams']:
                    raw=bytes.fromhex(part.pop('data'))
                    assert H(raw)==part['SHA256'] and len(raw)==part['packed_bytes']
            summary['parodius'][name]=d
        if name=='ryu-music-native':
            assert [case['original']['native_lag_NMI'] for case in d['cases']]==[32,64]
        if name=='ryu-music-menu':
            assert len(d['cases'][0]['rows'])==41
    assert summary['parodius']['parodius-water-score']['prior_receipt_SHA256']==FILES['parodius-area-scores']
    summary.update(passed=True,source_hashes_checked=count,packed_music_streams_omitted=16)
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(summary,separators=(',',':'))+'\n')
    print('MUSIC_TRIALS',count,H(OUT.read_bytes()))


if __name__=='__main__':
    main()
