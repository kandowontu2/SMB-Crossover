"""Root's one Mesen queue. Keep only summaries of verified original API calls."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_ryu_joint_host_1211 as C
import run_ryu_music_baselines_native_1211 as Baseline
import run_darkwing_music_native_1211 as DW
import run_darkwing_music_native_v3_1211 as DW3
import run_ff_music_controls_native_1211 as Controls
from check_shared_empty_sfx_mix_1202 import W

B, D, ROOT, H, once = DW.B, C.Ry.Base.B, C.ROOT, C.H, DW.once
OUT = ROOT / 'build/ryu-music-native-1211/receipt.json'
MENU_OUT = ROOT / 'build/ryu-music-menu-native-1211/receipt.json'
FOREIGN_OUT = ROOT / 'build/ryu-music-controls-native-1211/receipt.json'
FOREIGN = ('PIT', 'RYGAR', 'BASS', 'SOPHIA III', 'LUIGI', 'DARKWING DUCK',
           'FF FIGHTER', 'SMB3 MARIO', 'KIRBY', 'MINI MARIO', 'CHIP', 'ROGUE DAWN')


def observer():
    p = C.program()['ry']
    s = p['symbols']
    bundle = W.Symbols.bundle()
    addresses = {name: W.address(bundle, name) for name in
                 ('SoundTestHero', 'OperMode', 'OperMode_Task', 'IrqScrollSplit')}
    io = []
    for pc, op, address, mode in p['APU_sites']:
        at = s[f'RyApu{pc:04X}']
        if op == 'LDA':
            assert address == 0x4015 and p['images']['RY_CORE'][at-0xc000:at-0xc000+4] == b'\xad\x15\x40\x60'
            at += 3  # Observe A after the completed load, including any DMA stall.
        io.append(dict(pc=at, op=op, address=address, mode=mode))
    config = dict(entries=[dict(pc=p['APIs'][name], kind=name.lower()) for name in ('Init', 'Play')],
                  done=s['JRyCoreReturn'], io=io, sample=list(p['sample_image'][:769]), **addresses)
    return r'''
local RC=@@CONFIG@@
local function rr(a)return emu.read(a,emu.memType.nesDebug)end
local function rb(a,b)
 local q=emu.convertAddress(a)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==b
end
emu.addMemoryCallback(guarded(function()
 if rr(RC.OperMode)~=1 or rr(RC.OperMode_Task)~=3 or rr(0x6f37)~=0xf6 then return end
 local line=emu.getState()['ppu.scanline']
 assert(line==31,'Ryu split scanline '..line)
 ry.irqs=ry.irqs+1
end),emu.callbackType.exec,RC.IrqScrollSplit)
for _,e in ipairs(RC.entries)do
 emu.addMemoryCallback(guarded(function()
  if not rb(e.pc,55)then return end
  assert(not ry.pending and rb(0xf980,110) and rb(0x8000,126),'Ryu API entry maps')
  local s=emu.getState()
  local q={kind=e.kind,hero=rr(RC.SoundTestHero),owner=rr(0x6f37),family=rr(0x727d),
   regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},events={},inputs={},begin=s['cpu.cycleCount']}
  ry.calls[#ry.calls+1]=q;ry.pending=q;assert(#ry.calls<=600,'Ryu call count bound')
 end),emu.callbackType.exec,e.pc)
end
for _,w in ipairs(RC.io)do
 emu.addMemoryCallback(guarded(function()
  if not rb(w.pc,55)then return end
  local q=assert(ry.pending,'Ryu hardware helper outside API')
  local s=emu.getState()
  if w.op=='LDA'then
   q.inputs[#q.inputs+1]=s['cpu.a']
  else
   local offset=w.mode=='abx'and s['cpu.x']or w.mode=='aby'and s['cpu.y']or 0
   q.events[#q.events+1]={w.address+offset,w.op=='STX'and s['cpu.x']or s['cpu.a']}
  end
 end),emu.callbackType.exec,w.pc)
end
emu.addMemoryCallback(guarded(function()
 if not rb(RC.done,55)then return end
 local q=assert(ry.pending,'Ryu return without API')
 assert(rb(0x8000,126)and rb(0xa000,54)and rb(0xf980,110),'Ryu API return maps')
 local s=emu.getState()
 q.final={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']};q.cycles=s['cpu.cycleCount']-q.begin
 q.state={};q.begin=nil
 for a=0x7400,0x740d do q.state[#q.state+1]=rr(a)end
 for a=0x7600,0x76ff do q.state[#q.state+1]=rr(a)end
 ry.pending=nil
end),emu.callbackType.exec,RC.done)
emu.addMemoryCallback(guarded(function(address,value)
 if not rb(address,110)then return end
 assert(value==RC.sample[address-0xf980+1],'Wrong source sample byte')
 ry.fetches=ry.fetches+1
 if address==0xf980 or address==0xfa80 then ry.heads=ry.heads+1 end
end),emu.callbackType.read,0xf980,0xfc80)
emu.addMemoryCallback(guarded(function(address,value)
 if not ry.pending then return end
 if address==0x4012 then
  assert(value==0xe6 or value==0xea,'Unmapped NG sample start')
  ry.descriptors=ry.descriptors+1
 end
end),emu.callbackType.write,0x4012)
'''.replace('@@CONFIG@@', B.O.G.Current.Cadence.Previous.Timing.value(config))


def controller(image, row=None):
    if row is None:
        text = DW.menu_controller(image, C.Base)
        # The retained six-cell bridge returns in bank 51, not in E.
        pc = C.program()['symbols']['JDwCoreReturn']
        text = once(text, 'local function dwRead(at)', f'DC.return_pc={pc}\nlocal function dwRead(at)')
        text = once(text, 'if not dw.pending or(not dwBank(DC.return_pc,109)and not dwBank(DC.return_pc,110))then return end',
                    'if not dw.pending or not dwBank(DC.return_pc,51)then return end')
        key, event = 'dw=dw,characters=#results,', 'local function wait(n)'
    else:
        text = DW.Baseline.controller(image, row)
        key, event = 'audio=audio,phases=phases,', 'local function frames(n)'
    text = once(text, 'local function finish(ok,why)',
                'local ry={calls={},irqs=0,fetches=0,heads=0,descriptors=0}\nlocal function finish(ok,why)')
    text = once(text, key, 'ry=ry,'+key)
    text = once(text, event, observer()+'\n'+event)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


class InputMemory(D.SourceMemory):
    """Supply the original NSF exactly the physical values consumed by the port."""
    def __getitem__(self, at):
        if at == 0x4015:
            assert self.inputs, 'Original driver read one more status byte'
            return self.inputs.pop(0)
        return super().__getitem__(at)


def replay(observed, menu):
    ry = observed['ry']
    calls = ry['calls']
    assert calls and not ry.get('pending')
    p = C.program()['ry']
    _, raw, _ = D.source()
    memory = None
    writes = reads = busy = 0
    init = []
    for i, q in enumerate(calls):
        assert (q['owner'], q['family']) == (0xf6, 10)
        a, x, y, flags = q['regs']
        assert (x, y) == (0, 0)
        start = q['kind'] == 'init'
        if start:
            memory = InputMemory(raw, 0)
            init.append(a)
        else:
            assert q['kind'] == 'play' and memory is not None
        memory.inputs = list(q['inputs'])
        reads += len(memory.inputs)
        busy += sum(bool(v & 16) for v in memory.inputs)
        ref, _, _, _ = D.invoke(memory, p, 0xbfe0 if start else 0x8000, a, flags)
        assert not memory.inputs, ('Unconsumed physical status input', i)
        assert [tuple(v) for v in q['events']] == memory.events, ('Original audio writes', i)
        assert bytes(q['state']) == D.projection(memory), ('Original 270 bytes', i)
        a, x, y, flags = q['final']
        assert (a, x, y, flags & 0xcf) == (ref.a, ref.x, ref.y, ref.p & 0xcf), ('Original AXYP', i)
        writes += len(memory.events)
    assert writes and 1 <= len(init) <= 3 and set(init) == {14}, init
    if menu:
        assert observed['characters'] == 41 and len(calls) >= 270 and {q['hero'] for q in calls} == {19}
        assert ry['fetches'] and ry['descriptors'] and ry['heads'], ry['fetches']
    else:
        assert observed['script_RAM_writes'] == 0 and observed['measured_Main'] == 64 and ry['irqs'] > 0
    return dict(original_calls=len(calls), init_zero_based=init, ordered_APU_intents=writes,
                physical_status_inputs=reads, status_bit4_set=busy, max_API_cycles=max(q['cycles'] for q in calls),
                original_270_bytes_and_AXYP_exact=True, sample_bytes_checked=ry['fetches'],
                sample_heads=ry['heads'], sample_address_writes=ry['descriptors'], world_split_IRQs_line31=ry['irqs'],
                native_lag_NMI=observed.get('native_lag_NMI'))


def run(mode='candidate', menu=False):
    out = MENU_OUT if menu else OUT
    script, target = B.SHARED/'controller.lua', B.SHARED/'candidate.nes'
    installed = B.ROM.read_bytes()
    sources = {str(Path(f).resolve()): H(Path(f).read_bytes()) for f in
               (__file__, C.__file__, C.Ry.__file__, D.__file__, DW.__file__, DW.FfObserver.__file__,
                DW.Baseline.__file__, Baseline.__file__, B.__file__, B.Native.__file__, D.source()[0])}
    raw, image = (installed, C.compose(installed)) if mode == 'candidate' else (C.inverse(installed), installed)
    assert C.inverse(image) == raw and H(raw) == Baseline.PIN == C.PARENT
    assert set(B.SHARED.iterdir()) == {target, script} and target.read_bytes() == installed
    original = script.read_bytes()
    guard = B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster = B.O.G.Current.Cadence.Previous.roster(raw)
    q = dict(passed=False, mode=mode, parent_SHA256=H(raw), candidate_SHA256=H(image),
             bindings=sources, cases=[], captures=0, scope='Controller-only cold openings or 41 Music Test rows. Separate from full campaigns.')
    def save():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(q, separators=(',', ':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in (('MUSIC TEST',) if menu else Baseline.NAMES):
            text = controller(image, None if menu else roster[name])
            script.write_bytes(text.encode())
            result = B.Native.run(script, B.ROM if mode == 'downloads' else target, B.SHARED/'capture',
                                  H(image), 300 if menu else 120, long_no_capture=True)
            obs = result['receipt']
            case = dict(name=name, result={k:v for k,v in result.items() if k != 'receipt'}, reason=obs['reason'])
            q['cases'].append(case)
            save()
            assert result['passed'] and not result['images'] and not result['outputs_written'], obs['reason']
            case['original'] = replay(obs, menu)
            if menu:
                case['retained_darkwing'] = DW.source_replay(obs['dw']['calls'])
                case['retained_final_fantasy'] = DW.FfObserver.source_replay(obs['ff']['calls'])
                case['rows'] = obs['results']
            save()
            print('RYU_NATIVE', name, case['original'], flush=True)
        assert all(H(Path(path).read_bytes()) == digest for path,digest in sources.items())
        q['passed'] = True
    except BaseException as error:
        q['failure'] = repr(error)
        raise
    finally:
        script.write_bytes(original)
        target.write_bytes(installed)
        assert B.ROM.read_bytes() == target.read_bytes() == installed and B.check(B.ROM) == guard
        assert set(B.SHARED.iterdir()) == {target, script}
        save()


def controls():
    with patch.multiple(Controls, C=C, OUT=FOREIGN_OUT, NAMES=FOREIGN):
        try:
            Controls.main()
        finally:
            if FOREIGN_OUT.exists():
                q = json.loads(FOREIGN_OUT.read_bytes())
                q['adapter_SHA256'] = H(Path(__file__).read_bytes())
                q['scope'] = 'Paired cold starts for 12 unaffected identities. Hardware writes and lag over 64 gameplay updates.'
                FOREIGN_OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('candidate', 'downloads'), default='candidate')
    ap.add_argument('--menu', action='store_true')
    ap.add_argument('--controls', action='store_true')
    a = ap.parse_args()
    if a.controls:
        assert a.mode == 'candidate' and not a.menu
        controls()
    else:
        run(a.mode, a.menu)
