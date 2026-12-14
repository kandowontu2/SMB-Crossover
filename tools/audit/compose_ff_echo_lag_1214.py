"""Remove the installed FF transport's fourteen idempotent WRAM echoes.

One memory-only, four-class candidate. No ROM writer or emulator access.
The old callback/return address, final raw flags and saved-C continuation
stay fixed. All public APIs and the driver/readers/score remain literal.
"""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from functools import lru_cache
from unittest.mock import patch
import argparse,json

import compose_ff_transport_1212 as Base
import check_ff_transport_1212 as Check
import check_music_space_1213 as Moved

ROOT,H,off,T,N=Base.ROOT,Base.H,Base.off,Check.T,Check.N
PARENT='39cd6be48fcddff456a5e4ebf01b5d852f4ba0168012a5b6bb500f133c3d7410'


@lru_cache(None)
def program():
    p=Base.program();s=p['symbols'];pc=s['FfTransport']
    source=f'''.segment "FAST"
FfTransport:
 jsr ${Moved.NEW:04x}
FfTransportCoreReturn:
 ldx #14
 lda $eb
 cpx #14
 jmp ${s['FfBankReturn']:04x}
 .byte $ea,$ea,$ea,$ea,$ea,$ea,$ea,$ea,$ea,$ea,$ea
'''
    a=Base.FF.Core.assemble(source,{'FAST':(pc,23)})
    assert len(a['images']['FAST'])==23
    assert all(a['symbols'][k]==s[k]for k in('FfTransport','FfTransportCoreReturn'))
    old=b'\x20'+Moved.NEW.to_bytes(2,'little')+p['images']['FF_TRANSPORT'][3:]
    new=a['images']['FAST']
    store=next(r['pc']for r in p['instructions']if r['op']=='STA')
    return dict(base=p,PC=pc,before=old,after=new,store_PC=store,source=source,
                symbols=a['symbols'],instructions=a['instructions'])


def compose(raw):
    assert H(raw)==PARENT
    p=program();at=off(47,p['PC'])
    assert raw[at:at+23]==p['before'],(hex(p['PC']),p['before'].hex(),raw[at:at+23].hex())
    move=Moved.component()
    for pc,blob in ((0xc000,p['base']['ff']['core']['images']['FF_CORE']),
                    (0xc778,p['base']['ff']['selector']['images']['FF_CLASS']),
                    (Moved.NEW,move['moved'])):
        assert raw[off(47,pc):off(47,pc)+len(blob)]==blob,('Current FF code/selector/relocated dispatch',hex(pc))
    image=bytearray(raw);image[at:at+23]=p['after']
    return bytes(image)


def inverse(image):
    p=program();at=off(47,p['PC'])
    assert image[at:at+23]==p['after']
    raw=bytearray(image);raw[at:at+23]=p['before']
    assert H(raw)==PARENT
    return bytes(raw)


class CPU(Check.CPU):
    recorder=None
    def step(self):
        p=program();m=self.memory
        echo=T.point(self)==(0xaf,p['store_PC'])
        if echo:
            if not hasattr(m,'ff_removed_echoes'):m.ff_removed_echoes=[]
            at=p['base']['ff']['symbols']['JZpImage']+self.x
            assert 0<=self.x<14 and m[at]==self.a,('Idempotent echo',hex(at),self.a)
            first=len(m.writes)
        result=super().step()
        if echo:
            assert len(m.writes)==first+1
            m.ff_removed_echoes.append((first,m.writes[first]))
        return result


class Recorder(Check.Recorder):
    def watch(self,c):
        # The December13 storage compaction gave C800..DFFF to newer hosts.
        # Their common identity gateway (currently DF21) executes briefly for
        # FF too, before restoring C38. It is outside the bound FF component.
        if T.point(c)[0]==0xaf and not 0xc000<=c.pc<0xc800:
            assert self.pending is None,('FF source frame escaped its owned code',hex(c.pc))
            return
        try:return super().watch(c)
        except AssertionError as error:
            raise AssertionError(('Current FF replay point',T.point(c),tuple(c.memory.rawtags),c.sp,str(error)))from error


def equal(pair,cpus,label):
    a,b=pair
    assert T.J.state(a)==T.J.state(b),(label,'Complete application/WRAM/hardware state')
    assert T.regs(cpus[0])==T.regs(cpus[1]),(label,'Raw AXYP/SP/PC')
    assert T.peek(a,0x100,0x200)==T.peek(b,0x100,0x200),(label,'Complete page1 including retired stack')
    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
        assert getattr(a,field)==getattr(b,field),(label,field)
    removed=dict(a.ff_removed_echoes)
    assert all(a.writes[i]==row for i,row in removed.items())
    assert [row for i,row in enumerate(a.writes)if i not in removed]==b.writes,(label,'Only actual idempotent echoes removed')
    assert a.ram_writes==b.ram_writes,(label,'Banked private WRAM writes')
    assert not b.ff_removed_echoes
    assert not a.blocked and not b.blocked
    return len(removed)//14


def full(m,recorder,watch=None):
    m.ff_removed_echoes=[];CPU.recorder=recorder
    try:return Check.Shared.full(m,watch)
    finally:CPU.recorder=None


