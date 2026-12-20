"""Observe live roster and map lifetimes together on controller starts."""
import sys
import json
from pathlib import Path
from unittest.mock import patch
import profile_lives_map_window_1215 as window
import study_card_schedule_1215 as schedule
import study_lives_map_init_1215 as maps


def observer():
    hook = maps.HOOK.replace('  if base then', '''  if pc>=0xb3ae and pc<=0xb3c6 and (pc-0xb3ae)%3==0
    and emu.convertAddress(pc).address==3*8192+pc-0xa000 and r(pc-3)==0x9d then
   local addr=r(pc-2)+256*r(pc-1)+s['cpu.x']
   assert(not pending and a==((r(pc-1)<<8)|(addr&255)))
   pending={addr=addr,pc=pc}
   return
  end
  if base then''')
    assert hook != maps.HOOK
    hook = hook.replace(
        'indexedStoreReads=0}', 'indexedStoreReads=0};window.maps=qm.maps')
    roster = window.ROSTER.replace('  window.hits=window.hits+1', '''
  local offset=p.address-0xc06
  if offset<768 and offset%256<182 then
   local pc=emu.getState()['cpu.pc']
   -- Original scene initialization explicitly writes these two zeros.
   if op==emu.callbackType.write and v==0 and
    ((a==0x6c09 and pc==0xb8b5) or (a==0x6c0a and pc==0xb8b8))
    then window.zeros=window.zeros+1
   else
    local k=table.concat({op,a,pc,v,emu.convertAddress(pc).address//8192},'/')
    window.overlap=window.overlap or {}
    window.overlap[k]=(window.overlap[k] or 0)+1
   end
  end
  window.hits=window.hits+1''')
    assert roster != window.ROSTER
    return roster + hook + '''
window.zeros=0
window.entered=0
emu.addMemoryCallback(guarded(function(a)
 if window.start then window.entered=window.entered+1 end
end),emu.callbackType.exec,0xedc4)
window.guards=0
window.banks={}
emu.addMemoryCallback(guarded(function(a)
 if not window.start then return end
 local p=emu.convertAddress(a)
 if not p or p.memType~=emu.memType.nesPrgRom then return end
 local b=p.address//8192
 if b~=43 and b~=109 and b~=110 and b~=125 and b~=127 then return end
 assert(r(0x13b)==0,'nonempty catchup marker')
 window.guards=window.guards+1
 window.banks[tostring(b)]=true
end),emu.callbackType.exec,0xedcf)
'''


def audit(controls=False):
    raw = window.T.B.ROM.read_bytes()
    image = schedule.compose(raw)
    assert schedule.inverse(image)==raw
    roster = window.T.Q.R.PREV.roster(image)
    data = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    rows = data['early_window_1215'][window.T.H(image)]
    baseline = data['early_window_1215'].get(window.T.H(raw),{})
    missing = []
    for name in roster:
        row = rows.get(name,{})
        if 'zeros' not in row:
            missing.append(name)
            continue
        assert row['zeros']==2 and row['marker'][0]==[0,0x87d5,177], (name,row)
        if row['owner']:
            assert row['task']==177 and row['maps']['early']==0, (name,row)
            assert row['maps']['written']==[416]*5, (name,row)
        assert row['guards']<=row['entered']
        if controls and row.get('overlap'):
            if 'zeros' not in baseline.get(name,{}):
                missing.append(name)
                continue
            prior = baseline[name].get('overlap',{})
            for key,count in row['overlap'].items():
                assert prior.get(key)==count, (name,key,count,prior)
                assert key.split('/')[3]=='0', (name,key)
            # The original scene writes two zeros from a different call site.
            for key in prior.keys()-row['overlap'].keys():
                op,addr,pc,value,bank=map(int,key.split('/'))
                assert op==1 and addr in (0x6c09,0x6c0a) and value==0 and bank==126, (name,key)
    print('Validated',len(roster)-len(missing),'remaining',len(missing),flush=True)
    if not missing:
        assert len(rows)==len(roster)==101
        assert {int(k) for r in rows.values() for k in r['banks']}=={43,109,110,125,127}
        assert sum(bool(r.get('maps')) for r in rows.values())==93
        print('Catch-up writes',sum(r['guards'] for r in rows.values()),
              'overlapping accesses',sum(sum(r.get('overlap',{}).values()) for r in rows.values()))
    return missing


if __name__ == '__main__':
    from types import SimpleNamespace
    names=sys.argv[1:]
    component=schedule
    if names==['--controls']:
        names=audit(True)[:15]
        component=SimpleNamespace(compose=bytes,inverse=bytes)
    if names==['--next']:
        names=audit()[:15]
    if names in (['--check'],['--paired']):
        assert not audit(names==['--paired'])
        sys.exit()
    with patch.object(window,'ROSTER',observer()):
        if names:
            window.run(names,component)
