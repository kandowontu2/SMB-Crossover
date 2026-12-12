"""Compare held reader experiment at complete NMI/Main returns; one aggregate."""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch
import compose_ff_music_reader_1212 as R
import study_ff_music_cycles_1212 as P

C,V,F,T=R.C,P.V,P.F,P.T
CPU=F.CPU
OUT=P.OUT


def run():
    report=json.loads(OUT.read_bytes())
    assert report['passed'] and report['current_SHA256']==R.PARENT
    raw=C.Joint.ROM.read_bytes();image=R.compose(raw)
    assert R.inverse(image)==raw
    q=dict(passed=False,source_only=True,held=True,ROM_files=0,Mesen=False,
           candidate_SHA256=R.H(image),changed_bank=C.CORE_BANK,results=[],
           layouts=[dict(name=r['name'],PC=r['PC'],stop=r['stop'],
                         before_SHA256=R.H(r['before']),after_SHA256=R.H(r['after']),
                         source=r['source']) for r in R.program()],
           bindings={str(Path(p).resolve()):R.H(Path(p).read_bytes()) for p in
                     (__file__,R.__file__,P.__file__,C.__file__,V.__file__,F.__file__)})
    old=report.get('reader_experiment')
    if old and old.get('failure'):
        q['negative_V1']=dict(failure=old['failure'],candidate_SHA256=old['candidate_SHA256'],
            finding='Reader-only omission changed imported JZpImage E3/E4 at 7327/7328 despite native ZP and original driver/APU matching. V2 restores the imports before bridge publication.')
    report['reader_experiment']=q
    def save():OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(F,'C',C),patch.object(F,'Recorder',V.Recorder),\
             patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for name in C.NAMES:
                models=[];recorders=[]
                for code in (raw,image):
                    recorder=V.Recorder();CPU.recorder=recorder
                    models.append(T.Q.P.start(code,name));recorders.append(recorder)
                savings=Counter();phases=[]
                for phase,pad in (('idle',0),('walking',1)):
                    costs=[]
                    for frame in range(8):
                        pair=[]
                        for m,recorder in zip(models,recorders):
                            CPU.recorder=recorder
                            pair.append(T.B.main_step(m,pad))
                        a,b=models
                        left,right=T.J.state(a),T.J.state(b)
                        assert left==right,(name,phase,frame,'Complete native state',
                            [i for i,(x,y) in enumerate(zip(left,right)) if x!=y],
                            [(hex(i),list.__getitem__(a,i),list.__getitem__(b,i)) for i in range(0x8000)
                             if not 0x17b<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(b,i)][:12])
                        for log in ('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log'):
                            assert getattr(a,log)==getattr(b,log),(name,phase,frame,log)
                        assert T.peek(a,0x140,0x17b)==T.peek(b,0x140,0x17b)
                        assert pair[0][0]==pair[1][0],('Main unchanged',pair)
                        delta=pair[0][1]-pair[1][1]
                        savings[delta]+=1;costs.append(delta)
                    phases.append(dict(phase=phase,paired_updates=8,Main_delta=0,
                                       NMI_mean_saved=sum(costs)/8,NMI_max_saved=max(costs),NMI_min_saved=min(costs)))
                original=[r.result() for r in recorders]
                assert original[0]==original[1],('Ordered original music replay',name)
                row=dict(name=name,phases=phases,savings_histogram=dict(sorted(savings.items())),
                         original_replay=original[0],full_native_RAM_WRAM_maps_PPU_and_ordered_hardware_exact=True)
                q['results'].append(row);save()
                print('FF_READER',json.dumps(row,separators=(',',':')),flush=True)
        assert C.Joint.ROM.read_bytes()==raw
        assert all(R.H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
        q.update(passed=True,scope='64 complete paired source Main/NMI updates following separate genuine cold roster selections, plus original driver state and ordered APU replay. Borrowed E3/E4 differ inside the core; Play epilogue restores imports before bridge publication. Dynamic interrupt-cut and native cadence qualification remain required. No ROM installed.')
    except BaseException as e:
        q['failure']=repr(e)
        raise
    finally:
        CPU.recorder=None
        save()


if __name__=='__main__':run()
