"""Controller-only stage routes for the existing Link and Simon P2 actors."""
import json
from pathlib import Path

import coop_link_probe
import coop_stage

MODES = ('link', 'z2', 'simon')
IDS = {'link': 5, 'z2': 7, 'simon': 13}
# Native pose selector -> physical 1 KiB CHR page. Include standing,
# walking and attacks because the repeated stage B presses can overlap reentry.
PAGES = {
    'link': {48: 41, 43: 36, 47: 40},
    'z2': {55: 311, 53: 309, 57: 313, 56: 312},
    'simon': {56: 49, 53: 46, 59: 52},
}
MAIN = "qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
INPUT_END = 'end),emu.eventType.inputPolled)'


def _replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def route(text, mode):
    """Take the original private-probe controller text, before its alt route."""
    assert mode in MODES, mode
    start = text.index(' emu.setInput({right=(n>=50')
    end = text.index(INPUT_END, start)
    original_input = text[start:end]
    text = coop_link_probe.route(text, mode)

    # Keep the real controller menu producer, but retire the opening-only
    # stationary attack route and its single-Goomba hit assertion.
    start = text.index('\n local x=r(0x5d9d)+r(0x71d)*256+r(0x71f)')
    end = text.index(INPUT_END, start)
    text = text[:start] + '\n' + original_input + text[end:]
    start = text.index('\n local n=#qm.stage_Main_costs\n if n>20 then', text.index(MAIN))
    tail = '  if qm.hit and r(31+qm.hit.slot)&32~=0 then qm.defeated=true end\n end\n'
    end = text.index(tail, start) + len(tail)
    text = text[:start] + text[end:]
    start = text.index("\nemu.addMemoryCallback(guarded(function()\n if emu.convertAddress(0xa880).address//8192~=43 then return end")
    end = text.index('end),emu.callbackType.exec,0x9a8f)', start)
    end += len('end),emu.callbackType.exec,0x9a8f)')
    text = text[:start] + text[end:]
    text = text.replace('#qm.stage_Main_costs>=385', '#qm.stage_Main_costs>=186')
    text = text.replace('#audio.frames<=480', '#audio.frames<=192')
    text = coop_stage.route(text, False, mode)

    # Track physical pages independently of the opening probe's optional
    # Zelda-specific mapper observer. Callbacks are installed before boot.
    text = _replace(text, 'local page=qm.upper*256+v',
                    'local page=(qm.bladeUpper or 0)*256+v')
    pages = ','.join(f'[{raw}]={physical}' for raw, physical in PAGES[mode].items())
    text = _replace(text,
        "else assert(page==124 or page==125,'Reentry Pit graphics '..page) end",
        f"""else
  local expected={{{pages}}}
  local raw=r(0x14e)
  assert(r(0x768)=={IDS[mode]} and expected[raw]==page,'Reentry {mode} graphics '..raw..'/'..page)
  assert(r(0x73e7)=={129 if mode == 'z2' else 0},'Reentry CHR transport')
  qm.bladePages=qm.bladePages or {{}}
  qm.bladePages[tostring(page)]={{raw,r(0x73e7)}}
 end""")
    text = _replace(text, MAIN, MAIN + f"""
 if qm.arrived and r(15)==8 and r(0x761)==1 then
  local n=#qm.stage_Main_costs
  local lead=qm.pair_selection.p1
  -- $0769 is only a menu snapshot. $73f8 is the restored live alternate.
  local identity={{r(0x6002),r(0x768),r(0x767),r(0x5d9c),r(0x76b),r(0x73f8),r(0x5fe0),r(0x72da),r(0x730a)}}
  assert(identity[1]==lead and identity[2]=={IDS[mode]} and identity[3]==194 and identity[4]==194,'Reentry P2 identity')
  assert(identity[5]==0 and identity[6]==0 and identity[7]==0 and identity[8]==255 and identity[9]==lead//8,'Reentry variants/owner '..table.concat(identity,','))
  qm.bladeFirst=qm.bladeFirst or n
  qm.bladeLast=n
  qm.bladeUpdates=(qm.bladeUpdates or 0)+1
  qm.bladeIdentity=identity
 end
""")
    return text + """
emu.addMemoryCallback(guarded(function(a,v)
 qm.bladeUpper=v&3
end),emu.callbackType.write,0x5130)
"""


def check(result, receipt, mode):
    """Require both lead orders, flagpole, and 32 actual 1-2 updates."""
    assert mode in MODES, mode
    assert set(result['rows']) == {'MARIO', 'LUIGI'}, result['rows'].keys()
    for name, lead in (('MARIO', 0), ('LUIGI', 8)):
        q = result['rows'][name]['receipt']['qm']
        second = IDS[mode]
        raw = 5 if mode == 'simon' else 4
        assert q['pair_selection'] == {'p1': lead, 'p2': raw, 'variant': lead//8}
        assert q.get('pole') and q.get('arrived') and q.get('finished'),(name,q['route'][-2:])
        assert q['pole'] < q['arrived'] and q['finished'] >= q['arrived'] + 32
        assert q['route'][-1][5:10] == [8, 1, 194, second, 194]
        assert q['reentry'] == [lead, second, lead // 8]
        assert q['reentryVariant'] == 0 and q['reentryWrites'] > 5
        assert q['bladeUpdates'] >= 32 and q['bladeLast'] >= q['arrived'] + 32
        assert q['bladeFirst'] > q['arrived'] and q['bladeLast'] >= q['bladeFirst'] + 31
        assert q['bladeIdentity'] == [lead, second, 194, 194, 0, 0, 0, 255, lead // 8]
        assert q['bladePages']
        for physical, (selector, transport) in q['bladePages'].items():
            assert PAGES[mode][selector] == int(physical)
            assert transport == (129 if mode == 'z2' else 0)
        print(name, mode, q['pole'], q['arrived'], q['finished'], q['bladePages'])
    result['scope'] = (f'Controller-only P2 {mode}: Mario and Luigi each lead through the 1-1 '
                       'flagpole into 1-2, retaining P2 identity, native CHR publication and '
                       'lead alternate restoration through at least 32 more Main updates.')
    Path('docs/qa', receipt).write_text(json.dumps(result, separators=(',', ':')) + '\n')
