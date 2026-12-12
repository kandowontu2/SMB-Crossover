"""Independent original-I lemma and actual joint NMI/scanline-IRQ cuts.

One aggregate and at most one cut snapshot in memory. Never forces I clear
inside a source call; masked heads are reported separately. No ROM or Mesen.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import traceback

import review_kirby_joint_host_1211 as Q
import check_shared_header_pair_1130 as Clone

C,T,ROOT=Q.C,Q.T,Q.ROOT
CPU=Q.CPU
OUT=ROOT/'build/kirby-joint-irq-1211/receipt.json'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
E_VIEWS=(43,109,110,119,120,125,127)
LOGS=('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log')
PORTS={0x2005,0x2006,0x5128,0x5204}


def original_I():
    V=C.Kirby;raw,plan=V.V1.source();heads=V.V1.closure(raw)
    intervals=((0x807d,0x8089),(0x81c7,0x81db),(0x81e7,0x81fb),(0x8207,0x821b),(0x8224,0x8238))
    assert sorted(r['pc']for r in heads.values()if r['op']=='PHP')==[a for a,z in intervals]
    assert sorted(r['pc']for r in heads.values()if r['op']=='PLP')==[z for a,z in intervals]
    assert not any(r['op']in('SEI','CLI','BRK','RTI','TSX','TXS')for r in heads.values())
    rows=[]
    for lo,hi in intervals:
        body=[r for pc,r in sorted(heads.items())if lo<pc<hi]
        assert all(r['op']not in('PHP','PLP','PHA','PLA','JSR','JMP','RTS')for r in body)
        assert not any(r['mode']in('inx','iny','ind')for r in body)
        for r in body:
            if r['mode']=='rel':
                target=r['pc']+2+(r['operand']if r['operand']<128 else r['operand']-256)
                assert lo<target<=hi
            elif r['mode']in('abs','abx','aby'):
                assert r['operand']>0x1ff or r['operand']+255<0x100
        rows.append(dict(PHP=lo,PLP=hi,instructions=[dict(PC=r['pc'],op=r['op'],mode=r['mode'],operand=r['operand'])for r in body]))
    # Every branch condition of the official6502 reads only C/Z/N/V. The
    # five PHP values are consumed solely by matching PLP, with no call,
    # stack indexing, indirect read, or stack-aliasing direct access between.
    fragments=0
    models=[V.V2.SourceStatus(raw,0),V.V2.SourceStatus(raw,0)]
    cpus=[V.NesMPU(memory=m)for m in models]
    for lo,hi in intervals:
        for flags in range(256):
            for x in range(10 if lo==0x807d else 4):
                for side,(m,c)in enumerate(zip(models,cpus)):
                    for a in range(0x800):list.__setitem__(m,a,(a*37+flags*11+x)&255)
                    m.events=[];c.pc,c.a,c.x,c.y,c.p,c.sp=lo,0x55,x,0x83,(flags&~4)|(side*4),0xfd
                    T.execute(c,(hi+1,0xfd),bound=100)
                a,z=cpus
                assert(a.a,a.x,a.y,a.p&0xcb,a.sp)==(z.a,z.x,z.y,z.p&0xcb,z.sp)
                assert (a.p^z.p)&0xcf==4
                assert models[0].events==models[1].events
                for a,b in((0,0x100),(0x200,0x800)):
                    assert list.__getitem__(models[0],slice(a,b))==list.__getitem__(models[1],slice(a,b))
                fragments+=1
    full=0;writes=0
    for physical in(0,16):
        for track in sorted(set(plan['tracks'].values())):
            models=[V.V2.SourceStatus(raw,physical),V.V2.SourceStatus(raw,physical)]
            cpus=[V.NesMPU(memory=m)for m in models]
            for tick in range(65):
                for side,(m,c)in enumerate(zip(models,cpus)):
                    c.pc=0xffef if not tick else 0xff28;c.a=track-1 if not tick else 0
                    c.x=c.y=0;c.p=0x20|(side*4);c.sp=0xff;c.stPushWord(0x7eff);m.events=[]
                    T.execute(c,(0x7f00,0xff),bound=100000)
                a,z=cpus
                assert(a.a,a.x,a.y,a.p&0xcb,a.sp)==(z.a,z.x,z.y,z.p&0xcb,z.sp)
                assert (a.p^z.p)&0xcf==4
                assert models[0].events==models[1].events and models[0].maps==models[1].maps
                for lo,hi in((0,0x100),(0x200,0x800)):
                    assert list.__getitem__(models[0],slice(lo,hi))==list.__getitem__(models[1],slice(lo,hi))
                full+=1;writes+=len(models[0].events)
    return dict(passed=True,source_NSF_SHA256=C.H(raw),source_heads=len(heads),PHP_PLP_intervals=rows,
        fragment_pairs=fragments,fragment_all256P=True,full_original_call_pairs=full,ordered_APU_stores=writes,
        tracks=12,status_inputs=[0,16],input_P=[0x20,0x24],return_I_only_difference=True,
        branch_or_memory_control_never_reads_I=True,no_original_SEI_CLI_RTI_or_stack_indexing=True,
        physical_flag_projection='Paired I differs exactlybit04; C/Z/D/V/N all exact, virtual B/U excluded.',
        scope='Complete source CFG PHP consumption plus bounded original API prefixes; no IRQ injection or forced-unmask claim.')


def fixed(raw,image):
    code=raw[C.off(126,0x8000):C.off(126,0x8000)+68]
    assert C.H(code)==IRQ_SHA and image[C.off(126,0x8000):C.off(126,0x8000)+68]==code
    listing=C.Old.Current.Music.listing(code,0x8000)
    assert not any(r['op']in('JMP','JSR','BRK','PHP','PLP','TSX','TXS','LDY','TAY','INY','DEY')or r['mode']=='rel'for r in listing)
    operands={r['operand']for r in listing if r['mode']not in('imp','acc','imm')}
    assert operands=={0x5204,0x138,0x137,0x2006,0x5128,0x2005,3}
    vectors=[]
    for bank in E_VIEWS:
        assert image[C.off(bank,0xfffe):C.off(bank,0xfffe)+2]==bytes.fromhex('0080')
        vectors.append(dict(E_bank=bank,vector='0080'))
    return dict(passed=True,fixed_bank=126,CPU=[0x8000,0x8044],SHA256=IRQ_SHA,E_vectors=vectors,
        no_PRG_map_owner_history_borrowed_ZP_or_SMC_access=True,reads_only_R0_scroll_and_status=True)


def dispatch_inputs(image):
    p=C.program();s=p['symbols'];m=T.FlatBus(image)
    list.__setitem__(m,slice(0xc000,0xe000),image[C.off(108,0xc000):C.off(108,0xc000)+8192])
    c=T.Strict.Strict(memory=m);count=0
    targets=('KCallInit','KCallPlay','JSmb3Start','JSmb3Tick')
    for mode,target in enumerate(targets):
        for flags in range(256):
            for param in(0,1,12,255):
                m[s['JMode']]=mode;m[s['JParam']]=param
                c.pc,c.sp,c.a,c.x,c.y,c.p=s['JDispatch'],224,0xad,37,91,flags
                c.stPushWord(0x5aff);live=T.peek(m,0x1df,0x200);m.writes.clear()
                T.execute(c,(s[target],222),bound=100)
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(param,0,0,flags&4,222),('Actual dispatch source inputP',mode,flags,param,c.p)
                assert T.peek(m,0x1df,0x200)==live
                assert all(0x17b<=a<=0x1de for a,v in m.writes),('Only introduced dead stack writes',m.writes)
                count+=1
    return dict(passed=True,cases=count,all256_outer_P=True,four_actual_modes=True,parameter_values=[0,1,12,255],
        input_AXY_exact=True,source_input_physical_P='outerI only; source canonical other physical flags zero',
        caller_live_return_stack_exact=True,hardware_and_nonstack_RAM_untouched=True)


def clone(c):
    d=Clone.clone(c);d.__class__=CPU
    for name in LOGS:setattr(d.memory,name,list(getattr(c.memory,name)))
    return d


def full(m,watch=None):
    T.clear(m);T.N.put(m,NmiDisable=0)
    c=CPU(memory=m,pc=0x5b00);c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
    before=T.regs(c);smc=T.peek(m,0x15a,0x17b);zp=T.peek(m,0xde,0xec);c.nmi()
    T.execute(c,(0x5b00,224),watch=watch,bound=500000)
    assert T.regs(c)==before and T.peek(m,0x15a,0x17b)==smc and T.peek(m,0xde,0xec)==zp
    assert not m.blocked
    return c


def vector(cut,pending,reference):
    c=clone(cut);m=c.memory;assert not c.p&4 and c.sp>=0x7f
    list.__setitem__(m,0x5204,pending)
    regs=T.regs(c);before=T.peek(m,0,0x8000);private=tuple(map(bytes,m.ram));maps=tuple(m.rawtags)
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x140,0x17b);vram=bytes(m.vram)
    scroll=list.__getitem__(m,0x137);vertical=list.__getitem__(m,0x138)&1
    expected=[(0x2006,vertical<<2),(0x5128,0),(0x2005,32),(0x2005,scroll),(0x2006,128|(scroll>>3))]
    lengths={n:len(getattr(m,n))for n in LOGS};clock=c.processorCycles
    c.irq();T.execute(c,(regs[5],regs[4]),bound=1000)
    assert T.regs(c)==regs and T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x140,0x17b)==smc
    assert tuple(map(bytes,m.ram))==private and tuple(m.rawtags)==maps and bytes(m.vram)==vram
    delta={n:list(getattr(m,n)[lengths[n]:])for n in LOGS}
    assert delta['joint_io_writes']==expected,('Exact IRQ display writes',delta['joint_io_writes'],expected)
    assert not delta['ram_writes'] and not delta['joint_reads'] and not delta['joint_oam_dma']
    after=T.peek(m,0,0x8000)
    assert all(a in PORTS or 0x17b<=a<0x101+regs[4]for a,(x,y)in enumerate(zip(before,after))if x!=y)
    cycles=c.processorCycles-clock
    for n in LOGS:del getattr(m,n)[lengths[n]:]
    T.execute(c,(0x5b00,224),bound=500000);ref=reference.memory
    assert T.regs(c)==T.regs(reference)and m.rawtags==ref.rawtags and m.banks==ref.banks
    assert tuple(map(bytes,m.ram))==tuple(map(bytes,ref.ram))and bytes(m.vram)==bytes(ref.vram)
    for n in LOGS:assert getattr(m,n)==getattr(ref,n),('Resumed complete NMI I/O',n)
    after=T.peek(m,0,0x8000);expected_RAM=T.peek(ref,0,0x8000)
    differences=[a for a,(x,y)in enumerate(zip(after,expected_RAM))if x!=y and not 0x17b<=a<0x1e1]
    assert set(differences)<=PORTS,('Resumed native/audio RAM',differences)
    assert T.peek(m,0x1e1,0x200)==T.peek(ref,0x1e1,0x200)and not m.blocked
    return cycles,expected


def cuts(image,name,paused=False):
    p=C.program();heads={}
    for tag,section in((0xec,'c'),(0xe6,'a'),(0xed,'e'),(0xee,'e'),(0xed,'ed'),(0xee,'ed'),(0xa6,'gate')):
        heads.setdefault(tag,set()).update(r['pc']for r in p[section]['instructions'])
    for tag in(0xed,0xee):heads[tag].update((0xf061,0xf063,0xf066,0xf069,0xf06c))
    m=T.Q.P.start(image,name)
    T.N.put(m,GamePauseStatus=1 if paused else 0)
    if not paused:T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    seen=set();counts=Counter();cycles=Counter();minimum=255;digest=sha256();display=Counter();reference=None
    def watch(c):
        nonlocal minimum
        tag,pc=T.point(c)
        if pc not in heads.get(tag,()):return
        key=(tag,pc,c.sp,bool(c.p&4))
        if key in seen:return
        seen.add(key);minimum=min(minimum,c.sp)
        if c.p&4:
            # This is faithful mask evidence, never an unmasked vector pass.
            before=T.regs(c);clock=c.processorCycles;c.irq()
            assert T.regs(c)==before and c.processorCycles==clock
            counts['masked_heads']+=1;return
        for pending in(0,128):
            cost,writes=vector(c,pending,reference);counts['IRQ_'+str(pending)]+=1;cycles[cost]+=1
            display[tuple(writes)]+=1;digest.update(json.dumps((key,pending,cost,writes),separators=(',',':')).encode())
    frames=1 if paused else 16
    for _ in range(frames):
        seed=T.N.fork(m);reference=full(m);full(seed,watch)
    assert counts['IRQ_0']and counts['IRQ_128']
    reached={tag:sorted({pc for t,pc,sp,i in seen if t==tag})for tag in heads if any(t==tag for t,pc,sp,i in seen)}
    return dict(passed=True,name=name,paused=paused,normal_NMI_frames=frames,unique_heads_SP_I=len(seen),counts=dict(counts),
        IRQ_cycle_histogram=dict(cycles),minimum_SP=minimum,cut_digest=digest.hexdigest(),
        reached_heads=reached,display_patterns=[dict(writes=list(pattern),cases=n)for pattern,n in display.items()],
        legal_ground_cue_includes_original_init=not paused,E_scheduler_patch_heads_included=True,
        exact_native_audio_SMC_borrowed14ZP_live_stack_private_maps_and_resumed_IO=True,
        one_cut_snapshot_at_a_time=True,masked_heads_not_called_unmasked_pass=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('I','all','KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER'),default='all')
    ap.add_argument('--rebind',action='store_true',help='Retain old partial candidate only as compact diagnostic evidence.')
    ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    q=json.loads(args.output.read_bytes())if args.output.exists()else dict(source_only=True,ROM_files=0,Mesen=False,stages={})
    q['passed']=False;q.pop('failure',None)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    paths=[__file__,Q.__file__,C.Kirby.V1.__file__,C.Kirby.V2.__file__]
    if args.stage!='I':
        paths += [C.__file__,C.Relax.__file__,C.Kirby.__file__,C.Smb3.__file__,Clone.__file__,T.__file__,Q.Chip.__file__]
        if hasattr(C.Relax,'V1'):paths.append(C.Relax.V1.__file__)
    bindings={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in paths}
    q['bindings']=bindings
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        if args.stage in('I','all')or'I'not in q['stages']:
            q['stages']['I']=original_I();save();print('JOINT_SOURCE_I_PASS '+json.dumps({k:q['stages']['I'][k]for k in('fragment_pairs','full_original_call_pairs','ordered_APU_stores')}),flush=True)
        if args.stage!='I':
            raw=C.parent();image=C.compose(raw);digest=C.H(image)
            assert digest!='0696f50b709a3917c04623d9b53c28db6aa387b1aeab6c0ba0e96b45e940d2f7','Forced-I diagnostic image is excluded'
            if q.get('candidate_SHA256',digest)!=digest:
                assert args.rebind,'Do not mix candidate cut sweeps'
                old=q['candidate_SHA256']
                q.setdefault('superseded_diagnostic_candidates',[]).append(dict(candidate_SHA256=old,qualified=False,
                    reason='Superseded timing transform; terminal source binding changed.',
                    stages={name:{key:row[key]for key in('passed','counts','minimum_SP','IRQ_cycle_histogram')if key in row}
                            for name,row in q['stages'].items()if name not in('I','fixed','dispatch')}))
                q['stages']={name:row for name,row in q['stages'].items()if name=='I'}
            q['candidate_SHA256']=digest;q['stages']['fixed']=fixed(raw,image)
            q['stages']['dispatch']=dispatch_inputs(image);save()
            with Q.context():
                for name in ('KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER')if args.stage=='all'else(args.stage,):
                    for paused in(False,True):
                        key=name+('_paused'if paused else'_normal');q['stages'][key]=cuts(image,name,paused);save()
                        print('JOINT_IRQ_SEED '+json.dumps({k:q['stages'][key][k]for k in('name','paused','unique_heads_SP_I','counts','minimum_SP')}),flush=True)
        for name,digest in bindings.items():assert C.H((ROOT/name).read_bytes())==digest,('Source changed during IRQ review',name)
        q['passed']=True
        q['complete']=set(q['stages'])=={'I','fixed','dispatch'}|{name+phase for name in('KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER')for phase in('_normal','_paused')}
        q['writer_stopped']=q['complete']
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('JOINT_IRQ_RECEIPT '+C.H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
