"""Root full-context native check of the Celeste entry candidate."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os
import probe_celeste_dmc_context_1225 as B
import plan_celeste_dmc_entry_1225 as Component

H=lambda b:sha256(b).hexdigest()


def controller(image):
    text=B.controller(image)
    old='local traceNmi,traceMask=0,0'
    assert text.count(old)==1
    text=text.replace(old,old+'''
local nmiDepth=0
diag.max_NMI_depth=0;diag.NMI_entries=0;diag.NMI_returns=0
emu.addMemoryCallback(guarded(function()
 nmiDepth=nmiDepth+1
 if diag.armed then
  diag.NMI_entries=diag.NMI_entries+1
  diag.max_NMI_depth=math.max(diag.max_NMI_depth,nmiDepth)
 end
end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function()
 assert(nmiDepth>0,'NMI return depth')
 if diag.armed then diag.NMI_returns=diag.NMI_returns+1 end
 nmiDepth=nmiDepth-1
end),emu.callbackType.exec,0xe40f)
''',1)
    old="end),emu.callbackType.read,0x5015)"
    assert text.count(old)==1
    text=text.replace(old,old+'''
emu.addMemoryCallback(guarded(function(a,v)
 if diag.armed then
  assert(#diag.registers<4096,'Bounded DMC status transcript')
  diag.registers[#diag.registers+1]=point(a,v,'read')
 end
end),emu.callbackType.read,0x4015)
''',1)
    return text


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==Component.PIN
    records,archive=Component.local_records(raw)
    image=Component.apply(raw,records);assert Component.apply(image,records,True)==raw
    for bank in Component.ALIASES:
        assert image[Component.off(bank,0xe40f)]==0x40
    path=a.output/'receipt.json';previous=None
    if a.reanalyze:
        old=path.read_bytes();previous=json.loads(old)
        assert previous['candidate_SHA256']==H(image)and previous['receipt']['passed']
        assert H(controller(image).replace('\n',os.linesep).encode())==previous['script_SHA256']
        r={k:previous[k]for k in('receipt','script_SHA256','emulator_SHA256','seconds')}
        r.update(passed=True,images=[])
    else:
        target=B.B.C.T.B.SHARED/'candidate.nes';script=B.B.C.T.B.SHARED/'controller.lua'
        idle=script.read_bytes()
        assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
        try:
            target.write_bytes(image);script.write_text(controller(image),encoding='utf-8')
            r=B.B.C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
        finally:
            script.write_bytes(idle);target.write_bytes(raw)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(Component.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),passed=False,receipt=r['receipt'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Actual BGM cold start and512 settled physical frames, full register context and NMI nesting. Emulator qualification does not replace an NES/N8Pro listening test.')
    if previous:
        q.update(observer_source_SHA256=previous['source_SHA256'],previous_receipt_SHA256=H(old),
            previous_assertion='Overbroad all-window vanilla-DAC assertion included native pre-play and cold-init writes. Original trace/controller retained; classify post-Play only after actual cold completion.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    assert r['passed']and not r['images'],r['receipt'].get('reason')
    d=r['receipt']['diagnostic'];packets=d['registers']
    assert d['end_frame']-d['settled_frame']>=512 and d['max_NMI_depth']==1
    starts=[x for x in packets if x['kind']=='write'and x['address']==0x4015 and x['value']&16]
    # Physical ROM5 is the vanilla sound engine. The port's own DMC/DAC
    # writes in WRAM are intentional and stay in the transcript.
    native_DAC=[x for x in packets if x['kind']=='write'and x['address']==0x4011 and x['frame']>d['settled_frame']
        and isinstance(x.get('physical_address'),int)and x['physical_address']//8192==5]
    assert starts and not native_DAC,(len(starts),native_DAC)
    clocks={}
    for x in packets:
        if x['kind']=='write'and x['address']==0x4017:
            clocks[x['NMI']]=clocks.get(x['NMI'],0)+1
    # Exclude the cold-loader transition; each settled host call gets one
    # frame-counter clock, before the original core/native-SFX processing.
    settled=[n for n in clocks if any(x['NMI']==n and x['frame']>d['settled_frame']for x in d['host_calls'])]
    assert len(settled)>=510 and all(clocks[n]==1 for n in settled)
    q.update(passed=True,DMC_starts=len(starts),native_post_Play_DAC_writes=len(native_DAC),
        settled_single_clock_NMIs=len(settled),no_nested_NMI=True)
    save();print('CELESTE_DMC_CANDIDATE_NATIVE',H(image),q['DMC_starts'],q['settled_single_clock_NMIs'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--reanalyze',action='store_true');main(p.parse_args())
