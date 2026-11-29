"""Mapped source CPU pairs for the existing UI and weapon entry contracts."""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import compose_legacy_ui_weapon_dispatch_1130 as Build
import check_hogan_current_bounded_v1 as N
from check_ff_stdout_controller_source_1110 import W
import check_shared_resolver_tail_1130 as Shared


def seed(raw, bundle):
    m = N.Bus(dict(bundle, raw=raw))
    carrier = raw[1048592+935*1024:1048592+959*1024]
    for bank in (1, 2, 3):
        m.ram[bank][:] = carrier[(bank-1)*8192:bank*8192]
    N.put(m, OperMode=1, OperMode_Task=3, GameEngineSubroutine=8,
          NmiDisable=255, DisableScreenFlag=1, CurrentBank=252, CurrentBankC=2)
    m.raw_page(1, 252)
    m.raw_page(2, 2)
    return m


def state(m):
    return (bytes(m[:256]), bytes(m[0x200:0x800]), bytes(m[0x5c00:0x8000]),
            tuple(bytes(v) for v in m.ram), tuple(m.rawtags), tuple(m.ppu_log))


def execute(m, kind, owner, *, p=0x69, argument=0x55, behavior=1, flags=0,
            roll=0, rogue=0, cv3=0, z2=0, mario=0, hurt=0, timer=0, cuts=None):
    N.put(m, SelectedCharacter=owner, CrossoverBehaviorVersion=behavior,
          RlVariant=roll, RdVariant=rogue, Cv3Variant=cv3, Z2Variant=z2,
          GuestHurtTicks=hurt, TimerControl=timer, CurrentBank=252, CurrentBankC=2)
    m[0x5fe5] = flags
    m[0x730a] = mario
    m.raw_page(1, 252)
    m.raw_page(2, 2)
    m.writes.clear()
    m.ram_writes.clear()
    m.ppu_log.clear()
    target, bank = (0xbc79, 207) if kind == 'ui' else (0xa000, 223)
    m[0x16a] = argument
    m[0x16c:0x16e] = target.to_bytes(2, 'little')
    c = N.NesMPU(memory=m, pc=0x15a)
    c.a, c.x, c.y, c.p, c.sp = bank, 71, 37, p, 224
    c.stPushWord(0x5aff)
    # These unchanged owner entries bound the primitive. Their application
    # bodies remain the parent's responsibility; default native leaves run.
    stops = {(252, 0xa88d), (249, 0xbb96), (205, 0xa838), (197, 0xa7fb)} if kind == 'ui' else {(252, 0xa264), (217, 0xa000), (223, 0xa056)}
    if kind == 'weapons' and owner < 13 and owner not in (2,10) and not flags & 32:
        stops.remove((252,0xa264))
    seen = Counter()
    for _ in range(100000):
        if (c.pc, c.sp) == (0x5b00, 224):
            return dict(exit='return', regs=(c.a,c.x,c.y,c.p,c.sp), cycles=c.processorCycles,
                        state=state(m), seen=seen)
        tag = m.rawtags[(c.pc-0x8000)//8192] if c.pc >= 0x8000 else -1
        seen[tag, c.pc] += 1
        if cuts is not None and ((tag == 207 and 0xbc79 <= c.pc < 0xbce3) or
                                 (tag == 223 and 0xa000 <= c.pc < 0xa056) or
                                 0x15a <= c.pc < 0x17b):
            key = (tag,c.pc,c.sp)
            if key not in cuts[0]:
                cuts[0].add(key)
                cuts[1].append(Shared.clone(c))
        if (tag, c.pc) in stops:
            return dict(exit=(tag,c.pc), regs=(c.a,c.x,c.y,c.p,c.sp), cycles=c.processorCycles,
                        state=state(m), seen=seen)
        assert m[c.pc], ('BRK', kind, owner, hex(c.pc), m.rawtags)
        c.step()
    raise AssertionError(('primitive bound', kind, owner, hex(c.pc)))


def opening(raw,image):
    import profile_sonic_empty_cpu_1110 as O
    out=[]
    for label,slot,select in [('Mario',0,0),('Bass',9,0),('Samus',2,0),('raw18-slot17',17,0),('raw19-slot18',18,0),('Mac-slot14',14,0),('CV3',5,1),('Z2',4,1),('BassAlt1',9,1),('BassAlt2',9,2),('SamusAlt1',2,1)]:
        pair=[]
        for code in (raw,image):
            b=dict(W.Symbols.bundle(),raw=code)
            with patch.object(N,'Bus',W.ControllerBus):m=O.UI.seed(b,slot)
            for _ in range(select):O.UI.key(m,32)
            identity=(N.get(m,'SelectedCharacter'),N.get(m,'RlVariant'),N.get(m,'Cv3Variant'),N.get(m,'Z2Variant'),m[0x5fe5],m[0x5fee])
            start=O.UI.key(m,16)
            N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=start['A'],x=start['X'],y=start['Y'],p=start['P'])
            N.invoke(m,'PauseRoutine',a=0)
            for cold in range(300):
                if tuple(N.get(m,f)for f in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176):break
                O.main_step(m,0)
            else:raise AssertionError(('cold',label))
            for _ in range(4):O.main_step(m,0)
            frames=[]
            for pad in (0,)*8+(1,)*8:
                assert not any(O.flags(m)),(label,'enemies')
                main,nmi=O.main_step(m,pad)
                frames.append((state(m),main,nmi,O.position(m)))
            pair.append((identity,frames))
        assert pair[0][0]==pair[1][0]
        for i,(a,z)in enumerate(zip(pair[0][1],pair[1][1])):
            assert a[0]==z[0]and a[3]==z[3],('opening application',label,i)
        out.append(dict(character=label,identity=pair[0][0],updates=16,
                        mean_Main_delta=sum(z[1]-a[1]for a,z in zip(pair[0][1],pair[1][1]))/16,
                        normal_NMI_exact=all(a[2]==z[2]for a,z in zip(pair[0][1],pair[1][1]))))
    return out


