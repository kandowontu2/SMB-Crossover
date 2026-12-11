"""Original/V4 pairs through every registered first complete score recurrence.

Uses independent reviewer-discovered boundaries as requested finite witnesses,
then reexecutes and checks equal exact bytes at both endpoints. No native claim.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path

import port_kirby_original_music_v4_1211 as V4
V2=V4.V2;V1=V4.V1;ROOT=V1.ROOT;H=V1.H
WITNESSES={2:(1921,5120),3:(161,320),6:(28,72),8:(337,1),12:(155,1),
    13:(985,3072),19:(1345,4928),29:(1057,4224),34:(1079,4224),
    35:(275,1152),40:(135,1),44:(1281,4096)}


def source_key(m):
    return bytes(list.__getitem__(m,slice(0,0x100)))+bytes(list.__getitem__(m,slice(0x200,0x800)))+bytes(m.maps)+bytes(m.apu)


def native_projected_key(m):
    zp=bytearray(256)
    for original,alias in V1.ZP.items():
        value=list.__getitem__(m,alias)
        zp[original]=(6 if value==0x76 else value)if original==0x25 else value
    ram=bytes(list.__getitem__(m,slice(0x200,0x600)))+bytes(list.__getitem__(m,slice(0x7600,0x7800)))
    return bytes(zp)+ram+bytes(list.__getitem__(m,slice(0x7400,0x7408)))+bytes(list.__getitem__(m,slice(0x4000,0x4018)))


def qualify(track):
    raw,_=V1.source();p=V4.program();first,period=WITNESSES[track];last=first+period
    old=V2.SourceStatus(raw,0);new=V2.ComponentStatus(raw,p,0);cpus=[V4.NesMPU(memory=m)for m in(old,new)]
    observation=dict(indices=set(),publishers=0,consumers=0);costs=[];stores=0;digest=sha256();boundary=None;private=None
    list.__setitem__(new,0x145,0xa7)
    for tick in range(last+1):
        entries=(0xffef if not tick else 0xff28,p['entry_Init'if not tick else'entry_Play'])
        pair=[V4.invoke(c,entry,track-1 if not tick else 0,p,observation)for c,entry in zip(cpus,entries)]
        assert old.events==new.events,('Every ordered sourceAPU',track,tick)
        regs=[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus];assert regs[0]==regs[1],('Full AXYP/SP',track,tick,regs)
        a,b=source_key(old),native_projected_key(new);assert a==b,('Full canonical source-state projection',track,tick)
        assert list.__getitem__(new,0x145)==0xa7
        if tick:costs.append(pair)
        stores+=len(old.events)
        for at,value in old.events:digest.update(bytes((at&255,at>>8,value)))
        if tick==first:
            boundary=a;private=bytes(list.__getitem__(new,slice(0x7400,0x7c00)))
        if tick==last:
            assert boundary==a,'Actual source and native canonical recurrence bytes'
            later=bytes(list.__getitem__(new,slice(0x7400,0x7c00)))
            private_diff=[0x7400+i for i,(x,y)in enumerate(zip(private,later))if x!=y]
            assert set(private_diff)<={0x7408},('Unclassified native-private future state',track,private_diff)
    return dict(passed=True,track=track,play_calls=last,first=first,period=period,repeat=last,
        exact_source_native_state_bytes_each_call=True,exact_two_boundary_recurrence=True,
        recurrence_state_SHA256=H(boundary),ordered_APU_stores=stores,trace_SHA256=digest.hexdigest(),
        mean_original_cycles=sum(a for a,b in costs)/len(costs),mean_native_cycles=sum(b for a,b in costs)/len(costs),
        peak_original_cycles=max(a for a,b in costs),peak_native_cycles=max(b for a,b in costs),
        native_private_boundary_differences=private_diff,cache7408_overwritten_invalid_at_every_entry=True,
        physical_DMC_status_input=0,physical_DMC_completion_not_simulated=True,
        normal_fixed_register_and_stack_call_ABI_only=True,IRQ_mixer_host_native_and_retired_stack_unqualified=True,
        ROM_files=0,Mesen=False,bindings={str(path.relative_to(ROOT)).replace('\\','/'):H(path.read_bytes())for path in
            (Path(__file__),Path(V4.__file__),Path(V2.__file__),Path(V1.__file__))})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--tracks',type=int,nargs='+',default=list(WITNESSES));ap.add_argument('--output',type=Path)
    args=ap.parse_args();assert set(args.tracks)<=set(WITNESSES)
    for track in args.tracks:
        result=qualify(track)
        if args.output:
            old=json.loads(args.output.read_bytes());stage=old.setdefault('Kirby_V4_complete_source_cycles',dict(passed=False,tracks={}))
            stage['tracks'][str(track)]=result;stage['passed']=set(map(int,stage['tracks']))==set(WITNESSES)
            stage['source_CPU_only']=True;stage['host_integration_qualified']=False
            args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
        print('KIRBY_V4_COMPLETE_CYCLE '+json.dumps(result,separators=(',',':')),flush=True)
