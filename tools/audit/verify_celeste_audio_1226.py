"""Actual menu playback of every Celeste cue with no retained media."""
from pathlib import Path
from collections import Counter
import json
import component_celeste_trill_1226 as C
import probe_celeste_trill_1226 as Probe

ROOT=Path(__file__).resolve().parents[2]

def fnv(data):
    h=2166136261
    for v in data:h=((h^v)*16777619)&0xffffffff
    return h

def verify(image,receipt_name,installed=False,cues=tuple(range(14))):
    B=Probe.Old.B.B.C.T.B
    target=B.SHARED/'candidate.nes';script=B.SHARED/'controller.lua'
    baseline=target.read_bytes();idle=script.read_bytes()
    assert baseline==B.ROM.read_bytes() and idle.startswith(b'-- Shared Mesen queue idle.')
    if installed:assert baseline==image
    rom=B.ROM if installed else target
    rows=[];path=ROOT/'docs/qa'/receipt_name
    banks,_=C.P.decode_candidate(image)
    try:
        target.write_bytes(image)
        for cue in cues:
            t=Probe.controller(image,cue)
            t=t.replace('wait(512);diag.armed=false',f"wait({1024 if cue==0 else 384});diag.armed=false")
            t=t.replace('diag.settled_frame=frame;',f'''diag.settled_frame=frame;
 local function bankHash(bank,n)
  local h=2166136261
  for a=0,n-1 do h=((h~emu.read(bank*8192+a,emu.memType.nesWorkRam))*16777619)&0xffffffff end
  return h
 end
 assert(bankHash(5,8192)=={fnv(banks[0])},'Complete native score decode')
 assert(bankHash(6,0x1d00)=={fnv(banks[1][:0x1d00])},'Complete native core and host decode')
''')
            script.write_text(t,encoding='utf-8')
            r=B.Native.run(script,rom,Probe.OUT/'capture',C.H(image),180)
            assert r['passed'] and not r['images'],r['receipt'].get('reason')
            d=r['receipt']['diagnostic'];events=d['registers']
            assert d['max_NMI_depth']==1 and d['NMI_entries']==d['NMI_returns'],('NMI',cue)
            assert d['render_disabled_frames']==0,('blank frames',cue)
            assert not any(x['kind']=='read'and x['address']==0x5015 for x in events)
            songs={s[0x18f]for s in d.get('states',[])}
            expected=banks[1][0x1ca8+cue]
            if cue<13:assert songs=={expected},('Selected song',cue,expected,songs)
            counts=Counter(f"{x['address']:04X}"for x in events if x['kind']=='write')
            assert counts['5000']>200 and counts['5004']>200,('music ticks',cue,counts)
            rows.append(dict(cue=cue,frames=d['end_frame']-d['settled_frame'],writes=dict(counts),
                NMI_entries=d['NMI_entries'],no_nested_NMI=True,blank_frames=0,
                score_bank_exact=True,immutable_engine_host_exact=True,
                observed_song_IDs=sorted(songs),
                script=r['script_SHA256'],emulator=r['emulator_SHA256']))
            report=dict(candidate=C.H(image),installed=installed,complete=len(rows)==len(cues),cues=list(cues),rows=rows,
                scope='Actual controller BGM selection and cue starts. Cadence, NMI and visibility checks. Physical NES audio requires listening retest.')
            path.write_text(json.dumps(report,indent=2)+'\n')
            print('NATIVE_CUE',cue,rows[-1]['frames'],'OK',flush=True)
    finally:
        script.write_bytes(idle);target.write_bytes(baseline)
    return report

if __name__=='__main__':
    image,z=C.build(Probe.Old.B.B.C.T.B.ROM.read_bytes())
    verify(image,'celeste-trill-all-cues-1226.json')
