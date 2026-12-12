"""Finish exact held DW V2 source/review aggregates without repeating IRQ cuts.

All fixtures stay in memory. Existing stage values and their frozen writer
bindings are retained; the original partial receipt hash records provenance.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v2_1211 as C
import check_darkwing_joint_host_v2_1211 as S
import review_darkwing_joint_host_v2_1211 as V

B,T,CPU=V.B,V.T,V.CPU
PIN=V.PIN
SELF=Path(__file__).resolve()
LOADED=C.H(SELF.read_bytes())


def digest(value):return C.H(json.dumps(value,sort_keys=True,separators=(',',':')).encode())


def bindings(q):
    rows={**q.get('bindings',{}),**q.get('continuation_bindings',{})}
    for name,h in rows.items():
        path=Path(name) if Path(name).is_absolute() else C.ROOT/name
        assert C.H(path.read_bytes())==h,('Frozen binding changed',name)
    return len(rows)


def ancestry(image):
    """Run the real NMI ingress, then exercise both authenticated call frames."""
    p=C.program();s=p['symbols'];entry=T.W.address(T.W.Symbols.bundle(),'KbAudioFamily')
    assert entry==0xcbc5
    calls=[]
    for return_pc in(0xc856,0xc865):
        at=C.off(38,return_pc-2)
        assert image[at:at+3]==bytes((0x20,entry&255,entry>>8))
        calls.append(dict(JSR=return_pc-2,stack_return=return_pc,target=entry))
    seen=Counter();families=Counter();native_apis=Counter()
    def watch(c):
        m=c.memory;tag,pc=T.point(c)
        if tag==0xa6 and pc==entry:
            families[m[0x101+c.sp]|m[0x102+c.sp]<<8]+=1
        if tag==0xe6 and pc==s['JEntry']:
            ret=m[0x102+c.sp]|m[0x103+c.sp]<<8
            assert ret==0xc856,('Real typed ingress ancestry',hex(ret))
            seen[ret]+=1
        if tag==0xb3 and pc in(p['dw']['APIs']['Init'],p['dw']['APIs']['Play']):native_apis[pc]+=1
    CPU.watch=watch
    try:
        m=T.Q.P.start(image,'DARKWING DUCK')
        for _ in range(4):T.normal_nmi(m)
    finally:CPU.watch=None
    assert seen[0xc856]==4 and families[0xc856]==4 and 0xc865 not in families
    assert sum(native_apis.values())>=4
    # The finite CBC5 matrix stops at JEntry. Its stack-sensitive admission
    # contract is checked separately here, including rejected later C865.
    model=T.FlatBus(image)
    at=C.off(102,0xa000);model[0xa000:0xc000]=image[at:at+8192]
    c=T.Strict.Strict(memory=model);counts=Counter()
    for sp in(0x80,0xc0,0xdd):
        for saved_p in range(256):
            for ret in(0xc856,0xc865,0xc756):
                c.pc,c.a,c.x,c.y,c.p,c.sp=s['JEntry'],0xe6,0x25,0x61,saved_p,sp
                model[0x101+sp]=saved_p
                model[0x102+sp]=ret&255;model[0x103+sp]=ret>>8
                before=T.peek(model,0x101+sp,0x104+sp);model.writes.clear()
                stop=s['JPre']if ret==0xc856 else ret+1
                for _ in range(20):
                    if c.pc==stop:break
                    c.step()
                else:raise AssertionError(('Actual JEntry bound',sp,saved_p,ret,hex(c.pc)))
                assert c.sp==sp+3 and c.y==0x61
                assert T.peek(model,0x101+sp,0x104+sp)==before
                if ret==0xc856:
                    assert not model.writes
                    counts['first_C856_admitted']+=1
                else:
                    assert c.a==6 and c.x==sp and c.p&0xcf==saved_p&0xcf
                    assert model.writes==[(0x5115,0x9d)],model.writes
                    counts['later_C865_rejected'if ret==0xc865 else'wrong_high_rejected']+=1
    return dict(passed=True,literal_actual_C38_calls=calls,real_normal_NMI_frames=4,
        real_family_return_histogram=dict(families),real_typed_JEntry_return_histogram=dict(seen),
        real_native_API_calls=dict(native_apis),stack_gate_cases=dict(counts),all256_saved_P=True,
        checked_stack_pointers=[0x80,0xc0,0xdd],C856_tail_discards_PHP_and_family_return=True,
        later_C865_never_admitted=True,finite_CBC5_gate_stops_at_JEntry=True,
        scope='Actual four normal-NMI ancestries plus finite first/later/wrong-high JEntry stack frames; no arbitrary stack corruption theorem.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('source','structure','gate','owner','publication','admission'),required=True)
    args=ap.parse_args();out=C.OUT if args.stage=='source'else V.OUT
    prior=out.read_bytes();q=json.loads(prior)
    assert q['candidate_SHA256']==PIN and q['parent_SHA256']==C.PARENT
    verified=bindings(q);raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    if 'resume_checkpoint'not in q:
        q['resume_checkpoint']=dict(receipt_SHA256=C.H(prior),verified_bindings=verified,
            original_bindings=q['bindings'],stages_SHA256={name:digest(value)for name,value in q['stages'].items()},
            note='Existing frozen stage evidence retained; no IRQ cut or prior opening/lifecycle/menu rerun.')
    q['continuation_bindings']={str(SELF.relative_to(C.ROOT)).replace('\\','/'):LOADED}
    q['writer_stopped']=False;q['passed']=False;q.pop('error',None);q.pop('failure',None)
    def save():out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        S.Frozen.C=C;S.Frozen.Recorder=S.Recorder;S.Frozen.CPU=S.CPU
        use_cpu=S.CPU if args.stage=='source'else CPU
        with T.context(),patch.object(T.N,'NesMPU',use_cpu),patch.object(T.Q.P.O.UI.F,'NesMPU',use_cpu),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(B,'C',C):
            if args.stage=='source':
                q['stages']['foreign']=S.Frozen.foreign(raw,image);save();print('DW_V2_FOREIGN_PASS',flush=True)
                q['stages']['fresh_inverse']=S.fresh_inverse(raw,image)
            elif args.stage=='structure':
                q['stages']['structure']=V.structure(raw,image);save()
                q['stages']['fresh_inverse']=V.fresh_inverse(raw,image)
            elif args.stage=='gate':q['stages']['actual_family_CBC5']=B.family_gate(raw,image)
            elif args.stage=='owner':q['stages']['ownership']=B.ownership(image)
            elif args.stage=='publication':q['stages']['publication']=B.publication(image)
            elif args.stage=='admission':q['stages']['actual_C856_admission']=ancestry(image)
        q['verified_bindings_at_end']=bindings(q)
        assert C.H(SELF.read_bytes())==LOADED
        q['source_unchanged']=True;q['bindings_unchanged_at_end']=True
        required={'opening','lifecycle','menu','foreign','fresh_inverse'}if args.stage=='source'else{
            '5114_domain','structure','fresh_inverse','actual_family_CBC5','ownership','publication',
            'actual_C856_admission','fixed_IRQ','IRQ_normal','IRQ_paused'}
        q['passed']=all(row['passed']for row in q['stages'].values())
        q['source_review_complete']=required<=set(q['stages'])
        q['writer_stopped']=True
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.recorder=None;CPU.watch=None;S.CPU.recorder=None
    save();print('DW_V2_CONTINUATION '+json.dumps(dict(stage=args.stage,passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(out.read_bytes()),bindings=q['verified_bindings_at_end'],writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
