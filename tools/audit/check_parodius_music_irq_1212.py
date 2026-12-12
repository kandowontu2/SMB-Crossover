"""Mounted native Parodius NMI/IRQ cuts; one aggregate, one snapshot at a time.

Use --preflight before the new composer is ready; then --case NAME (or all)
under the bounded runner, with --resume on this script's unfinished output.
All hardware DMC fetch timing remains a root-owned native-emulator gate.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import importlib
import json

import check_mario_native_music_1211 as Host
import check_kirby_joint_irq_1211 as IRQ

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/parodius-irq-1212/receipt.json'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
AUTHORITY=ROOT/'build/parodius-compact-music-1212/receipt.json'
T,N,W=Host.T,Host.N,Host.W
CPU=Host.CurrentCPU
C=None # Set/patch this module object to use another versioned composer.
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
STOP=(0x5b00,224)
CASES=('octopus-ground','twinbee-ground','pentarou-ground','water','underground',
       'castle','bonus','pause','resume','variant','gradius','release','s2-acquire','menu')


def preflight(raw):
    q=json.loads(AUTHORITY.read_bytes());assert q['passed'] and not q['qualification_pending']
    records=q['sample_closure']['all22_complete_source_descriptors'];ranges={}
    for row in records:
        rate,dac,address,length=row['source']
        assert rate in (12,13,14,15) and not rate&0xc0
        start=0xc000+64*((address+0xc4)&255);end=start+16*length+1
        assert [start,end]==row['existing_E43_CPU'] and 0xf140<=start<end<=0xf641
        data=raw[off(43,start):off(43,start)+end-start]
        assert H(data)==row['SHA256'],('Exact existing E43 sample bytes',row['source'])
        ranges[start,end]=dict(start=start,end=end,bytes=end-start,SHA256=H(data))
    code=raw[off(126,0x8000):off(126,0x8000)+68]
    assert H(code)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    views=(43,109,110,119,120,125,127)
    assert all(raw[off(bank,0xfffe):off(bank,0xfffe)+2]==bytes.fromhex('0080') for bank in views)
    peaks={str(n):q['paired_tracks'][str(n)]['component_peak_play_cycles'] for n in (82,86,90,94,114,106,122)}
    return dict(passed=True,input_SHA256=H(raw),DMC_configs=records,
        unique_ranges=sorted(ranges.values(),key=lambda r:r['start']),translated4012_delta=196,
        complete_sample_union=[0xf140,0xf641],sample_bytes=1281,all22_need_no_extra_DPCM=True,
        all_source_DMC_IRQ_and_loop_bits_clear=True,writer_starts_at_exclusive_sample_end=True,
        fixed_IRQ_SHA256=H(code),fixed_IRQ_CPU=[0x8000,0x8044],E_vectors=list(views),
        initial7_component_peaks=peaks,component_peaks_are_not_whole_NMI_bounds=True,
        physical_DMC_fetches_stalls_and_buffer_drain_not_modeled=True,
        authority_SHA256=H(AUTHORITY.read_bytes()))


def linear_heads(image,bank,start,end):
    heads=set();pc=start
    while pc<end:
        op,mode=CPU.disassemble[image[off(bank,pc)]]
        assert op not in ('???','BRK'),('Instruction span',bank,hex(pc),op)
        heads.add((bank|128,pc));pc+=T.SIZES[mode]
    assert pc==end,('Whole instruction span',bank,hex(pc),hex(end))
    return heads


def owned_heads(C,image,p):
    heads={(102|128,int(r['pc'])) for r in p['a']['instructions']}
    for r in p['pa']['instructions']:
        heads.add((int(r['bank'])|128,int(r['pc'])))
        assert not(r['op']in('STA','STX','STY') and r.get('operand')==0x5114)
    heads |= linear_heads(image,43,0xed0a,0xed26)
    heads |= linear_heads(image,43,0xf061,0xf06f)
    # Existing 23-byte raw18 resident dispatch, with source-owned operands.
    b=W.Symbols.bundle();vg=W.address(b,'VgAudioDispatch')
    assert (W.location(b,'VgAudioDispatch')-16)//8192==38
    heads |= linear_heads(image,38,vg,vg+23)
    for tag,pc in heads:
        # The native dispatch intentionally contains a BRK for unsupported
        # private modes. Valid mounted NMI paths must never execute it.
        assert CPU.disassemble[image[off(tag&127,pc)]][0]!='???',(tag,hex(pc))
    return heads


def full(m,watch=None,loan_contract=True):
    T.clear(m);N.put(m,NmiDisable=0)
    c=CPU(memory=m,pc=STOP[0]);c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,STOP[1]
    before=T.regs(c);smc=T.peek(m,0x15a,0x17b)
    borrowed=(3,4,0x45,*range(0xe0,0xf0));loan=None;loan_count=0
    pa=C.program()['pa']['symbols']if loan_contract else {}
    minimum=255;E=[]
    c.nmi()
    for _ in range(600000):
        if(c.pc,c.sp)==STOP:break
        assert m.rawtags[0]==0xfe,'Physical126 fixed IRQ remains resident'
        minimum=min(minimum,c.sp)
        point=T.point(c)
        if loan_contract and point==(0xab,pa['JPaCallBridge']):
            assert loan is None,'No nested Parodius bridge loan'
            loan=dict(zp=bytes(m[a]for a in borrowed),smc=T.peek(m,0x15a,0x17b),
                      live=T.peek(m,0x101+c.sp,0x200),sp=c.sp)
        if loan_contract and point==(0xab,pa['JPaCoreReturn']):
            assert loan is not None,'Core return has the dedicated bridge frame'
            actual=bytes(m[a]for a in borrowed)
            assert actual==loan['zp'],('Exact19 bridge loan',
                [(hex(i),a,b)for i,a,b in zip(borrowed,loan['zp'],actual)if a!=b])
            assert T.peek(m,0x15a,0x17b)==loan['smc'],'Bridge retains33 live SMC bytes'
            assert c.sp==loan['sp']-1 and T.peek(m,0x101+loan['sp'],0x200)==loan['live']
            loan=None;loan_count+=1
        op=list.__getitem__(m,c.pc)
        if op==0x8d:
            target=list.__getitem__(m,c.pc+1)|list.__getitem__(m,c.pc+2)<<8
            if target==0x5114:raise AssertionError('NMI wrote5114')
            if target==0x5117:
                old=m.rawtags[3];new=c.a
                if old!=new and 0xab in(old,new):
                    assert not(m[0x4015]&16),('E43 ownership changes only after DMC stop',T.point(c),old,new)
                E.append([T.point(c),old,new,m[0x4015]])
        if watch:watch(c)
        assert m[c.pc],('NMI BRK',T.point(c))
        c.step()
    else:raise AssertionError(('Mounted native Parodius NMI bound',T.point(c)))
    assert T.regs(c)==before,('NMI exact endpoint',before,T.regs(c))
    assert T.peek(m,0x15a,0x17b)==smc,('33 SMC bytes restored',
        [(hex(0x15a+i),a,b) for i,(a,b) in enumerate(zip(smc,T.peek(m,0x15a,0x17b))) if a!=b])
    assert loan is None,'No outstanding native19-byte bridge loan'
    assert not m.blocked
    c.pa_irq_summary=dict(cycles=c.processorCycles,minimum_SP=minimum,E_publications=E,
                          exact19_bridge_loans=loan_count)
    return c


def zero_page00_baseline(raw,image):
    rows=[]
    for label,code in (('delivered_native_NMI_baseline',raw),('candidate',image)):
        m=T.Q.P.start(code,'OCTOPUS');N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
        before=m[0];writes=[]
        def watch(c):
            op,mode=CPU.disassemble[list.__getitem__(c.memory,c.pc)]
            if op not in ('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or mode=='acc':return
            lo=list.__getitem__(c.memory,c.pc+1);address=None
            if mode in('zpg','zpx','zpy'):
                address=(lo+(c.x if mode=='zpx'else c.y if mode=='zpy'else 0))&255
            elif mode in('abs','abx','aby'):
                address=(lo+256*list.__getitem__(c.memory,c.pc+2)+(c.x if mode=='abx'else c.y if mode=='aby'else 0))&65535
            if address==0:
                writes.append(dict(point=T.point(c),op=op,old=c.memory[0],A=c.a,X=c.x,Y=c.y))
        full(m,watch,loan_contract=label=='candidate')
        rows.append(dict(image=label,before=before,after=m[0],writes=writes))
    return dict(passed=True,rows=rows,same_write_trace=rows[0]['writes']==rows[1]['writes'],
        same_final_value=rows[0]['after']==rows[1]['after'],
        note='Zero page00 is traced as ordinary NMI scratch, independently from all19 native borrowers and33 live SMC bytes. IRQ vectors still preserve every native byte including00.')


def prepare(image,name):
    hero='TWINBEE' if name=='twinbee-ground' else 'PENTAROU' if name=='pentarou-ground' else 'OCTOPUS'
    if name=='s2-acquire':
        m=T.Q.P.start(image,'SMB2 MARIO')
        N.put(m,SelectedCharacter=18,VvVariant=1,AreaMusicQueue=1,EventMusicQueue=0)
        return m,2
    if name=='menu':
        m=T.Q.P.start(image,'MARIO')
        N.put(m,CrossoverMenuState=8,SoundTestHero=30,SoundTestKind=0,SoundTestIndex=0,
              SoundTestPlaying=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0)
        N.invoke(m,'SoundTestInput')
        assert N.get(m,'SoundTestReserved')==18
        return m,2
    m=T.Q.P.start(image,hero)
    if name.endswith('-ground'):N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    elif name in ('water','underground','castle','bonus'):
        N.put(m,AreaMusicQueue={'water':2,'underground':4,'castle':8,'bonus':16}[name],EventMusicQueue=0)
    elif name=='pause':N.put(m,GamePauseStatus=1)
    elif name=='resume':
        N.put(m,GamePauseStatus=1);full(m);N.put(m,GamePauseStatus=0)
    elif name=='variant':N.put(m,VvVariant=2,AreaMusicQueue=0)
    elif name=='gradius':N.put(m,VvVariant=0,AreaMusicQueue=1,EventMusicQueue=0)
    elif name=='release':N.put(m,SelectedCharacter=0,VvVariant=0,AreaMusicQueue=1,EventMusicQueue=0)
    else:raise AssertionError(name)
    return m,1 if name in ('pause','release','gradius') else 4


def run_case(C,image,p,heads,name):
    m,frames=prepare(image,name)
    seen=set();counts=Counter();cycles=Counter();display=Counter();digest=sha256()
    costs=[];minimum=255;publications=[];regions=Counter();reference=None;loans=0
    for frame in range(frames):
        seed=N.fork(m);reference=full(m)
        costs.append(reference.pa_irq_summary['cycles'])
        loans+=reference.pa_irq_summary['exact19_bridge_loans']
        minimum=min(minimum,reference.pa_irq_summary['minimum_SP'])
        publications.extend(reference.pa_irq_summary['E_publications'])
        def watch(c):
            tag,pc=T.point(c)
            if(tag,pc) not in heads:return
            key=(tag,pc,c.sp,bool(c.p&4))
            if key in seen:return
            seen.add(key);regions[tag]+=1
            if c.p&4:
                before=T.regs(c);clock=c.processorCycles;c.irq()
                assert T.regs(c)==before and c.processorCycles==clock
                counts['masked_heads']+=1;return
            assert c.sp>=0x7f,('Insufficient IRQ stack above SMC',name,key)
            for pending in(0,128):
                cost,writes=IRQ.vector(c,pending,reference)
                assert cost==120,('Fixed physical IRQ cycles',cost)
                counts['IRQ_'+str(pending)]+=1;cycles[cost]+=1;display[tuple(writes)]+=1
                digest.update(json.dumps((key,pending,cost,writes),separators=(',',':')).encode())
        observed=full(seed,watch)
        assert T.regs(observed)==T.regs(reference)
        assert T.J.state(seed)==T.J.state(m),('Uninterrupted reference replay',name,frame)
    assert counts['IRQ_0'] and counts['IRQ_128'],('No genuine I-clear cuts',name,dict(counts))
    reached={str(tag):sorted({pc for t,pc,sp,i in seen if t==tag}) for tag in regions}
    return dict(passed=True,case=name,normal_NMI_frames=frames,unique_PC_SP_I=len(seen),counts=dict(counts),
        cut_digest=digest.hexdigest(),IRQ_cycle_histogram=dict(cycles),minimum_SP=minimum,
        logical_NMI_cycles=costs,max_logical_NMI_cycles=max(costs),logical_cycles_over_NTSC_budget=max(costs)>29780,
        own_regions=dict(regions),reached_heads=reached,E_publications=publications,
        exact19_bridge_loans=loans,
        display_patterns=[dict(writes=list(k),cases=v)for k,v in display.items()],
        exact_native_private_R0_SMC_borrowedZP_live_stack_maps_and_resumed_hardware=True,
        one_cut_snapshot_at_a_time=True,masked_heads_never_forced_I_clear=True,
        physical_DMA_DMC_stalls_not_included=True)


def main():
    global C
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preflight',action='store_true')
    ap.add_argument('--case',choices=('all',*CASES),default='all')
    args=ap.parse_args()
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(passed=False,source_only=True,Mesen=False,
        ROM_files=0,captures=0,cases={},preflight={})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    q['passed']=False;q.pop('failure',None)
    try:
        if args.preflight:
            q['preflight']=preflight(ROM.read_bytes());q['preflight_bindings']={
                str(Path(p).resolve()):H(Path(p).read_bytes()) for p in (__file__,IRQ.__file__,Host.__file__)}
            q['preflight_only']=True;save();print('PARODIUS_IRQ_PREFLIGHT_PASS',flush=True);return
        if C is None:C=importlib.import_module('compose_parodius_music_1212')
        raw=C.parent() if hasattr(C,'parent') else C.ROM.read_bytes()
        image=C.compose(raw);p=C.program();candidate=C.H(image)
        assert C.inverse(image)==raw
        assert q.get('candidate_SHA256',candidate)==candidate,'Do not combine differing candidate IRQ receipts'
        q['candidate_SHA256']=candidate;q['parent_SHA256']=C.H(raw)
        q['preflight']=preflight(image);q['preflight_only']=False
        q['fixed_IRQ']=IRQ.fixed(raw,image)
        heads=owned_heads(C,image,p);q['owned_instruction_points']=len(heads)
        paths=[__file__,C.__file__,C.Core.__file__,IRQ.__file__,Host.__file__]
        q['bindings']={str(Path(path).resolve()):H(Path(path).read_bytes()) for path in paths}
        save()
        with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(IRQ,'CPU',CPU):
            if 'zero_page00_native_baseline'not in q:
                q['zero_page00_native_baseline']=zero_page00_baseline(raw,image);save()
            for name in CASES if args.case=='all' else (args.case,):
                if name in q['cases']:continue
                q['cases'][name]=run_case(C,image,p,heads,name);save()
                print('PARODIUS_IRQ_CASE',name,json.dumps({k:q['cases'][name][k] for k in
                    ('counts','minimum_SP','max_logical_NMI_cycles')},separators=(',',':')),flush=True)
        assert all(H(Path(path).read_bytes())==digest for path,digest in q['bindings'].items())
        q['passed']=all(name in q['cases'] for name in CASES)
        q['verified_cases']=list(q['cases'])
        q['scope']='Actual mounted normal NMI instruction cuts for reported cases only, real fixed120-cycle IRQ with pending0/128, complete resumed state/hardware. Logical costs exclude DMA/DMC stalls; no native audio or asynchronous DMC-fetch qualification.'
    except BaseException as e:q['failure']=repr(e);raise
    finally:save()


if __name__=='__main__':main()
