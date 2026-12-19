"""Compare actual controller cadence and late music spans on the two images."""
import json
import pack_gimmick_lives_1215 as Pack
import profile_lives_exit_native_1215 as Trace


def summarize_updates(events):
    """Pair the first four complete updates with interrupts inside each one."""
    result = []
    start = None
    for event in events:
        if event['label'] == 'main':
            assert start is None
            start = event['cycle']
            interrupts = []
        elif start is not None and event['label'] == 'nmi':
            interrupts.append((event['cycle']-start,event['busy']))
        elif start is not None and event['label'] == 'done':
            result.append(dict(cycles=event['cycle']-start,interrupts=interrupts))
            start = None
            if len(result)==4:
                return result
    raise AssertionError('Missing complete stage updates')


def with_fast_audio(raw):
    g = Pack.P.G
    old, _ = Pack.P.Binding.current_banks(raw)
    fast, _ = g.program(old)
    a,b = Pack.P.prototype(raw)[0]
    assert fast[0] == a and fast[1][0x1ac9:] == old[1][0x1ac9:]
    data = Pack.layout(a+fast[1][:0x1ac9]+b[0x1ac9:],Pack.ORDER)
    stream = b''.join(g.F.encode(data[i:i+8192]) for i in (0,8192))
    assert len(stream) == 10931
    return Pack.store(raw,stream,10933)


def main(fast=False):
    T = Trace.T
    raw = T.B.ROM.read_bytes()
    image = Pack.compose(raw)
    assert Pack.inverse(image) == raw
    script = T.B.SHARED / 'controller.lua'
    target = T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    results = {}
    try:
        for rom in ((with_fast_audio(raw),) if fast else (raw, image)):
            name = 'MR GIMMICK'
            row = T.Q.R.PREV.roster(rom)[name]
            lua = Trace.controller(rom,row)
            # Capture the update boundaries even when the music host has
            # temporarily selected an alternate E bank.
            marker = 'local exitProfile='
            assert lua.count(marker)==1
            lua = lua.replace(marker, """
qm.boundaries={}
local function stamp(label)
 if r(0x771)==1 and r(0x773)==3 and qm.lives_captured then
  local s=emu.getState()
  table.insert(qm.boundaries,{label=label,cycle=s['cpu.cycleCount'],busy=r(0x139),frame=frame})
 end
end
emu.addMemoryCallback(guarded(function(a)
 if a==0x82d9 then stamp('main')
 elseif a==0x82be or a==0x82d0 then stamp('done') end
end),emu.callbackType.exec,0x82be,0x82d9)
local vector=r(0xfffa)+256*r(0xfffb)
emu.addMemoryCallback(guarded(function() stamp('nmi') end),emu.callbackType.exec,vector)
""" + marker)
            marker = 'q.frames=q.frames+1;if not controllerRead then'
            assert lua.count(marker)==1
            lua = lua.replace(marker, """
 if phase=='stage' then
  qm.entry=qm.entry or {}
  table.insert(qm.entry,{frame=frame,read=controllerRead==true,cycle=emu.getState()['cpu.cycleCount'],
   completed=#(qm.stage_Main_costs or {})})
 end
 """ + marker)
            script.write_text(lua,encoding='utf8')
            target.write_bytes(rom)
            run = T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(rom),180)
            assert run['passed'] and not run['images']
            q = run['receipt']['qm']
            p = q['exit_profile']
            assert p['armed'] and not p['open']
            updates = summarize_updates(q['boundaries'])
            assert [u['cycles'] for u in updates]==q['stage_Main_costs'][:4]
            summary = dict(entry=q['entry'], boundaries=q['boundaries'], phases=q['controller_frame_phases'],
                updates=updates, busy_interrupts=sum(bool(flag & 128) for u in updates for _,flag in u['interrupts']),
                host_starts=[x['start'] for x in p['music_host_calls'] if x['mode']==3],
                costs=q['stage_Main_costs'], pages=p['decode_pages'],
                stage_hosts=[x['cycles_before_return'] for x in p['music_host_calls'] if x['mode']==3],
                max_off=max(x['cycles'] for x in p['NMI_suppression']),
                script=run['script_SHA256'], emulator=run['emulator_SHA256'])
            results[T.H(rom)] = summary
            print(T.H(rom)[:8],updates,summary['stage_hosts'],summary['max_off'],flush=True)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    if not fast:
        assert results[Pack.BASE]['pages'] and not results[Pack.CANDIDATE]['pages']
    path = Trace.ROOT/'build/global-lag-1214/dispatch.json'
    ledger = json.loads(path.read_bytes())
    ledger.setdefault('packed_gimmick_entry_1215',{}).update(results)
    path.write_text(json.dumps(ledger))


if __name__ == '__main__':
    import sys
    main('--fast' in sys.argv)
