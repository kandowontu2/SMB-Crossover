"""Attribute other actors' actual late-lives/stage work without music aliases."""
import argparse
import json
from pathlib import Path
import profile_lives_exit_native_1215 as Parent

T, ROOT = Parent.T, Parent.ROOT


def controller(raw, row):
    text = Parent.controller(raw, row)
    begin = text.index('local musicHost=nil')
    end_marker = 'end),emu.callbackType.write,0x2000)'
    end = text.index(end_marker, begin) + len(end_marker)
    # Parent's R6 D600..DF5C aliases are specific to Mr. Gimmick. Keep its
    # genuine native function/CPU-region observer, remove those music hooks.
    replacement = '''
local suppression=nil
emu.addMemoryCallback(guarded(function(a,v)
 if not exitProfile.armed then return end
 local s=emu.getState()
 if v&128==0 and not suppression then
  suppression={start=s['cpu.cycleCount'],frame=frame,mode=r(0x773),screen=r(0x73f),
   producer_PC=s['cpu.pc'],producer_region=mapped(s['cpu.pc'])}
 elseif v&128~=0 and suppression then
  suppression.cycles=s['cpu.cycleCount']-suppression.start
  suppression.end_frame=frame;exitProfile.NMI_suppression[#exitProfile.NMI_suppression+1]=suppression
  suppression=nil
 end
end),emu.callbackType.write,0x2000)
'''
    return text[:begin] + replacement + text[end:]


def calls(image, row):
    lua = Parent.Lives.controller(image, row, transition=True, settled=True, foot=True)
    shot = "print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
    anchor = 'local stageStart=nil'
    assert lua.count(shot) == 2 and lua.count(anchor) == 1
    return lua.replace(shot, '-- no capture').replace(anchor, anchor + '''
qm.bankCalls={}
qm.stageEdges={}
local function edge(a)
 if not lifeSeen or r(0x773)<2 or #qm.stageEdges>=50 then return end
 local e=qm.stageEdges
 local now=emu.getState()['cpu.cycleCount']
 if a==0x4016 and #e>0 and e[#e][2]==a and e[#e][1]==frame then return end
 e[#e+1]={frame,a,now,r(0x773)}
end
for _,addr in ipairs({0x82d9,0x82be,0x82d0}) do
 emu.addMemoryCallback(guarded(edge),emu.callbackType.exec,addr)
end
emu.addMemoryCallback(guarded(edge),emu.callbackType.read,0x4016)
emu.addMemoryCallback(guarded(function()
 if not stageStart then return end
 local s=emu.getState()
 local sp=s['cpu.sp']
 local ret=r(0x101+sp)+256*r(0x102+sp)
 local dest=r(0x16c)+256*r(0x16d)
 local key=string.format('%02x:%04x>%02x:%04x',r(0x145),ret,s['cpu.a'],dest)
 local m=qm.bankCalls
 m[key]=(m[key] or 0)+1
end),emu.callbackType.exec,0x15a)
''')


def run(names, component=None, banks=False):
    raw = T.B.ROM.read_bytes()
    image = raw
    if component:
        import importlib
        module = importlib.import_module(component)
        image = module.compose(raw)
        assert module.inverse(image) == raw
    sha = T.H(image)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = ROOT / 'build/global-lag-1214/dispatch.json'
    aggregate = json.loads(path.read_bytes())
    group = aggregate.setdefault('stage_bank_calls_1215' if banks else 'Roster_lives_exit_CPU_profile_1215', {}).setdefault(sha, {})
    roster = T.Q.R.PREV.roster(image)
    try:
        if component:
            target.write_bytes(image)
        for name in names:
            lua = calls(image, roster[name]) if banks else controller(image, roster[name])
            if component and not banks:
                key = 'previous={cycle=cycle,region=mapped(a),phase='
                assert lua.count(key) == 1
                lua = lua.replace(key, '''if a==0x82d9 and r(0x773)==3 then
 exitProfile.stage=(exitProfile.stage or 0)+1
end
''' + key + "tostring(exitProfile.stage or 0)..'/'..")
            script.write_text(lua, encoding='utf8')
            observed = T.B.Native.run(script, target if component else T.B.ROM, T.B.SHARED / 'capture', sha, 180)
            assert observed['passed'] and not observed['images'], observed['receipt']
            state = observed['receipt']['qm']
            if banks:
                counts = state['bankCalls']
                assert counts and len(state['stage_Main_costs']) >= 4
                group[name] = dict(counts=counts, costs=state['stage_Main_costs'], edges=state['stageEdges'], script=observed['script_SHA256'])
                path.write_text(json.dumps(aggregate))
                print(name, sum(counts.values()), sum(v for k,v in counts.items() if k[:2]==k[8:10]), flush=True)
                continue
            profile = state['exit_profile']
            assert profile['armed'] and not profile['open'] and len(state['stage_Main_costs']) >= 4
            assert not profile['music_host_calls'] and not profile['decode_pages']
            group[name] = dict(passed=True, source_SHA256=T.H(Path(__file__).read_bytes()),
                parent_source_SHA256=T.H(Path(Parent.__file__).read_bytes()),
                native_execution={k: observed[k] for k in ('ROM_SHA256', 'script_SHA256', 'emulator_SHA256', 'seconds', 'returncode')},
                profile=profile, stage_Main_costs=state['stage_Main_costs'],
                controller_frame_phases=state['controller_frame_phases'],
                scope='Actual Downloads, ordinary controller start. Late-lives through first >=4 stage Main; CPU deltas include interrupts/DMA. Generic NMI-off spans have mapped producer identities; no driver-specific alias inference, memory writes or stage traversal.')
            path.write_text(json.dumps(aggregate))
            print(name, json.dumps(dict(costs=state['stage_Main_costs'],
                max_NMI_off=max((q['cycles'] for q in profile['NMI_suppression']), default=0),
                top_regions=sorted(profile['regions'].items(), key=lambda q: q[1]['cycles'], reverse=True)[:5])), flush=True)
    finally:
        script.write_bytes(idle); target.write_bytes(raw)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('names', nargs='+')
    p.add_argument('--component')
    p.add_argument('--banks', action='store_true')
    args = p.parse_args()
    run(args.names, args.component, args.banks)
