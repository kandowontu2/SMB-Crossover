"""Genuine menu/lives and stage continuation for the scoped CHR loan."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import qualify_lives_menu_portraits_1214 as Q
import qualify_lives_palette_continuation_1214 as Stage
import compose_lives_chr_loan_1214 as Bridge

H=lambda b:sha256(b).hexdigest()

def consumers_and_cycles(raw,name):
    T=Q.I.T;BaseBus=Q.BASE;ParentRecorder=Q.RECORDER
    class ReadBus(BaseBus):
        def __getitem__(self,at):
            if isinstance(at,int)and at in getattr(self,'timer_pending',set())and not getattr(self,'timer_in_ISR',False):
                self.timer_reads.append((getattr(self,'timer_pc',None),at))
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if isinstance(at,int):getattr(self,'timer_pending',set()).discard(at)
            return super().__setitem__(at,value)
    def watch(c):
        m=c.memory
        if not hasattr(m,'timer_pending'):
            m.timer_pending=set();m.timer_reads=[];m.timer_samples=[];m.timer_frame=None;m.outer_frame=None
        if getattr(c,'timer_ISR_stop',None)==(c.pc,c.sp):c.timer_ISR_stop=None
        m.timer_in_ISR=bool(getattr(c,'timer_ISR_stop',None));m.timer_pc=T.point(c)
        if m.timer_in_ISR:return
        if m.timer_frame and(c.pc,c.sp)==m.timer_frame['stop']:
            f=m.timer_frame;m.timer_samples.append(dict(entry=f['entry'],task=f['task'],timer=f['timer'],cycles=c.processorCycles-f['cycles']))
            m.timer_pending|={0x162,0x16c,0x16d};m.timer_frame=None
        if m.outer_frame and(c.pc,c.sp)==m.outer_frame[1]:
            m.lives_foreground_cycles=c.processorCycles-m.outer_frame[0];m.outer_frame=None
        if m.rawtags[1]!=0x83:return
        if c.pc==0xb3f0 and T.N.get(m,'OperMode')==1:
            ret=(m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8)+1
            m.outer_frame=c.processorCycles,(ret,(c.sp+2)&255)
        if c.pc in(0xb325,0xb33c)and m.timer_frame is None:
            ret=(m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8)+1
            m.timer_frame=dict(stop=(ret,(c.sp+2)&255),cycles=c.processorCycles,entry=c.pc,task=m[0x73f],timer=m[0x79d])
    def recorder(base):
        Parent=ParentRecorder(base)
        class CPU(Parent):
            def nmi(self):self.timer_ISR_stop=self.pc,self.sp;return super().nmi()
            def step(self):watch(self);return super().step()
        return CPU
    with patch.object(Q,'BASE',ReadBus),patch.object(Q,'RECORDER',recorder),patch.object(Q,'Bridge',Bridge):
        _,a=Q.fixture(raw,name,False);_,b=Q.fixture(raw,name,True)
    with T.context(),patch.object(T.B.Profile,'normal_nmi',Q.I.Hot.normal_nmi):
        Base=T.N.NesMPU
        class CPU(Base):
            def nmi(self):self.timer_ISR_stop=self.pc,self.sp;return super().nmi()
            def step(self):watch(self);return super().step()
        with patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            for step in range(220):
                for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
                if all((T.N.get(m,'OperMode_Task'),T.N.get(m,'GameEngineSubroutine'))==(3,8)for m in(a,b)):break
            else:raise AssertionError(('Cycle/consumer continuation bound',name))
    assert not a.timer_reads and not b.timer_reads,('Actual main caller read of retired FRC operands',name,a.timer_reads,b.timer_reads)
    assert len(a.timer_samples)==len(b.timer_samples)
    pairs=[]
    for old,new in zip(a.timer_samples,b.timer_samples):
        assert (old['entry'],old['task'],old['timer'])==(new['entry'],new['task'],new['timer'])
        pairs.append((old['entry'],old['task'],old['timer']==0,old['cycles'],new['cycles']))
    hist=Counter(pairs)
    return dict(passed=True,DisplayIntermediate_cycles=[a.lives_foreground_cycles,b.lives_foreground_cycles],
        DisplayIntermediate_delta=b.lives_foreground_cycles-a.lives_foreground_cycles,
        timer_cycles=[dict(entry=e,task=t,timer_zero=z,old=o,new=n,delta=n-o,calls=count)for(e,t,z,o,n),count in sorted(hist.items())],
        actual_main_reads_before_rewrite_of_0162_016C_016D=0,
        obligation='Actual normal initialized menu/Start/lives/task7/stage continuation. All three retired FRC operand bytes are rewritten before any main-thread read. NMI transport-copy reads are separated because actual ISR proof verifies all33SMC byte-for-byte preservation.',
        stage_updates=step+1)

def timers(raw):
    """Retain the native public timer ABI on the unaffected Mario route.

    The six intentional portrait publications and real loan repayment are
    qualified by genuine callers/continuations, rather than invented task6
    packets. This matrix exercises every task byte used by ScreenRoutines.
    """
    T=Q.I.T
    with patch.object(Q,'Bridge',Bridge):
        _,a=Q.fixture(raw,'MARIO',False);_,b=Q.fixture(raw,'MARIO',True)
    # The genuine fixtures have returned through different internal frame
    # depths. Give this separate public-call arena the same real parent
    # caller-stack bytes before installing its own5AFF return word.
    b[0x17b:0x200]=T.peek(a,0x17b,0x200)
    counts=0;dirty=set();costs=set()
    with T.context():
        for entry in ('ResetSpritesAndScreenTimer','ResetScreenTimer'):
            for task in range(15):
                for timer in (0,1,7,255):
                    for bits in range(64):
                        flags=0x30|(bits&15)|((bits&0x30)<<2)
                        results=[]
                        for m in(a,b):
                            T.N.put(m,ScreenRoutineTask=task,ScreenTimer=timer)
                            T.clear(m)
                            results.append(T.N.invoke(m,entry,a=83,x=71,y=109,p=flags))
                        assert tuple(results[0][k]for k in('A','X','Y','P'))==tuple(results[1][k]for k in('A','X','Y','P')),(entry,task,timer,flags,'Public AXYP',results)
                        deltas={i for i,(x,y)in enumerate(zip(T.peek(a,0,0x8000),T.peek(b,0,0x8000)))if x!=y}
                        persistent={i for i in deltas if not 0x17b<=i<=0x1e0}
                        assert persistent<={0x162,0x16a,0x16c,0x16d,0x179},(entry,task,timer,flags,'Unexpected native change',sorted(persistent))
                        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
                        assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.vram==b.vram
                        assert T.peek(a,0x1e1,0x200)==T.peek(b,0x1e1,0x200)
                        dirty|=persistent;costs.add((entry,results[1]['CPU']-results[0]['CPU']));counts+=1
    return dict(passed=True,cases=counts,all15_ScreenRoutines_tasks=True,screen_timers=[0,1,7,255],
        P_domain='All64 physical C/Z/I/D/V/N combinations with emulator B/U representation30',
        public_AXYP_live_stack_maps_VRAM_and_actor_music_exact=True,
        standard_FRC_argument_result_deltas=sorted(dirty),cycle_deltas=sorted(costs),
        limitation='Only the standard FRC argument/result bytes differ at return; caller-dead read closure is a separate actual-caller obligation. Retired internal return cells17B..1E0 are outside the live caller stack.')

def one(raw,name,continuation=False):
    with patch.object(Q,'Bridge',Bridge):
        old,a=Q.fixture(raw,name,False);new,b=Q.fixture(raw,name,True)
        assert old['A1_complete']==new['A1_complete'],('A1 exact',name)
        assert bytes(a.vram[0x2000:0x3f10])==bytes(b.vram[0x2000:0x3f10]),('All nametables/background palette retained',name)
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('All actor/music WRAM',name)
        assert Q.I.T.peek(a,3,11)==Q.I.T.peek(b,3,11),('All original R0..R7 values retained',name)
        if name in Q.NAMES:
            reference=Q.Menu.observe(raw,name)['pixels'];p=new['pixels']
            assert p['normalized_indexed_pixels_SHA256']==reference['normalized_indexed_pixels_SHA256'],('Canonical shape',name)
            assert p['sprite_palette'][1:4]==reference['sprite_palette'][1:4],('Canonical palette',name)
            assert p['pixel_bounds']['bottom_inclusive']==120
            assert p['pixel_bounds']['left']==reference['pixel_bounds']['left']-24
            assert p['pixel_bounds']['top']==reference['pixel_bounds']['top']-71
            assert b[0x2f6]==0xa7 and all(b[i]==0xf8 for i in range(0x2d0,0x300,4))
            assert a.vram[0x214b:0x2150]==b.vram[0x214b:0x2150],('WORLD text retained',name)
        else:
            assert old['actual_lives']==new['actual_lives'] and old['after_first_normal_NMI']==new['after_first_normal_NMI']
            assert bytes(a[0x200:0x8000])==bytes(b[0x200:0x8000]),('Foreign native state',name)
        result=dict(passed=True,name=name,old=old,new=new,all_nonpalette_VRAM_exact=True,
            all_actor_music_WRAM1_7_exact=True,typed_A1_complete_exact=True,
            native_deltas=[dict(address=i,old=x,new=y)for i,(x,y)in enumerate(zip(Q.I.T.peek(a,0,0x8000),Q.I.T.peek(b,0,0x8000)))if x!=y and not 0x17b<=i<0x200])
        persistent_native={r['address']for r in result['native_deltas']if r['address']<0x800 or 0x6000<=r['address']<0x8000}
        UI_owned={0,0x146,0x6de,0x162,0x16a,0x16c,0x16d,0x179}|set(range(0x147,0x153))|set(range(0x200,0x300))|set(range(0x4cd,0x4d4))|set(range(0x73e0,0x73ef))
        assert persistent_native<=UI_owned,('Non-UI native state changed',name,sorted(persistent_native-UI_owned))
        result['all_other_persistent_native_state_exact']=True
        if continuation:
            Main=Q.I.T.B.main_step;pending=[];visible_checks=0
            def main_step(m,*args,**kwargs):
                nonlocal visible_checks
                out=Main(m,*args,**kwargs)
                if (Q.I.T.N.get(m,'OperMode'),Q.I.T.N.get(m,'OperMode_Task'),Q.I.T.N.get(m,'GameEngineSubroutine'))!=(1,3,8):return out
                pending.append(m)
                if len(pending)==2:
                    left,right=pending;pending.clear()
                    if all((Q.I.T.N.get(v,'OperMode'),Q.I.T.N.get(v,'OperMode_Task'),Q.I.T.N.get(v,'GameEngineSubroutine'))==(1,3,8)for v in(left,right)):
                        visible=lambda v:[bytes(Q.I.T.peek(v,at,at+4))for at in range(0x200,0x300,4)if v[at]<239]
                        assert visible(left)==visible(right),('Every visible stage OAM cell',name,visible(left),visible(right))
                        visible_checks+=1
                return out
            with patch.object(Q.I.T.B,'main_step',main_step):result['continuation']=Stage.one(raw,name)
            result['continuation']['all_visible_stage_OAM_exact_updates']=visible_checks
            assert result['continuation']['passed'],('True stage continuation',name,result['continuation'])
        return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--continuation',action='store_true');ap.add_argument('--timers',action='store_true');ap.add_argument('--cycles',action='store_true')
    ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=Q.I.ROM.read_bytes();image=Bridge.compose(raw,grant=True)
    assert Bridge.inverse(image,H(raw),grant=True)==raw
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());key='lives_chr_loan_source_1214'
    q=allq.get(key,{})
    if q.get('candidate_SHA256')!=H(image):q=dict(rows={})
    q.update(ROM_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        bridge_source_SHA256=H(Path(Bridge.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    allq[key]=q
    if a.timers:
        q['public_timer_matrix']=timers(raw)
        path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
        print('LIVES_TIMER_CONTRACT',json.dumps(q['public_timer_matrix'],separators=(',',':')),flush=True)
    if a.cycles:
        for name in a.names or Q.NAMES:
            row=consumers_and_cycles(raw,name);q.setdefault('cycles_and_consumers',{})[name]=row
            path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
            print('LIVES_CYCLES_CONSUMERS',name,json.dumps(row,separators=(',',':')),flush=True)
    for name in (()if a.cycles else a.names or (()if a.timers else Q.NAMES)):
        q['rows'][name]=one(raw,name,a.continuation)
        path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
        print('LIVES_CHR_LOAN',name,q['rows'][name]['new']['pixels']['pixel_bounds'],q['rows'][name].get('continuation',{}).get('passed'),flush=True)
if __name__=='__main__':main()