def ingress(raw,bundle):
    found={79:[],95:[]}
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8177):
            if not(data[i]==data[i+5]==data[i+10]==0xa9 and
                   data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and
                   data[i+12]in(0x20,0x4c)and data[i+13:i+15]==bytes.fromhex('5a01')):continue
            dest=data[i+1]|data[i+6]<<8
            for owner,lo,hi in ((79,0xbc79,0xbce3),(95,0xa000,0xa056)):
                if data[i+11]==owner|128 and lo<=dest<hi:found[owner].append((bank,0xa000+i,dest))
    assert found=={79:[(93,0xa66d,0xbc79)],95:[(78,0xb90f,0xa000)]},found
    public=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=public[0x1975+row]
        target=public[0x18e5+row]|public[0x1a05+ix]<<8
        bank=public[0x1a33+ix]
        assert not(bank==207 and 0xbc79<=target<0xbce3)
        assert not(bank==223 and 0xa000<=target<0xa056)
    for bank,lo,hi in ((79,0xbc79,0xbce3),(95,0xa000,0xa056)):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for pc in range(lo-128,hi+128):
            if data[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                off=data[(pc+1)&8191]
                target=pc+2+(off if off<128 else off-256)
                assert not(lo<=target<hi and not lo<=pc<hi),(bank,hex(pc),hex(target))
        for at in range(8190):
            if data[at]in(0x20,0x4c):
                target=int.from_bytes(data[at+1:at+3],'little')
                assert not(lo<=target<hi and not lo<=0xa000+at<hi),(bank,hex(at),hex(target))
    # The apparent fixed F066->BCB9 alias explicitly maps E0, not CF.
    fixed=16+127*8192
    assert raw[fixed+0x105d:fixed+0x1069]==bytes.fromhex('ad450148a9e08d15514cb9bc')
    # Execute the true GameLoop continuation with each possible returned C.
    # This current image uses two LSRs before its first ROR; it no longer uses
    # the source tree's older explicit CLC sequence.
    page=raw[16+126*8192:16+127*8192]
    pattern=bytes.fromhex('a9978d6c01a9a28d6d01a9d6205a01')
    assert page.count(pattern)==1
    ret=0x8000+page.index(pattern)+len(pattern)
    results=[]
    for carry in (0,1):
        m=seed(raw,bundle)
        c=N.NesMPU(memory=m,pc=ret)
        c.a,c.x,c.y,c.p,c.sp=0,71,37,0x68|carry,224
        ops=[]
        for _ in range(40):
            op=m[c.pc]
            assert op not in(0x08,0x90,0xb0,0x69,0x65,0x75,0x6d,0x7d,0x79,0x61,0x71,
                            0xe9,0xe5,0xf5,0xed,0xfd,0xf9,0xe1,0xf1,
                            0x2a,0x26,0x36,0x2e,0x3e,0x6a,0x66,0x76,0x6e,0x7e),('C read',hex(c.pc))
            ops.append(c.pc)
            c.step()
            if op==0x4a:break
        else:raise AssertionError('No carry kill in UI continuation')
        results.append(((c.a,c.x,c.y,c.p,c.sp,c.pc),state(m)))
    assert results[0]==results[1]
    return dict(standard_far_entries=found,all144_public_targets_exclude_interiors=True,
                no_outside_same_bank_near_or_relative_ingress=True,
                apparent_fixed_alias_maps_other_bank=True,ui_C_dead_through_actual_GameLoop_LSR=ops,
                protocol='Original SFC-only UI tail drops only its inner return word; weapon uses normal SFC return.')


def run(raw, *, full=False, cold=False, isr=False):
    image = Build.compose(raw)
    assert Build.inverse(image) == raw
    bundle = W.Symbols.bundle()
    entry_proof=ingress(raw,bundle)
    cases = 0
    dead_return_c = []
    cuts=(set(),[])
    costs = Counter()
    for kind in ('ui', 'weapons'):
        rows = [(owner, {}) for owner in range(34)]
        rows += [(owner, dict(behavior=behavior,flags=flags,roll=roll,rogue=rogue,cv3=cv3,z2=z2,mario=mario,hurt=hurt,timer=timer))
                 for owner in (0,2,4,5,9,10,15,18,19,20,33)
                 for behavior,flags,roll,rogue,cv3,z2,mario,hurt,timer in
                 ((0,0,0,0,0,0,0,0,0),(1,32,0,0,0,0,0,0,0),
                  (1,64,0,1,1,1,4,0,0),(1,0,1,0,3,1,0,0,1),
                  (1,0,0,0,0,0,0,2,0))]
        if full:
            rows += [(owner, dict(p=p)) for owner in range(256) for p in (0x20,0x69,0xed)]
            rows += [(owner,{field:value}) for owner,field in ((2,'rogue'),(5,'cv3'),(4,'z2'),(9,'roll')) for value in range(256)]
            rows += [(owner,dict(p=p)) for owner in (0,2,4,5,9,10,15,18,19)
                     for p in range(256)if p&32]
            rows += [(owner,dict(argument=a,p=p,rogue=1,cv3=1,z2=1,roll=1))
                     for owner in (0,2,4,5,9,10,15,18,19,20,33)
                     for a in (0,0x80,255)for p in (0x20,0x69)]
        for owner, options in rows:
            pair = [execute(seed(code,bundle), kind, owner,
                            cuts=cuts if isr and code is image and owner in (0,2,4,5,9,15,18,19) else None,
                            **options) for code in (raw,image)]
            a,z = pair
            assert a['exit'] == z['exit'], (kind,owner,options,'owner',a['exit'],z['exit'])
            assert a['regs'][:3] == z['regs'][:3], (kind,owner,options,'AXY',a['regs'],z['regs'])
            if a['regs'][3] != z['regs'][3]:
                assert kind == 'ui' and a['exit'] == 'return' and (a['regs'][3]^z['regs'][3]) == 1, (kind,owner,options,'P',a['regs'],z['regs'])
                dead_return_c.append((owner,options))
            assert a['state'] == z['state'], (kind,owner,options,'application state')
            costs[kind,owner] += z['cycles'] - a['cycles']
            cases += 1
    proof=dict(passed=True, source_CPU_only=True, cases=cases,
                       ingress=entry_proof,
                       parent_SHA256=Build.H(raw), candidate_SHA256=Build.H(image),
                       dead_UI_return_C_cases=dead_return_c,
                       scope='Mapped entry pairs; selected unchanged owner bodies stop at their original entry. Native InventoryUiTick and ExpandedWeapons run to return. Actual cold openings separately execute full Main/NMI.',
                       source_SHA256={Path(module.__file__).name:Build.H(Path(module.__file__).read_bytes())for module in(Build,__import__(__name__))if hasattr(module,'__file__')},
                       extents=[dict(file=at,bytes=len(old),before_SHA256=Build.H(old),after_SHA256=Build.H(new))for at,old,new in Build.static_extents()],
                       aggregate_costs_selected={f'{kind}:{owner}':value for (kind,owner),value in costs.items()if owner in (0,2,5,9,15,18,19,33)})
    if isr:proof['ISR']=Shared.interrupts(raw,cuts[1])
    if cold:proof['cold_openings']=opening(raw,image)
    return image,proof


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path,default=Path('build/prince-ground-bank-grab-1129/candidate.nes'))
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--cold',action='store_true')
    ap.add_argument('--isr',action='store_true')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    image,proof=run(args.parent.read_bytes(),full=args.full,cold=args.cold,isr=args.isr)
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        candidate=args.output/'candidate.nes'
        if candidate.exists():assert candidate.read_bytes()==image,'Frozen candidate differs'
        else:candidate.write_bytes(image)
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
