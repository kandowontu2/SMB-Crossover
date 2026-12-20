"""Controller-only repeated lives with charged stars and landing-aware jumps."""
import runpy
import sys
from unittest.mock import patch
import study_lives_map_init_1215 as audit
import study_gimmick_mirror_1215 as gm

original = audit.extended


def route(lua, attack):
    text = original(lua, attack)
    # The stock four-Main probe ends on a partial video frame and stops
    # counting on respawns. Count whole intervening frames for every card.
    frame = " frame=frame+1;assert(frame<=2600,'Physical bound')"
    assert text.count(frame) == 1
    text = text.replace('local controllerRead=false', '''local polled=false
emu.addMemoryCallback(guarded(function(a)
 local m=qm.maps
 if not m or not m.card or m.entry then return end
 local p=emu.convertAddress(a)
 if not p or p.memType~=emu.memType.nesWorkRam or p.address//8192~=6 then return end
 m.cache=m.cache or {}
 local state=string.format('%02x/%d/%d/%d/%d/%s',r(0xdf3d),r(0xde31),r(0xde50),r(0x773),r(0x73f),
   table.concat({r(0xdec6),r(0xdec8),r(0xdec9),r(0xdec7),r(0xdecd),r(0xded8)},','))
 if m.lastCache~=state and #m.cache<24 then
  table.insert(m.cache,{frame-m.card,state});m.lastCache=state
 end
end),emu.callbackType.exec,0xdf3c)
emu.addMemoryCallback(guarded(function(a)
 local m=qm.maps
 if not m or not m.card or (m.entry and frame>m.entry+12) then return end
 local p=emu.convertAddress(a)
 if not p or p.memType~=emu.memType.nesWorkRam or p.address//8192~=6 then return end
 m.missing=m.missing or {}
 if #m.missing<40 then table.insert(m.missing,{frame-m.card,r(0xde51)}) end
end),emu.callbackType.exec,0xd644)
emu.addMemoryCallback(guarded(function() polled=true end),emu.callbackType.read,0x4016)
local controllerRead=false''').replace(frame,frame+'''
 local cm=qm.maps
 if cm and cm.card and not cm.entry then
  cm.timer=cm.timer or {}
  local value=r(0x79d)
  if cm.lastTimer~=value or cm.lastTask~=r(0x73f) then
   table.insert(cm.timer,{frame-cm.card,value,r(0x77c),r(0x73f),r(0x773)})
   cm.lastTimer=value
   cm.lastTask=r(0x73f)
  end
 end
 if cm and cm.card and frame>cm.card+1 then
  if not cm.entry and r(0x771)==1 and r(0x773)==3 then cm.entry=frame end
  local key=not cm.entry and 'cardWindow' or frame==cm.entry and 'boundary' or 'stageWindow'
  if not cm.entry or frame<=cm.entry+8 then
   local w=cm[key] or {frames=0,misses=0}
   w.frames=w.frames+1
   if not polled then w.misses=w.misses+1 end
   cm[key]=w
  end
 end
 polled=false
''')
    start = text.index('  emu.setInput({right=playing')
    end = text.index('  return', start)
    text = text[:start] + '''
  local x=256*r(0x5c)+r(0x75)
  local grounded=r(0x5c26)>=128
  local star=r(0x5c0d)
  local m=qm.maps
  if #runs>=3 then
   emu.setInput({right=playing,a=playing and age%68>=16 and age%68<62,b=playing and age%12<6},0)
  else
   local obstacle=(x>=166 and x<274) or (x>=396 and x<477) or (x>=552 and x<643)
     or (x>=684 and x<791) or (x>=852 and x<963)
   if playing and obstacle and grounded and (r(0x5c39)&128)==0 and age>=(m.nextJump or 0) then
    m.press=age;m.nextJump=age+10
   end
   local jump=age-(m.press or -99)
   if star>=169 then m.wait=true elseif star==0 then m.wait=false end
   emu.setInput({right=playing,a=playing and (jump<5 or r(0x5c16)>=128),
    b=playing and not m.wait},0)
  end
''' + text[end:]
    text = text.replace('   qm.maps.play=age', '''   qm.maps.play=age
   if age%120==0 then
    qm.maps.route=qm.maps.route or {}
    table.insert(qm.maps.route,{age,256*r(0x5c)+r(0x75),r(0xbd),r(0xdc),r(0x75f),r(0x5c01),r(0x5c0d),r(0x5c26)})
   end''')
    return text.replace('frame<=2600','frame<=8200').replace('first_stage_frame>=1520','first_stage_frame>=7100')


if __name__ == '__main__':
    choice = '--installed-control' if '--installed' in sys.argv else '--mirror'
    component = gm.parent if '--parent' in sys.argv else gm
    if '--refill' in sys.argv:
        import study_gimmick_refill_1215 as component
    if '--combined' in sys.argv:
        import study_music_refill_fetch_1215 as component
    if '--standalone' in sys.argv:
        import compose_gimmick_refill_only_1215 as component
    if '--scheduled' in sys.argv:
        from compose_gimmick_refill_only_1215 import Scheduled as component
    if '--clear' in sys.argv:
        import study_gimmick_clear_1215 as component
    if '--stage-refill' in sys.argv:
        import study_stage_refill_1215 as component
        if '--tokens' in sys.argv:
            import study_stage_tokens_1215 as component
    with (patch.object(audit,'extended',route),
          patch.dict(sys.modules,study_lives_mirror_palette_1215=component),
          patch.object(sys,'argv',[__file__,choice,'MR GIMMICK'])):
        runpy.run_module('study_lives_phase_cost_1215',run_name='__main__')
    if any(flag in sys.argv for flag in ('--refill','--combined','--standalone','--scheduled','--clear','--stage-refill')):
        import json
        from pathlib import Path
        data = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
        digest = audit.T.H(component.compose(audit.T.B.ROM.read_bytes()))
        runs = data['lives_init_repeat'][digest]['MR GIMMICK']['maps']
        print(digest, [m.get('missing') for m in runs])
        assert [m['lives'] for m in runs]==[2,1,0] and runs[-1]['play']==120
        for m in runs:
            assert m['early']==0 and m['written']==[416]*5
            assert m['cardWindow']['frames']>=140 and m['cardWindow']['misses']==0
            assert m['boundary']==dict(frames=1,misses=0)
            assert m['stageWindow']['frames']==8
            pages = m['cache'][-2][1].split('/')
            assert pages[1]=='0' and pages[3:5]==['1','12']
            slots = [int(x) for x in pages[-1].split(',')]
            assert len(set(slots))==6 and max(slots)<8
        print('Misses in first eight gameplay frames', [m['stageWindow']['misses'] for m in runs])
