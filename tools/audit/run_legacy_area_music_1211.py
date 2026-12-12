"""Real Audio Test controls, five selections each and three long-play probes."""
import json
from pathlib import Path
import compose_legacy_area_music_1211 as C

A,B,Menu=C.Prior,C.Prior.B,C.Prior.Menu
PIN='a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
OUT=C.ROOT/'build/legacy-area-music-native-1211/receipt.json'


def controller(image):
    text=Menu.controller(image)
    once=A.once
    index,song=[Menu.E.W.address(Menu.E.W.Symbols.bundle(),key) for key in ('SoundTestIndex','RgAudioSong')]
    text=once(text,'local function wait(n)',r'''
local tone,hash,lastTone
emu.addMemoryCallback(guarded(function(addr,v)
 if active and addr%4>=2 then
  tone=tone+1;lastTone=nmis
  hash=((hash~(addr*256+v)~(nmis<<16))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x4000,0x400b)
local function wait(n)''')
    text=once(text,' for i,name in ipairs(heroes)do',"""
 for i=1,7 do press('down')end
 for i=8,13 do
 for cue=0,4 do
  local name=heroes[i]..' '..tostring(cue)
  local long=(i==8 and (cue==2 or cue==4))or(i==10 and cue==4)
  assert(emu.read(%d,emu.memType.nesDebug)==cue,'Selected cue')
  tone,hash,lastTone=0,2166136261,0
"""%index)
    text=once(text,"active=true;press('a');wait(240)","active=true;press('a');wait(240)\n  local intro=hash\n  if long then wait(3600)end")
    text=once(text,"active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
        """local row=results[#results]
  row.tone_writes=tone;row.pitch_hash=intro;row.last_note=lastTone;row.long=long
  row.song=emu.read(%d,emu.memType.nesDebug)
  assert(tone>0 and nmis-lastTone<140,'Pitch stalled '..name..' '..nmis..' '..lastTone)
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  if cue<4 then press('right')else press('down')end"""%song)
    text=once(text," print('PASS sustained sound menu '..name)"," print('PASS sustained sound menu '..name)\n end")
    text=once(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
              "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    text=text.replace('Controller-only37 overworld','30 Zelda and Castlevania area').replace(
        'Sustained sound menu all37','Five themes per character').replace('frame<16000','frame<24000')
    A.Prev.LuaRuntime().compile(text)
    return text


def run(mode='candidate',out=OUT):
    assert mode in ('candidate','downloads')
    installed=B.ROM.read_bytes()
    raw=C.parent()
    image=C.compose(raw)
    assert C.H(image)==PIN and C.inverse(image)==raw
    assert installed==(image if mode=='downloads' else raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    report=dict(passed=False,mode=mode,parent_SHA256=C.PARENT,candidate_SHA256=PIN,
                bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                          (__file__,C.__file__,A.__file__,Menu.__file__,Menu.BASE,B.Native.__file__)})
    try:
        target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        result=report['result']=B.Native.run(script,B.ROM if mode=='downloads' else target,
                                             B.SHARED/'capture',PIN,300,long_no_capture=True)
        obs=result['receipt']
        assert result['passed'] and not result['images'] and not result['outputs_written'],obs['reason']
        rows=obs['results']
        assert len(rows)==30 and sum(r['long'] for r in rows)==3
        for i,name in enumerate(C.HEROES):
            group=rows[5*i:5*i+5]
            assert [r['song'] for r in group]==list(C.TABLES[int(i>=2)][2][:5]),(name,group)
            assert len({r['pitch_hash'] for r in group})==5,name
            assert all(r['ticks']==r['nmis'] and r['static_frames']==30 and r['ticks']>=(3800 if r['long'] else 270) for r in group)
            print('PLAYLIST',name,[r['song'] for r in group],flush=True)
        assert all(C.H(Path(k).read_bytes())==v for k,v in report['bindings'].items())
        report.update(passed=True,max_cycles=max(r['max_NMI_cycles'] for r in rows),audio_ticks=sum(r['ticks'] for r in rows))
    except BaseException as e:
        report['failure']=repr(e)[:800]
        raise
    finally:
        script.write_bytes(previous)
        target.write_bytes(installed)
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(report,separators=(',',':'))+'\n')
        print('LEGACY_NATIVE',report['passed'],C.H(out.read_bytes()),flush=True)
    return report


if __name__=='__main__':
    run()
