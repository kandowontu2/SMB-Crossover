"""Source-only realOptions29Brow+cursor qualification; no emulator/ROM output."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import qualify_options_changed_row_1225 as Base
import plan_options_changed_row_cursor_1225 as C
import compose_bgm_avatar_fix_1225 as BGM
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='Options_changed_row_cursor_actual_qualification_1225'
H=lambda b:sha256(b).hexdigest()
Prior=Base.Prior


def handoffs(raw,image):
    old,new=Prior.UnitBus(raw,66),Prior.UnitBus(image,66);cases=0;partial_count=nav_count=0
    for focus in range(4):
        for outlines in(0,1):
            for behavior in(0,1):
                for pad in range(256):
                    for flags in(0x20,0x21,0x64,0xff):
                        fields={0x7308:pad,0x7eb9:focus,0x7eb8:outlines,0x7fe1:behavior}
                        a,left=Prior.until_call(old,0xa6ea,fields,flags,{0x15a,0x5b00})
                        b,right=Prior.until_call(new,0xa6ea,fields,flags,{0x15a,0x5b00})
                        assert left['regs']==right['regs'],('HandoffAXYP',focus,pad,flags,left['regs'],right['regs'])
                        nav=not pad&64 and bool(pad&12)
                        part=not pad&64 and not pad&12 and bool(pad&0xb3)and focus<2
                        x,y=dict(left['writes']),dict(right['writes'])
                        if nav or part:
                            assert a.pc==b.pc==0x15a
                            assert old[0x16c]==(0x28 if nav else 0)and new[0x16c]==(0x2b if nav else 1 if focus==0 else 0x15)
                            assert old[0x16a]==new[0x16a]==old[0x104]==new[0x104]==1
                            assert old[0x16d]==new[0x16d]==0xbc
                            x.pop(0x16c);y.pop(0x16c)
                            if part:assert a.p&1;partial_count+=1
                            if nav:nav_count+=1
                        assert x==y,('Handoffwrites',focus,pad,flags,x,y);cases+=1
    smc=raw[8208:8241]
    assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    forbidden={'ADC','SBC','CMP','CPX','CPY','ASL','LSR','ROL','ROR','CLC','SEC','PLP','RTI'}
    assert all(r['op']not in forbidden for r in C.Prior.Asm.instructions(smc,0x15a))
    return dict(passed=True,cases=cases,all256_inputs=True,normal_bool_pairs=4,focus_domain=[0,1,2,3],
        partial_calls=partial_count,navigation_calls=nav_count,exact_AXYP_SP_SFX_SafecallA=True,
        changed_only_declared_target_lows=True,partial_callee_incoming_C=1,SMC33_SHA256=H(smc),
        carry_transport='AllnativeRAMFarCallinstructionsbefore/aftercallee preserveC. BC92linepreservesC; partialBC34cursordraw/BC7DadvancepreservesC. FullBC00CLCfinishesoriginalfullcursorCPY4C1.')


def actual(raw,image,save):
    c,seed=Prior.Title.seed(raw);s=Base.Runner(c,'seed');s.idle()
    def frame(r,pad):
        n=r.nmi(pad);v=r.main();r.idle();return n,v
    for _ in range(100):
        if(s.m[0x771],s.m[0x773],s.m[0x7307],s.m[0x775])==(0,3,0,0):break
        frame(s,0)
    else:raise AssertionError('Naturaltitleready')
    for pad in(4,0,16,0):frame(s,pad)
    for _ in range(32):
        if s.m[0x7307]==4 and s.m[0x775]==0 and s.m[0x4ae]==0:break
        frame(s,0)
    assert s.m[0x7307]==4 and s.m[0x7eb9]==0
    a,b=Base.fork(s.c,raw,'4D9'),Base.fork(s.c,image,'row29');rows=[];irqrows=[]
    actions=(128,1,2,32,16,4,128,1,2,32,16,8,128,4,4,4,8)
    for index,pad in enumerate(actions):
        Prior.same_public(a,b);assert a.m[0x7307]==b.m[0x7307]==4
        focus=a.m[0x7eb9];nav=bool(pad&12);partial=not nav and bool(pad&0xb3)and focus<2
        out=[];before=bytes(a.m.vram)
        for r in(a,b):
            r.idle();r.nmi(pad);v=r.main('X'if nav or partial else False)
            data,commands=Prior.queue(r.m);out.append(dict(public=v,packet=data,commands=commands))
        x,y=out;rx,ry=x['public']['regs'],y['public']['regs']
        assert all(rx[i]==ry[i]for i in(0,2,3,4,5)),('MainABI',index,rx,ry)
        if rx[1]!=ry[1]:assert all(r.proof and r.proof.active for r in(a,b))
        assert [[(v['argument'],v['tag'],v['P'])for v in z['public']['calls']]for z in out][0]==[[(v['argument'],v['tag'],v['P'])for v in z['public']['calls']]for z in out][1]
        if partial:
            assert len(x['packet'])==71 and len(y['packet'])==30
            assert y['commands']==[x['commands'][focus],x['commands'][-1]]
            expected=[]
            for commands in(x['commands'],y['commands']):
                v=bytearray(before)
                for addr,data in commands:v[addr:addr+len(data)]=data
                expected.append(bytes(v))
            assert expected[0]==expected[1]
        else:assert x['packet']==y['packet']
        delta=a.note_differences(b,f'Main{index}');b.note_differences(a,f'Main{index}')
        if partial and not a.c.p&4:
            pair=[Base.IRQ(a),Base.IRQ(b)];assert pair[0]['IO']==pair[1]['IO']and pair[0]['PPU_state']==pair[1]['PPU_state'];irqrows.append(pair)
        nmis=[]
        for r in(a,b):r.idle();nmis.append(r.nmi(0))
        if partial:assert nmis[1]['data']==[(addr+j,v)for addr,data in y['commands']for j,v in enumerate(data)]
        else:assert nmis[0]['data']==nmis[1]['data']
        Prior.same_public(a,b);a.note_differences(b,f'NMI{index}');b.note_differences(a,f'NMI{index}')
        for r in(a,b):r.main();r.idle()
        Prior.same_public(a,b)
        rows.append(dict(index=index,pad=pad,focus=focus,partial=partial,queue_bytes=[len(x['packet'])-1,len(y['packet'])-1],
            Main_return=[rx,ry],native_deltas=delta,source_NMI_cycles=[n['cycles']for n in nmis],
            render_enable_cycles=[[m['after_entry']for m in n['mask']if m['value']&24]for n in nmis],full_PPU_tuple_OAM_CHR_all8WRAM_maps_exact=True))
        save(dict(seed=seed,rows=rows,IRQ=irqrows));print('OPTIONS_ROW29',index,pad,focus,rows[-1]['queue_bytes'],flush=True)
    # RealB/backandreentrymakesallchangednativebuffersandscratchconverge.
    for r in(a,b):frame(r,64);frame(r,0)
    for _ in range(100):
        if all((r.m[0x771],r.m[0x773],r.m[0x7307],r.m[0x775])==(0,3,0,0)for r in(a,b)):break
        for r in(a,b):frame(r,0)
    else:raise AssertionError('TitleafterOptionsB')
    for pad in(4,0,16,0):
        for r in(a,b):frame(r,pad)
    for _ in range(32):
        if all(r.m[0x7307]==4 and r.m[0x775]==0 and r.m[0x4ae]==0 for r in(a,b)):break
        for r in(a,b):frame(r,0)
    for _ in range(2):
        for r in(a,b):frame(r,0)
    Prior.same_public(a,b);assert Prior.native(a.m)==Prior.native(b.m)
    assert all(not r.pending and not(r.proof and r.proof.active)for r in(a,b))
    return dict(passed=True,actual_Reset=seed,rows=rows,IRQ=irqrows,native_field_repairs=0,complete_final_native_convergence=True,
        actual_B_title_reentry=True,register_first_overwrites={r.label:r.origins for r in(a,b)},scratch_first_overwrites={r.label:r.retirements for r in(a,b)},
        scope='ObservednormalOptionsserialactionsandrealB/title/reentry, sameCPU/stack; genuineIdleNMIandconservativeI0IRQforks. Sourcecyclesexclude514DMAandperiodicDMC/raster, nativevisibility/cadencepending.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    installed=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    raw=installed if H(installed)==C.PARENT else BGM.inverse(installed)
    assert H(raw)==C.PARENT
    spans=C.local_records(raw);image=C.apply(raw,spans);assert C.inverse(image)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),
        component_source_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(raw),installed_input_SHA256=H(installed),
        candidate_SHA256=H(image),exact_inverse=True,code_budget=[47,64,34],observations={},
        rejected25B=dict(candidate_SHA256=Base.CHILD,reason='NormalNMIppu_addr2164vs217B; noPPUprojectionaccepted'),
        joined_F149_preimages_match=False)
    q['source_bindings']={str(Path(m.__file__).relative_to(ROOT)).replace('\\','/'):H(Path(m.__file__).read_bytes())for m in(C,C.Prior,C.Prior.Asm,Base,Prior,Prior.Origin,Prior.Title,BGM)}
    q['all_input_handoffs']=handoffs(raw,image)
    if installed!=raw:
        joined=C.apply(installed,C.local_records(installed));assert C.inverse(joined)==installed
        q['joined_F149_preimages_match']=True;q['joined_F149_candidate_SHA256']=H(joined)
    def save(v):
        q['observations']=v
        with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    try:q['observations']=actual(raw,image,save);q['passed']=True
    except BaseException as e:q['failure']=repr(e);q['traceback']=traceback.format_exc();raise
    finally:
        with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('OPTIONS_ROW29_SOURCE_PASS',q['candidate_SHA256'],flush=True)


if __name__=='__main__':main()
