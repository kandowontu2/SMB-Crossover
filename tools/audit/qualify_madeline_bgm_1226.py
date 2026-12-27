"""Controller-only native Madeline music/portrait and primary controls."""
from pathlib import Path
from collections import Counter
import json
import qualify_madeline_native_1226 as Native
import probe_celeste_trill_1226 as Probe
import verify_celeste_audio_1226 as Prior
import pack_madeline_music_1226 as Music


def verify(cases=((1,0),(1,6),(1,7),(1,9),(66,0),(66,3))):
    raw,image,_,_=Native.candidate()
    B=Native.Lives.T.B
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    banks,_=Music.P.decode_candidate(image)
    report=dict(candidate_SHA256=Native.H(image),passed=False,rows=[],
        scope='Native controller BGM starts for four new Madeline songs and two unchanged primary controls. No media, emulated-state writes or physical listening claim.')
    path=Path('docs/qa/madeline-bgm-native-1226.json')
    try:
        target.write_bytes(image)
        for hero,cue in cases:
            text=Probe.controller(image,cue)
            assert text.count("r('SoundTestHero')==66")==2
            text=text.replace("r('SoundTestHero')==66",f"r('SoundTestHero')=={hero}")
            text=text.replace('wait(512);diag.armed=false','wait(384);diag.armed=false')
            text=text.replace('diag.settled_frame=frame;',f'''diag.settled_frame=frame;
 local function hashBank(bank,n)
  local h=2166136261
  for a=0,n-1 do h=((h~emu.read(bank*8192+a,emu.memType.nesWorkRam))*16777619)&0xffffffff end
  return h
 end
 assert(hashBank(5,8192)=={Prior.fnv(banks[0])},'Exact native score bank')
 assert(hashBank(6,0x1d00)=={Prior.fnv(banks[1][:0x1d00])},'Exact native core bank')
''')
            script.write_text(text,encoding='utf-8')
            result=B.Native.run(script,target,Path('build/madeline-1226/capture'),Native.H(image),180)
            assert result['passed'] and not result['images'],result['receipt'].get('reason')
            diag=result['receipt']['diagnostic']
            expected=(Music.MADELINE if hero==1 else Music.PRIMARY)[cue]
            songs={state[0x18f] for state in diag.get('states',[])}
            assert songs=={expected},('Native song',hero,cue,expected,songs)
            assert diag['max_NMI_depth']==1 and diag['NMI_entries']==diag['NMI_returns']
            assert diag['render_disabled_frames']==0
            assert not any(event['kind']=='read' and event['address']==0x5015 for event in diag['registers'])
            writes=Counter(f"{event['address']:04X}" for event in diag['registers'] if event['kind']=='write')
            assert writes['5000']>200 and writes['5004']>200
            report['rows'].append(dict(hero=hero,cue=cue,song=expected,frames=384,
                exact_score_and_core=True,blank_frames=0,no_nested_NMI=True,writes=dict(writes),
                script_SHA256=result['script_SHA256'],emulator_SHA256=result['emulator_SHA256']))
            path.write_text(json.dumps(report,separators=(',',':'))+'\n')
            print('MADELINE_BGM',hero,cue,expected,'PASS',flush=True)
        report['passed']=True
        path.write_text(json.dumps(report,separators=(',',':'))+'\n')
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    return report


if __name__=='__main__':verify()
