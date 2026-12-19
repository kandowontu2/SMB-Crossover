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


def run(names):
    raw = T.B.ROM.read_bytes(); sha = T.H(raw)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = ROOT / 'build/global-lag-1214/dispatch.json'
    aggregate = json.loads(path.read_bytes())
    group = aggregate.setdefault('Roster_lives_exit_CPU_profile_1215', {}).setdefault(sha, {})
    roster = T.Q.R.PREV.roster(raw)
    try:
        for name in names:
            script.write_text(controller(raw, roster[name]), encoding='utf8')
            observed = T.B.Native.run(script, T.B.ROM, T.B.SHARED / 'capture', sha, 180)
            assert observed['passed'] and not observed['images'], observed['receipt']
            state = observed['receipt']['qm']; profile = state['exit_profile']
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
    run(p.parse_args().names)
