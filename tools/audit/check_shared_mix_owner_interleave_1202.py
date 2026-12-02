"""Public mixed-entry/NMI interleave regression; source CPU, no outputs.

The genuine Bass published seed is normal-NMI-ready. A legal brick cue is
queued at the first pulse's post-owner-store cut. This is a standalone public
entry stress contract, not a claim of an observed foreground gameplay caller.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_empty_sfx_mix_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P

N,W,B=P.N,P.W,P.B
H=lambda q:sha256(q).hexdigest()


def run(c,stop,bound=250000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return
        assert c.memory[c.pc],('Mixer interleave BRK',hex(c.pc),c.memory.rawtags)
        c.step()
    raise AssertionError(('Mixer interleave bound',hex(c.pc),c.sp,stop))


def qualify(raw,candidate=None,*,expect_equal=True):
    raw=bytes(raw);C.guard(raw)
    image=C.transform(raw)if candidate is None else bytes(candidate)
    assert C.inverse(image,expected_parent=H(raw))==raw
    models=[];rows=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus):
        warm=P.start(raw,'BASS')
        assert warm[0x139]==0 and N.get(warm,'OperMode')==1
        seed=N.NesMPU(memory=warm,pc=0x5b00)
        for code in(raw,image):
            c=Shared.clone(seed,code);m=c.memory
            # This is the original direct-mixer input domain, also used by
            # the retained CA:BFED far emitter. No admission guard is reset.
            m[C.FIELDS['GuestMixMask']]=8;m[C.FIELDS['GuestMixChanged']]=8
            m[0x16a]=8;m[0x16c:0x16e]=C.START.to_bytes(2,'little')
            c.pc,c.sp,c.a,c.x,c.y,c.p=0x15a,224,C.TAG,15,3,0x69
            c.stPushWord(0x5aff)
            for field in('writes','ram_writes','ppu_log','blocked',
                          'joint_reads','joint_io_writes','joint_oam_dma'):
                getattr(m,field).clear()
            for _ in range(1000):
                if c.pc==0xa593 and m.rawtags[1]==C.TAG:break
                c.step()
            else:raise AssertionError('Mixer first post-owner-store cut')
            assert m[C.FIELDS['GuestMixOwner']]==0 and m[0x139]==0
            assert code[C.off(C.START):C.off(C.START)+5]==bytes.fromhex('a9008de472')
            # Authentic noise cue1 is captured by the real normal NMI.
            m[C.FIELDS['NoiseSoundQueue']]=1
            before=(c.a,c.x,c.y,c.p&0xef,c.sp,c.pc,
                bytes(list.__getitem__(m,slice(0x101+c.sp,0x200))))
            stop=c.pc,c.sp;c.nmi();run(c,stop)
            assert (c.a,c.x,c.y,c.p&0xef,c.sp,c.pc,
                bytes(list.__getitem__(m,slice(0x101+c.sp,0x200))))==before
            after=dict(owner=m[C.FIELDS['GuestMixOwner']],mask=m[C.FIELDS['GuestMixMask']],
                       NmiDisable=m[0x139])
            assert after==dict(owner=8,mask=8,NmiDisable=255)
            run(c,(0x5b00,224),bound=10000)
            models.append(m)
            rows.append(dict(regs=[c.a,c.x,c.y,c.p,c.sp,c.pc],post_NMI=after,
                APU=bytes(list.__getitem__(m,slice(0x4000,0x4010))).hex(),
                ApuLast=bytes(list.__getitem__(m,slice(0x72ca,0x72da))).hex(),
                APU_write_count=sum(0x4000<=a<0x4018 for a,v in m.joint_io_writes)))
    a,b=models
    differences=[(i,list.__getitem__(a,i),list.__getitem__(b,i))for i in range(0x8000)
                 if not 0x100<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(b,i)]
    live=(bytes(list.__getitem__(a,slice(0x1e1,0x200)))==bytes(list.__getitem__(b,slice(0x1e1,0x200))))
    same=(rows[0]['regs']==rows[1]['regs']and J.state(a)==J.state(b)and live
        and bytes(list.__getitem__(a,slice(0x100,0x140)))==bytes(list.__getitem__(b,slice(0x100,0x140)))
        and all(getattr(a,k)==getattr(b,k)for k in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes')))
    if expect_equal:assert same,('Volatile GuestMixOwner public/NMI mismatch',rows,differences[:24])
    paths=(__file__,C.__file__,J.__file__,Shared.__file__,P.__file__,N.__file__,W.__file__,B.__file__)
    return dict(passed=same,parent_SHA256=H(raw),candidate_SHA256=H(image),
        real_cold_Bass_normal_ready_seed=True,cut=[C.TAG,0xa593],
        before_NMI_owner=0,normal_NMI_restores_foreground=True,post_NMI_owner=8,
        rows=rows,differences=differences[:24],exact_complete_public_state_IO=same,
        source_CPU_only=True,ROM_copies=0,Mesen=False,output_files=0,
        scope='Standalone public mixed-entry normal-NMI stress; no observed foreground gameplay or nested-overrun timing claim.',
        source_SHA256={Path(p).resolve().as_posix():H(Path(p).read_bytes())for p in paths})


if __name__=='__main__':
    import ctypes,json
    priority=ctypes.windll.kernel32.SetPriorityClass;priority.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
    assert priority(ctypes.c_void_p(-1),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print('MIX_OWNER_INTERLEAVE '+json.dumps(qualify(raw),separators=(',',':')),flush=True)
