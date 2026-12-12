"""Reconcile the older turtle drum study with the exact post-WWF bank.
Read the retained source sample and named receipts only. No ROM output.
"""
import importlib
import json
from pathlib import Path
import study_tmnt_e110_overlay_1211 as Old
import run_wwf_continuous_1212 as Latest

ROOT,H=Old.ROOT,Old.H
OUT=ROOT/'build/tmnt-e110-current-1212/receipt.json'
STEPS=('wwf_continuous_1212','scrooge_fast_1212','pit_fast_1212','parodius_area_1212',
       'rogue_next_music_1212','rogue_reader_music_1212','sky_music_1212','legacy_area_music_1211',
       'area_music_1211')


def main():
    raw=Latest.C.compose(Latest.C.parent())
    assert H(raw)==Latest.PIN
    initial=ROOT/'docs/qa/tmnt-e110-overlay-1211.json'
    closure=ROOT/'docs/qa/tmnt-dmc-closure-1211.json'
    old=json.loads(initial.read_bytes())
    assert old['passed'] and H(closure.read_bytes())==Old.CLOSURE
    assert old['current_ROM_SHA256']==Old.CURRENT
    start=Old.Joint.off(110,0xe000)
    assert start==16+110*8192
    now=raw[start:start+8192]
    sample=bytes(Old.M.program()['images']['TN_TAIL'][0x40:0xc1])
    assert H(sample)==old['TMNT_sample_SHA256'] and len(sample)==129
    root=ROOT/'reference/crossover2/extracted/binaryData/239_com.explodingRabbit.cross.games.GameNinjaGaiden_Nsf.bin'
    ng=root.read_bytes()
    assert H(ng)=='dbff6199418a16712d6b427995bc1b8b9076c5914b7a40d632959fbd12e70188'
    paths=[Path(__file__),Path(Old.M.__file__),Path(Old.__file__),Path(Old.Joint.__file__),initial,closure,root]
    changes=[]
    for name in STEPS:
        m=importlib.import_module('compose_'+name)
        prev=m.inverse(raw)
        assert H(prev)==m.PARENT and m.compose(prev)==raw
        a,b=prev[start:start+8192],raw[start:start+8192]
        diff=[0xe000+i for i,(x,y) in enumerate(zip(a,b,strict=True))if x!=y]
        changes.append(dict(layer=name,parent=H(prev),candidate=H(raw),E110_edits=len(diff),
                            spans_changed_in_sample=sum(0xfcc0<=v<0xfd41 for v in diff),
                            low=min(diff,default=None),high_inclusive=max(diff,default=None)))
        paths.append(Path(m.__file__))
        raw=prev
    base=raw[start:start+8192]
    assert H(raw)==Old.CURRENT and H(base)==old['current_E110_SHA256']
    def place(bank):
        out=bytearray(bank)
        out[0x1980:0x1c81]=ng[128:128+769]
        out[0x1cc0:0x1d41]=sample
        return bytes(out)
    assert H(place(base))==old['conditional_post_Ryu_TMNT_E110_SHA256']
    assert now[0x1980:0x1d80]==base[0x1980:0x1d80]
    candidate=place(now)
    assert candidate[:0x1980]==now[:0x1980] and candidate[0x1d41:]==now[0x1d41:]
    assert candidate[0x1c81:0x1cc0]==now[0x1c81:0x1cc0]
    for r in old['SMB3_E110_samples_exact']:
        a,b=r['CPU_half_open']
        assert H(candidate[a-0xe000:b-0xe000])==r['SHA256']
    register=old['source4012']+0xf2
    first=0xc000+register*64
    assert first==0xfcc0 and candidate[first-0xe000:first-0xe000+129]==sample
    q=dict(passed=True,source_only=True,lease_granted=False,ROM_files=0,ROM_SHA256=Latest.PIN,
           bindings={p.name:H(p.read_bytes()) for p in paths},history=changes,live_E110_SHA256=H(now),
           sample_SHA256=H(sample),reference_E110_SHA256=H(base),conditional_E110_SHA256=H(candidate),
           source_4012=1,relocated_4012=register,bytes=len(sample),sample_already_installed=sample==now[0x1cc0:0x1d41],
           CPU_half_open=[first,first+len(sample)],file_half_open=[start+0x1cc0,start+0x1d41],
           protected_SMB3_samples=len(old['SMB3_E110_samples_exact']),
           scope='Only a geometry and lineage check. Preserves the changed current E110 code and space for 769 Ninja Gaiden bytes. '
                 'No sample publisher, bank lifetime, source-reader retirement, DMA timing or turtle integration claim.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,indent=2)+'\n')
    print('Conditional E110 geometry',q['live_E110_SHA256'],q['sample_already_installed'],
          [(r['layer'],r['E110_edits'])for r in changes if r['E110_edits']])


if __name__=='__main__':main()
