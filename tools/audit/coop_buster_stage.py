"""Controller-only 1-1 routes for the existing P2 Mega Man and Proto Man."""
import json
from pathlib import Path

import coop_mega_probe
import coop_stage


# Packed CHR table from the private MMC5 image, logical indices 64..79.
MEGA_MAP = dict(enumerate((53,54,63,55,65,56,57,64,58,62,59,60,61,61,63,65),64))
MODES = ('mega', 'proto')
MAIN_SAMPLE = "qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"


def route(text, row, mode):
    """Accept the private controller text before its Mega Man transformation."""
    assert mode in MODES, mode
    assert row['name'] in ('MARIO', 'LUIGI'), row['name']
    lead = 0 if row['name'] == 'MARIO' else 8
    second = 129 if mode == 'proto' else 1
    if mode == 'mega':
        from coop_second_guest import mega_frames
        frames = mega_frames()
        pages = sorted({MEGA_MAP[frames[i * 32]] for i in range(14)})
    else:
        # STAND, WALK1..3, JUMP, SHOOT and JUMPSHOOT in the native reader.
        pages = [256, 257, 258, 259, 264, 260, 265]

    text = coop_mega_probe.route(text, row, mode)
    # Moving shots need not leave two pellets in the stationary opening pose.
    stationary = "if n==50 then assert(pellets==2,'missing Buster graphics') end"
    assert stationary in text
    text = text.replace(stationary, '')
    if mode == 'proto':
        # Its opening-only observer also sees later lives-card publications.
        # Replace it with the active-game observer shared by both modes below.
        start = text.index('\nlocal upper=0\nemu.addMemoryCallback(')
        end = text.index('end),emu.callbackType.write,0x5127,0x5130)', start)
        text = text[:start] + text[end + len('end),emu.callbackType.write,0x5127,0x5130)'):]

    text = coop_stage.route(text, False, mode)
    # The generic stage fallback authenticates Pit pages. Both Buster actors
    # have their own native pose pages and encoded P2 identities.
    start = text.index('\nemu.addMemoryCallback(guarded(function(a,v)\n if not qm.arrived then return end')
    end = text.index('end),emu.callbackType.write,0x5127)', start)
    text = text[:start] + text[end + len('end),emu.callbackType.write,0x5127)'):]
    assert text.count(MAIN_SAMPLE) == 1
    sample = """
 do
  local n=#qm.stage_Main_costs
  if n>20 and r(15)==8 and r(0x5d9c)==194 then
   assert(r(0x6002)==LEAD and r(0x730a)==LEAD//8,'Buster lead identity')
   assert(r(0x768)==SECOND and r(0x76b)==0 and r(0x5fe0)==0,'Buster P2 identity')
   qm.busterIdentityChecks=(qm.busterIdentityChecks or 0)+1
   if qm.arrived and r(0x761)==1 and n>qm.arrived then
    qm.busterReentry=qm.busterReentry or {first=n,last=n,updates=0}
    qm.busterReentry.last=n
    qm.busterReentry.updates=qm.busterReentry.updates+1
   end
   local pellets=0
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)==0x58 and r(i+2)==3 and
       (r(i)==r(0x5db0) and r(i+3)==r(0x5dae) or
        r(i)==r(0x5db1) and r(i+3)==r(0x5daf)) then pellets=pellets+1 end
   end
   if pellets>0 then
    local data=''
    for j=0x180,0x19f do data=data..string.format('%02x',emu.read(qm.shared*1024+j,emu.memType.nesChrRom)) end
    assert(data=='0000000000000000000000000000182400000000000000002418000000000000','Unexpected Buster shot pixels '..data)
    qm.busterShotChecks=(qm.busterShotChecks or 0)+1
   end
  end
 end
""".replace('LEAD', str(lead)).replace('SECOND', str(second))
    text = text.replace(MAIN_SAMPLE, MAIN_SAMPLE + sample)
    text += """
local busterPages={PAGES}
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.stage_Main_costs or #qm.stage_Main_costs<=20 or r(15)~=8 or r(0x5d9c)~=194 then return end
 local page=qm.upper*256+v
 assert(r(0x768)==SECOND,'Buster CHR owner')
 assert(busterPages[page] and page==PHYSICAL,'Buster CHR '..page..' low '..r(0x14e))
 qm.busterPages=qm.busterPages or {}
 qm.busterPages[tostring(page)]=r(0x14e)
 if qm.arrived and r(0x761)==1 then
  qm.reentryPages=qm.reentryPages or {}
  qm.reentryPages[tostring(page)]=r(0x14e)
  qm.reentryWrites=(qm.reentryWrites or 0)+1
  qm.reentryVariant=r(0x76b)
 end
end),emu.callbackType.write,0x5127)
""".replace('PAGES', ','.join(f'[{p}]=true' for p in pages)).replace('SECOND', str(second)).replace('PHYSICAL', '256+r(0x14e)' if mode=='proto' else '({'+','.join(f'[{k}]={v}' for k,v in MEGA_MAP.items())+'})[r(0x14e)]')
    return text


def check(result, receipt, mode):
    """Require both leads to reach 1-2 and retain P2 for 32 more updates."""
    assert mode in MODES, mode
    assert set(result['rows']) == {'MARIO', 'LUIGI'}, result['rows'].keys()
    second = 129 if mode == 'proto' else 1
    if mode == 'mega':
        from coop_second_guest import mega_frames
        frames = mega_frames()
        pages = {MEGA_MAP[frames[i * 32]] for i in range(14)}
    else:
        pages = {256, 257, 258, 259, 264, 260, 265}
    for name, value in result['rows'].items():
        q = value['receipt']['qm']
        lead = 0 if name == 'MARIO' else 8
        assert q['pair_selection'] == dict(p1=lead, p2=1, variant=lead//8), q['pair_selection']
        assert q.get('pole') and q.get('arrived') and q.get('finished'),(name,q['route'][-2:])
        assert q['pole'] < q['arrived'] and q['finished'] >= q['arrived'] + 32
        assert q['reentry'] == [lead, second, lead // 8], q['reentry']
        assert q['route'][-1][5:10] == [8, 1, 194, second, 194], q['route'][-1]
        assert q['route'][-1][0] >= q['arrived'] + 32
        assert q['reentryVariant'] == 0 and q['reentryWrites'] > 5
        assert q['restores'] > 120 and q['busterIdentityChecks'] > 120
        assert q['busterShotChecks'] > 0
        reentry = q['busterReentry']
        assert reentry['first'] == q['arrived'] + 1, reentry
        assert reentry['last'] >= q['arrived'] + 32 and reentry['updates'] >= 32, reentry
        for field in ('busterPages', 'reentryPages'):
            assert q[field], field
            assert all(int(page) in pages and int(page) == (256+low if mode=='proto' else MEGA_MAP[low])
                       for page, low in q[field].items()), q[field]
    label = 'Proto Man' if mode == 'proto' else 'Mega Man'
    result['scope'] = ('Controller-only 1-1 flagpole and 1-2 two-player reentry with Mario and Luigi leads. '
                       f'P2 {label} identity, native CHR pages and bank restoration; '
                       'visible Buster shot pixels and 32 additional Main updates in 1-2. '
                       'No palette or full moveset certification.')
    result['buster_stage_checks_passed'] = True
    Path('docs/qa', receipt).write_text(json.dumps(result, separators=(',', ':')) + '\n')
