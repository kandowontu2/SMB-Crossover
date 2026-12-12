"""Review the actual C9C6/CA74/CBC8 first-call ancestry, not a fake JSR CBC5."""
from collections import Counter
from pathlib import Path

import continue_darkwing_joint_v2_menu_review_1211 as Menu

Cold=Menu.Cold
R=Cold.Run


def ancestry(image):
    C,T,CPU=R.C,R.T,R.CPU;p=C.program();s=p['symbols'];entry=T.W.address(T.W.Symbols.bundle(),'KbAudioFamily')
    assert entry==0xcbc5
    def at(pc,size):return image[C.off(38,pc):C.off(38,pc)+size]
    assert at(0xc854,3)==bytes.fromhex('20c6c9')
    assert at(0xc9c6,6)==bytes((0xad,s['SelectedCharacter']&255,s['SelectedCharacter']>>8,0x4c,0x74,0xca))
    assert at(0xca74,7)==bytes.fromhex('c90ef03d4cc8cb')
    assert at(0xc863,3)==bytes((0x20,entry&255,entry>>8))
    points=Counter();returns=Counter();apis=Counter()
    def watch(c):
        m=c.memory;tag,pc=T.point(c)
        if tag==0xa6 and pc in(0xc9c6,0xca74,entry,entry+3):
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8;points[(pc,ret)]+=1
        if tag==0xe6 and pc==s['JEntry']:
            ret=m[0x102+c.sp]|m[0x103+c.sp]<<8
            assert ret==0xc856;returns[ret]+=1
        if tag==0xb3 and pc in(p['dw']['APIs']['Init'],p['dw']['APIs']['Play']):apis[pc]+=1
    CPU.watch=watch
    try:
        m=T.Q.P.start(image,'DARKWING DUCK')
        for _ in range(4):T.normal_nmi(m)
    finally:CPU.watch=None
    assert returns==Counter({0xc856:4})
    assert points==Counter({(0xc9c6,0xc856):4,(0xca74,0xc856):4,(0xcbc8,0xc856):4}),points
    assert sum(apis.values())>=4
    model=T.FlatBus(image);a=C.off(102,0xa000);model[0xa000:0xc000]=image[a:a+8192]
    c=T.Strict.Strict(memory=model);counts=Counter()
    for sp in(0x80,0xc0,0xdd):
        for saved in range(256):
            for ret in(0xc856,0xc865,0xc756):
                c.pc,c.a,c.x,c.y,c.p,c.sp=s['JEntry'],0xe6,0x25,0x61,saved,sp
                model[0x101+sp]=saved;model[0x102+sp]=ret&255;model[0x103+sp]=ret>>8
                before=T.peek(model,0x101+sp,0x104+sp);model.writes.clear()
                stop=s['JPre']if ret==0xc856 else ret+1
                for _ in range(20):
                    if c.pc==stop:break
                    c.step()
                else:raise AssertionError(('Actual JEntry bound',sp,saved,ret,hex(c.pc)))
                assert c.sp==sp+3 and c.y==0x61 and T.peek(model,0x101+sp,0x104+sp)==before
                if ret==0xc856:
                    assert not model.writes;counts['first_C856_admitted']+=1
                else:
                    assert c.a==6 and c.x==sp and c.p&0xcf==saved&0xcf
                    assert model.writes==[(0x5115,0x9d)]
                    counts['later_C865_rejected'if ret==0xc865 else'wrong_high_rejected']+=1
    return dict(passed=True,actual_first_JSR=0xc854,first_stack_return=0xc856,
        first_tail_chain=[0xc9c6,0xca74,0xcbc8],later_JSR_CBC5=0xc863,later_stack_return=0xc865,
        real_normal_NMI_frames=4,real_route_points=[dict(PC=pc,stack_return=ret,count=count)for(pc,ret),count in sorted(points.items())],
        real_JEntry_return_histogram=dict(returns),native_API_calls=dict(apis),stack_gate_cases=dict(counts),
        all256_saved_P=True,checked_stack_pointers=[0x80,0xc0,0xdd],
        C856_tail_discards_PHP_and_family_return=True,later_C865_never_admitted=True,
        finite_CBC5_gate_stops_at_JEntry=True,
        scope='Four observed first-call normal-NMI ancestries and 2304 finite JEntry frames; no arbitrary stack corruption or later-call admission theorem.')


def main():
    R.ancestry=ancestry
    original=Menu.Path
    # Menu's source already has an immutable binding in the retained history.
    # Select this adapter as the current writer while keeping its menu fix.
    class ThisPath:
        def __init__(self,*args):pass
        def resolve(self):return Path(__file__).resolve()
    Menu.Path=ThisPath
    try:Menu.main()
    finally:Menu.Path=original


if __name__=='__main__':main()