def primitive(pair,p):
    histogram=Counter();cases=0;s=p['base']['ff']['symbols']
    for bank in p['base']['E_banks']:
        for flags in range(256):
            cpus=[]
            for m in pair:
                T.clear(m);m.ff_removed_echoes=[];m.raw_page(3,bank|128)
                for i,z in enumerate(range(0xde,0xec)):list.__setitem__(m,z,(flags*37+i*19+11)&255)
                for i in range(14):list.__setitem__(m,s['JZpImage']+i,(flags*53+i*7+23)&255)
                list.__setitem__(m,s['JMode'],4 if flags%16==0 else 5)
                list.__setitem__(m,s['JParam'],0x44)
                c=CPU(memory=m,pc=p['base']['symbols']['JFfCallBridge'])
                c.a,c.x,c.y,c.p,c.sp=0xa7,37,91,flags,224;c.stPushWord(0x5aff)
                T.execute(c,(0x5b00,224),bound=100000);cpus.append(c)
            calls=equal(pair,cpus,('All raw P',bank,flags))
            delta=cpus[0].processorCycles-cpus[1].processorCycles
            assert calls==1 and delta==223
            histogram[delta]+=1;cases+=1
    return dict(cases=cases,all256_input_raw_P=True,raw_output_P_exact=True,
                E_banks=list(p['base']['E_banks']),cycle_savings=dict(histogram),
                native_scratch_and_each_imported_image_byte_covers256_values=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();raw=Base.ROM.read_bytes();image=compose(raw);p=program();assert inverse(image)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),candidate_SHA256=H(image),
           bank=47,PC=p['PC'],before=p['before'].hex(),after=p['after'].hex(),families=[],
           changed_bytes=sum(a!=b for a,b in zip(p['before'],p['after'])),new_RAM=0,
           bindings={Path(x).name:H(Path(x).read_bytes())for x in(__file__,Base.__file__,Check.__file__,Moved.__file__)})
    q['fixed_IRQ']=Check.Shared.IRQ.fixed(raw,image)
    with ExitStack()as stack:
        stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
        stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
        stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
        stack.enter_context(patch.object(Check.Shared,'CPU',CPU))
        for name in Base.FF.NAMES:
            pair=[T.Q.P.start(code,name)for code in(raw,image)]
            assert T.J.state(pair[0])==T.J.state(pair[1]),(name,'Independent cold/menu/Start')
            rs=[Recorder(p['base'],True)for _ in pair]
            # Recorders begin after cold and need the original FF state. A real
            # current-area request performs the ordinary native constructor.
            costs=Counter();ticks=0;vectors=0;cuts=[]
            phases=[('ground',dict(AreaMusicQueue=1,EventMusicQueue=0),32)]
            phases += [(role,dict(AreaMusicQueue=a,EventMusicQueue=e),2)for role,(a,e)in Check.Shared.Flat.ROLES.items()if role!='ground']
            phases += [('fx',dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1),4),
                       ('pause',dict(GamePauseStatus=1),2),('resume',dict(GamePauseStatus=0,PauseSoundQueue=2),4)]
            for phase,fields,count in phases:
                for tick in range(count):
                    if tick==0:
                        for m in pair:N.put(m,**fields)
                    seed=N.fork(pair[1])if name=='FF WHITE MAGE'and phase in('ground','resume')and tick==1 else None
                    cpus=[full(m,r)for m,r in zip(pair,rs)]
                    calls=equal(pair,cpus,(name,phase,tick));saved=cpus[0].processorCycles-cpus[1].processorCycles
                    assert saved==223*calls,(name,phase,tick,saved,calls)
                    assert rs[0].result()==rs[1].result()
                    costs[saved]+=1;ticks+=1
                    if seed is not None:
                        seen=set();heads={r['pc']for r in p['instructions']}
                        def watch(c):
                            nonlocal vectors
                            if T.point(c)[0]!=0xaf or c.pc not in heads:return
                            key=(c.pc,c.x,c.sp,bool(c.p&4))
                            if key in seen:return
                            seen.add(key)
                            if c.p&4:
                                before=T.regs(c);clock=c.processorCycles;c.irq()
                                assert T.regs(c)==before and c.processorCycles==clock;return
                            for pending in(0,128):
                                cost,_=Check.Shared.IRQ.vector(c,pending,cpus[1]);assert cost==120;vectors+=1
                            cuts.append(dict(phase=phase,PC=c.pc,P=c.p,SP=c.sp))
                        replay=full(seed,None,watch)
                        assert T.regs(replay)==T.regs(cpus[1])and T.J.state(seed)==T.J.state(pair[1])
            q['families'].append(dict(name=name,NMI_pairs=ticks,cycle_savings=dict(costs),
                                      original_source=rs[1].result(),IRQ_vectors=vectors,IRQ_cuts=cuts))
            print('FF_ECHO_FAMILY',name,ticks,dict(costs),vectors,flush=True)
        q['all_raw_flags']=primitive(pair,p)
        print('FF_ECHO_ALL_P',q['all_raw_flags']['cases'],flush=True)
    assert sum(r['IRQ_vectors']for r in q['families'])>0
    q.update(passed=True,scope='Current independent cold/menu/Start plus actual full NMI and original FF source replay for four classes. All raw endpoint flags, complete page1 stack, application/WRAM/hardware exact; only fourteen individually observed self-store events omitted per call. Actual unmasked IRQ/RTI continuation at reached new transport heads. No native cadence or physical waveform claim.')
    args.output.mkdir(parents=True,exist_ok=True);(args.output/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_ECHO_COMPLETE',q['candidate_SHA256'],flush=True)


if __name__=='__main__':main()
