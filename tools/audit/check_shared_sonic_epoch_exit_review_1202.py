"""Independent Sonic epoch-exit ingress/public-normal review; stdout only.

Normal public calls retain their genuine published busy flag. The optional
8352 variation changes only preexisting stack contents, never the busy flag
or NmiDisable. No normal-ready fast-worker admission is manufactured.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import compose_shared_sonic_epoch_exit_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P
import check_shared_tail_residency_1130 as Residency
import compose_shared_dmc_funding_1130 as Dmc

N,W,B=P.N,P.W,P.B
H=lambda q:sha256(q).hexdigest()
ROOT=Path(__file__).resolve().parents[2]


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1,c.pc)


def regs(c):return c.a,c.x,c.y,c.p,c.sp,c.pc


def normalized(m,variant):
    state=list(J.state(m));q=[bytearray(v)for v in state[3]]
    hook=bytes.fromhex('4cafda'if variant else'4c82b0')
    worker=C.program()['images']['EXIT']if variant else b'\xff'*148
    assert bytes(q[2][0x1a7a:0x1a7d])==hook
    assert bytes(q[2][0x1aaf:0x1b43])==worker
    q[2][0x1a7a:0x1a7d]=bytes.fromhex('4c82b0');q[2][0x1aaf:0x1b43]=b'\xff'*148
    for bank in(2,3):
        expected=C.COOKIE if variant else C.OLD_COOKIE
        # Public retirement can invalidate byte0. Preserve validity/owner/
        # version as application outputs; normalize only exact build hash.
        assert bytes(q[bank][0x1fe3:0x1ff0])==expected[3:],(variant,bank,bytes(q[bank][0x1fe0:0x1ff0]).hex())
        q[bank][0x1fe3:0x1ff0]=C.OLD_COOKIE[3:]
    state[3]=tuple(map(bytes,q))
    return tuple(state),bytes(list.__getitem__(m,slice(0x100,0x140)))


def equal(a,b,label):
    assert regs(a)==regs(b),(label,'AXYP/SP/PC',regs(a),regs(b))
    assert normalized(a.memory,False)==normalized(b.memory,True),(label,'native/SMC/WRAM/maps/peripherals')
    assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(
        list.__getitem__(b.memory,slice(0x101+b.sp,0x200))),(label,'live stack')
    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(a.memory,field)==getattr(b.memory,field),(label,field)


def run(c,stop,watch=None):
    for _ in range(250000):
        if(c.pc,c.sp)==stop:return
        if watch:watch(c)
        assert c.memory[c.pc],('Public normal BRK',point(c))
        c.step()
    raise AssertionError(('Public normal bound',point(c),stop))


def public_call(seed,row,status,previous,stale,cuts=None):
    c=Shared.clone(seed);m=c.memory
    assert m[0x139]==0 and m[0x5fff]&1==0
    if previous is not None:m[0x727d]=previous
    if stale:m[0x1f9],m[0x1fa]=0x52,0x83
    target=0xb029 if row==37 else 0xb08c+row*3
    m[0x16a]=0x51;m[0x16c:0x16e]=target.to_bytes(2,'little')
    c.pc,c.a,c.x,c.y,c.p,c.sp=0x15a,0xc1,7,0,status,224;c.stPushWord(0x5aff)
    for field in('writes','ram_writes','ppu_log','blocked','joint_reads','joint_io_writes','joint_oam_dma'):
        getattr(m,field).clear()
    hit=[0]
    wanted={(0xc1,0xa738),(0xd5,0xb0b0),(0xd5,0xa8dc),(2,0xda40),(2,0xda43),
        (2,0xda45),(2,0xda7d),(2,0xda7e),(0xc1,0xa7d5),(0xc1,0xa779),(0xc1,0xa871)}
    def watch(z):
        at=point(z)
        if at==(2,0xda7a):hit[0]+=1
        if cuts is not None and at in wanted and at not in cuts:cuts[at]=Shared.clone(z)
    run(c,(0x5b00,224),watch)
    return c,hit[0]


def normal_public(models):
    rows=[];cases=0
    for name,seeds in models.items():
        hits=0;groups=0;scopes=set()
        for row in range(38):
            for status in(0x20,0x69,0xe5):
                for previous in(None,25):
                    for stale in(False,True):
                        a,ha=public_call(seeds[0],row,status,previous,stale)
                        b,hb=public_call(seeds[1],row,status,previous,stale)
                        equal(a,b,(name,row,status,previous,stale))
                        assert ha==hb;hits+=ha;groups+=1;cases+=1
                        scopes.add((a.memory[0x5fff],a.memory[0x139]))
        assert hits==0 and scopes=={(0,0)}
        rows.append(dict(name=name,cases=groups,success_hook_hits=hits,end_scope_disable=sorted(scopes)))
        print('SONIC_EPOCH_PUBLIC '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    assert cases==912
    return dict(passed=True,cases=cases,cohorts=rows,all38_rows_three_P_previous0_or25=True,
        actual_and_explicit8352_stale_stack=True,no_busy_or_NmiDisable_input_rewrite=True,
        complete_public_AXYP_SP_liveframe_state_and_ordered_IO_exact=True,
        cold_parent_and_candidate_have_actual_own_cookie=True,
        changed_code_and_exact_cookie_identity_only_normalized=True)


def foreground(c):
    m=c.memory
    return (c.a,c.x,c.y,c.p&0xef,c.sp,c.pc,
        bytes(list.__getitem__(m,slice(0x101+c.sp,0x200))),
        bytes(list.__getitem__(m,slice(0x15a,0x17b))),tuple(m.rawtags))


def normal_interrupts(models):
    count=0;sites=set()
    for name,seeds in models.items():
        for previous in(None,25):
            cuts=[{},{}]
            for i,seed in enumerate(seeds):public_call(seed,14,0x69,previous,True,cuts[i])
            assert set(cuts[0])==set(cuts[1]) and (2,0xda40)in cuts[0]
            for at in cuts[0]:
                pair=[Shared.clone(cuts[i][at])for i in range(2)]
                for c in pair:
                    assert c.memory[0x139]==0 and c.memory[0x5fff]&1==0
                    before=foreground(c);stop=c.pc,c.sp
                    c.nmi();run(c,stop)
                    assert foreground(c)==before,(name,previous,at,'normal NMI foreground')
                    run(c,(0x5b00,224))
                equal(*pair,(name,previous,at,'normal NMI public continuation'))
                count+=1;sites.add(at)
    return dict(passed=True,pairs=count,sites=sorted(sites),previous0_and25_both_forms=True,
        naturally0_guard_at_every_injected_normal_NMI=True,stale8352_stack_retained=True,
        foreground_AXYP_liveframe_SMC_maps_and_complete_public_return_exact=True,
        all_changed_mapper_transactions_absent_on_public_miss=True,
        no_fast_worker_normal_NMI_claim=True)


def source_review(raw):
    off=C.off;packet=C.Snapshot.page(raw,334);kernel=C.Snapshot.kernel(raw)
    assert packet[C.ORIGIN-0xd800:C.END-0xd800]==b'\xff'*148
    inside=lambda a:C.ORIGIN<=a<C.END
    refs=[];indexed=[]
    parts=(('kernel',0xa000,kernel),('metadata',0xd000,C.Snapshot.page(raw,328)),
        ('ring',0xd400,C.Snapshot.page(raw,333)),('feedback',0xd800,packet))
    absolute={0xad,0xae,0xac,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc,0x8d,0x8e,0x8c}
    idx={0xbd,0xb9,0xbc,0xbe,0x7d,0x79,0x1d,0x19,0x3d,0x39,0x5d,0x59,0xdd,0xd9,0xfd,0xf9,0x9d,0x99}
    for name,base,q in parts:
        for i in range(len(q)-2):
            a=q[i+1]|q[i+2]<<8
            if q[i]in absolute|{0x20,0x4c,0x6c}and inside(a):refs.append((name,base+i,q[i],a))
            if inside(q[i]|q[i+1]<<8):refs.append((name,base+i,'word',q[i]|q[i+1]<<8))
            if q[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                dest=base+i+2+(q[i+1]if q[i+1]<128 else q[i+1]-256)
                if inside(dest):refs.append((name,base+i,'rel',dest))
            if q[i]in idx and a<C.END and a+255>=C.ORIGIN:indexed.append((name,base+i,q[i],a))
    assert refs==[]
    assert indexed==[('feedback',0xd86e,0xbd,0xd9f0),('feedback',0xd87c,0xbd,0xd9f0),
        ('feedback',0xd981,0xbd,0xd9fb),('feedback',0xd987,0xbd,0xd9fa)]
    assert 0xd9f0+15<C.ORIGIN and 0xd9fb+2*5<C.ORIGIN
    assert raw[off(0xc1,0xa738):off(0xc1,0xa740)]==bytes.fromhex('a9d5205a014cd5a7')
    assert raw[off(0xc1,0xa75a):off(0xc1,0xa779)]==bytes.fromhex(
        'aac0b0d032ad6c01e98c48f012c972b025e000f00ae005f0068c6c014c38a7')
    # The only selected43 frame publisher clears busy before publishing0.
    assert raw[off(0xbf,0xb41b):off(0xbf,0xb431)]==bytes.fromhex('2031b49006eeff5f4c2bb4a9008dff5f68288d390160')
    assert raw[off(0xbf,0xb431):off(0xbf,0xb43d)]==bytes.fromhex('ad7107f010ad0260c902d009')
    assert raw[off(0xfe,0x82d9):off(0xfe,0x82e1)]==bytes.fromhex('a9ff8d3901205983')
    for bank in(119,120,125,127):
        assert raw[off(bank,0xfe15):off(bank,0xfe2c)]==Dmc.PREFIX
    assert raw[off(0xfe,0x85c2):off(0xfe,0x85cd)]==bytes.fromhex('a9c48da17d8d16514c09db')
    # Cookie bytes are native PRG data; RDA's declared224 pages exclude them.
    rda=[]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            for at in range(C.Snapshot.COOKIE_AT,C.Snapshot.COOKIE_AT+16):
                if raw[bo+i]&127==(at-16)//8192 and raw[ho+i]&31==((at-16)&8191)>>8:rda.append((kind,i))
    assert not rda
    return dict(passed=True,tight_lease=[2,C.ORIGIN,C.END],packet_near_relative_word_absolute_refs=refs,
        indexed_leads=indexed,indexed_source_bound_max=0xda05,
        native_fixed_aliases='FE23 DAF7 after unconditionalC=FD; FE85CA DB09 after unconditionalC=C4.',
        genuine_C1_call='A738 LDA D5 / A73A JSR015A / A73D JMPA7D5',
        preceding_Sonic_path='A75B highB0; normalize/pushnonzerooffset<114; A773 STY016C=B0; A776 JMPA738.',
        implied_fields='With realC1 ancestry, D5/targetB0B0/016D return follow unchanged SFC and no intervening transport writer. IRQ/NMI must restore transport.',
        normal_publication='GameLoop firstarmsFF. Sonic RdsMainGateEnd clears5FFF beforeSTA0139=0. BusyNMI skips normal decrement; ordinary audio AND1 cannot setbit0.',
        fixed_RDA_cookie_views=rda,
        limits='Declared Main/publicCo paths and source pointer ranges. No arbitrary corruptedstack/pointer proof, no artificial normal-ready fast admission, no claim every other publicAPI obeys a new mutex.')


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert C.inverse(image)==raw
    static=source_review(raw);models={};seeds=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus):
        for name in('SONIC','SUPER SONIC'):
            pair=[P.start(code,name)for code in(raw,image)]
            cpus=[N.NesMPU(memory=m,pc=0x5b00)for m in pair]
            assert normalized(pair[0],False)==normalized(pair[1],True)
            for m in pair:assert m[0x139]==0 and m[0x5fff]&1==0
            models[name]=cpus
            seeds.append(dict(name=name,NmiDisable=pair[0][0x139],busy=pair[0][0x5fff],
                original_markers=[pair[0][0x1f9],pair[0][0x1fa]],frame=pair[0][14]))
        public=normal_public(models);interrupts=normal_interrupts(models)
    paths=(__file__,C.__file__,C.Snapshot.__file__,C.Epoch.__file__,J.__file__,Shared.__file__,P.__file__,
        N.__file__,W.__file__,B.__file__,Residency.__file__,Dmc.__file__,
        'src/game.s','src/reset.s','src/rogue_dawn_audio_scheduler_hooks_v5.s',
        'tools/reference/sonic_shared_audio_1110.s','tools/reference/sonic_current_auth_epoch_1122.s',
        'tools/reference/sonic_sms_ring_adapter_1110.s','tools/reference/sonic_sms_ring_contact_1110.s',
        'tools/reference/sonic_drop_projection_1110.s')
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),source_CPU_only=True,
        source_review=static,normal_ready_seeds=seeds,normal_public=public,normal_fallback_NMI=interrupts,
        no_fast_worker_normal_NMI_inference=True,Mesen=False,ROM_copies=0,output_files=0,
        source_SHA256={Path(p).resolve().as_posix():H(Path(p).read_bytes())for p in paths})


if __name__=='__main__':
    import ctypes
    priority=ctypes.windll.kernel32.SetPriorityClass;priority.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
    assert priority(ctypes.c_void_p(-1),0x4000)
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print('SONIC_EPOCH_EXIT_REVIEW '+json.dumps(qualify(parent),separators=(',',':')),flush=True)
