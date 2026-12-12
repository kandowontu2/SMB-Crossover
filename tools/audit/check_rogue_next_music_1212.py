"""Finite selector plus complete Rogue scene/controls; one bounded aggregate."""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch
import compose_rogue_next_music_1212 as C
import check_shared_metroid_mask_selector_1203 as Finite
import check_rogue_fast_music_1212 as Whole

T,N,CPU=Whole.T,Whole.N,Whole.CPU
OUT=C.ROOT/'build/rogue-next-music-1212/receipt.json'


def finite(raw,image):
    pair=[Finite.CPU(memory=Finite.Bus(r),pc=C.START) for r in (raw,image)]
    hist=Counter();cases=0;xs=Finite.XS
    scratch=(0x6f8a,0x6f99,*range(0xe0,0xe6),0x1de,0x1df,0x1e0)
    initial=[bytes(c.memory) for c in pair]
    def one(mask,status,x):
        nonlocal cases
        for c,base in zip(pair,initial):
            m=c.memory
            for at in scratch:list.__setitem__(m,at,base[at])
            c.pc,c.a,c.x,c.y,c.p,c.sp=C.START,mask,x,71,status,224
            c.processorCycles=0;c.stPushWord(0x5aff);m.writes.clear();m.reads.clear();Finite.run(c)
        a,b=pair
        assert T.regs(a)==T.regs(b),('Exact leaf AXYP/SP',mask,status,x,T.regs(a),T.regs(b))
        touched={at for c in pair for at,value in c.memory.writes}
        assert touched<=set(scratch),('Owned stores only',touched-set(scratch))
        assert all(list.__getitem__(a.memory,at)==list.__getitem__(b.memory,at) for at in touched)
        # Descriptor data is immutable C97:D2xx. Only its first four reads
        # and four private E0..E3 stores reverse; all other operations match.
        aa=[(at,value) for at,value in a.memory.writes if not 0xe0<=at<=0xe3]
        bb=[(at,value) for at,value in b.memory.writes if not 0xe0<=at<=0xe3]
        assert aa==bb,('Other ordered writes',mask,status,x)
        assert sorted((at,value) for at,value in a.memory.reads)==sorted((at,value) for at,value in b.memory.reads),('Exact read multiset',mask,status,x)
        delta=a.processorCycles-b.processorCycles;assert delta==6,(mask,status,x,delta)
        hist[delta]+=1;cases+=1
    for mask in range(256):
        for status in range(256):one(mask,status,xs[status%len(xs)])
    for x in xs:
        for mask in range(256):one(mask,0x31,x)
    return dict(passed=True,cases=cases,all256_masks=True,all256_inputP=True,descriptor_offsets=list(xs),
                unmasked_final_memory_and_AXYP_SP_exact=True,cycle_saving_histogram=dict(hist),
                reordered_only_immutable_descriptor_reads_and_private_E0_E3_stores=True)


def main():
    raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
    p=C.program()
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),source_only=True,Mesen=False,
        ROM_files=0,new_RAM=0,changed_bytes=sum(a!=b for a,b in zip(raw,image)),stages={},
        published_D4EE_RTS_literal=True,assembly=p['source'],
        bindings={str(Path(f).resolve()):C.H(Path(f).read_bytes()) for f in
            (__file__,C.__file__,C.Parent.__file__,C.Frozen.__file__,Finite.__file__,Whole.__file__)})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def stage(name,value):q['stages'][name]=value;save();print('ROGUE_NEXT',name,flush=True)
    try:
        print('ROGUE_NEXT_COMPOSE',q['candidate_SHA256'],q['changed_bytes'],flush=True);save()
        stage('finite',finite(raw,image))
        with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            old=T.Q.P.start(raw,'ROGUE DAWN');new=T.Q.P.start(image,'ROGUE DAWN')
            assert T.J.state(old)==T.J.state(new),'Separate genuine cold exact state'
            stage('scenes',Whole.scene_pairs(old,raw,image))
            stage('controls',Whole.controls(old,raw,image))
        assert C.H(C.parent())==C.PARENT
        assert all(C.H(Path(f).read_bytes())==h for f,h in q['bindings'].items())
        q.update(passed=True,scope='68,096 finite leaf pairs plus 1,440 scene and 212 control NMI pairs. Exact hardware and unmasked state; only immutable descriptor read/private copy order changes. Source-only; root owns native timing and IRQ qualification.')
    except BaseException as e:q['failure']=repr(e);raise
    finally:save()


if __name__=='__main__':main()
