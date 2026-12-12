"""Exact post-Parodius physical free-slot ledger; one numeric receipt only.

No ROM writer, mounted player, emulator, source game import, or retirement is
performed. Aliases describe the same physical bytes, not independent capacity.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import traceback

import compose_parodius_area_1212 as C
import check_parodius_retire_1212 as Retire
from verify_native_relocation import NesMPU

ROOT,H,off,Core=C.ROOT,C.H,C.off,C.Core
PIN='ae2ea6efc0c16b97369514181617d1831032936bd464e181a990200eb319687f'
OUT=ROOT/'build/pit-space-1212/receipt.json'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
VIEWS=(43,109,110,119,120,125,127)
TARGETS=((46,0xc225,0xc300),(46,0xd500,0xe000))


def merge(rows):
    out=[]
    for a,z in sorted(rows):
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(z,out[-1][1]))
        else:out.append((a,z))
    return out


def subtract(rows,cuts):
    for lo,hi in cuts:
        out=[]
        for a,z in rows:
            if hi<=a or z<=lo:out.append((a,z));continue
            if a<lo:out.append((a,lo))
            if hi<z:out.append((hi,z))
        rows=out
    return rows


def intersects(a,z,b,y):return max(a,b)<min(z,y)


def slot(raw,a,z):
    bank=(a-16)//8192;inside=(a-16)&8191;n=z-a
    assert 0<n<=8192-inside
    return dict(bank=bank,file=[a,z],bytes=n,SHA256=H(raw[a:z]),
        aliases={name:[base+inside,base+inside+n]for name,base in
                 (('lower',0x8000),('A',0xa000),('C',0xc000),('E',0xe000))})


def geometry(raw,parent):
    q=Core.authority();s=q['storage']
    chunks=[tuple(r['file_half_open'])for r in s['authenticated_existing_free']]
    chunks += [tuple(r['file'])for r in s['installed_streams']]
    chunks.append((off(43,0xf641),off(43,0xfe11)))
    pool=merge(chunks)
    occupied=[(off(r['bank'],r['PC']),off(r['bank'],r['PC'])+len(r['data']))
              for r in Core.program()['fragments']]
    free=subtract(pool,occupied)
    # Split only at physical8KB boundaries. The two CPU views never add bytes.
    pieces=[]
    for a,z in free:
        while a<z:
            end=min(z,16+8192*((a-16)//8192+1));pieces.append((a,end));a=end
    assert sum(z-a for a,z in pieces)==5101
    authority=Core.Native.Areas.Classes.Joint.authority()
    records=authority['packing']['placements']
    for a,z in pieces:
        bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
        expected=Core.preimage(bank,pc,z-a)
        assert parent[a:z]==expected and raw[a:z]==expected,('Exact free preimage',bank,pc,z-a)
        assert all(not intersects(a,z,*r['new_span'])for r in records)
        assert all(not intersects(a,z,*extent)for extent in occupied)
    # Descriptor roots themselves are retained, rather than inferred from padding.
    table=raw[off(38,0xc0fc):off(38,0xc1c2)]
    for r in records:
        a,z=r['new_span'];i=r['id']
        assert raw[a:z]==parent[a:z]and H(raw[a:z])==r['SHA256']
        assert (table[i],table[66+i]|table[132+i]<<8)==tuple(r['new_root'])
    assert len(records)==54 and len(pieces)==24
    return pieces,dict(passed=True,authenticated_pool_bytes=sum(z-a for a,z in pool),
        actual_core_bytes=4658,score_fragments=len(q['component']['data_placements']),
        score_bytes=sum(r['file'][1]-r['file'][0]for r in q['component']['data_placements']),
        E43_writer_and_bridge_bytes=141,free_bytes=5101,free_spans=[slot(raw,a,z)for a,z in pieces],
        largest_contiguous_bytes=max(z-a for a,z in pieces),retained_records=54,
        exact_current_preimage_and_all66_descriptor_roots=True,
        source_authority_SHA256=Core.AUTHORITY_SHA,
        formula_reserved5028_plus214_core_slack_minus141_writer=5101)


class IRQBus(list):
    def __init__(self,raw,pending):
        super().__init__([(at*37+11)&255 for at in range(65536)])
        self.raw=raw;self.tags=[0xfe,0xe6,0xae,0xab];self.reads=[];self.writes=[]
        list.__setitem__(self,0x5204,pending)
    def __getitem__(self,at):
        if isinstance(at,int):
            self.reads.append(at)
            if at>=0x8000:return self.raw[off(self.tags[(at-0x8000)//8192]&127,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        self.writes.append((at,value&255));return list.__setitem__(self,at,value&255)


def irq(raw):
    blob=raw[off(126,0x8000):off(126,0x8044)]
    assert H(blob)==IRQ_SHA
    assert all(raw[off(b,0xfffe):off(b,0xfffe)+2]==b'\x00\x80'for b in VIEWS)
    modes={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'abs':3,'abx':3,'aby':3,'ind':3,'inx':2,'iny':2,'rel':2}
    pc=0;operands=set();listing=[]
    while pc<len(blob):
        op,mode=NesMPU.disassemble[blob[pc]];n=modes[mode]
        assert op not in('JMP','JSR','BRK','PHP','PLP','TSX','TXS','LDY','TAY','INY','DEY')and mode!='rel'
        value=blob[pc+1]if n==2 else blob[pc+1]|blob[pc+2]<<8 if n==3 else None
        if mode not in('imp','acc','imm'):operands.add(value)
        listing.append((0x8000+pc,op,mode,value));pc+=n
    assert operands=={0x5204,0x138,0x137,0x2006,0x5128,0x2005,3}
    cases=0;costs=Counter();fetches=set()
    # Return PCs cover both proposed C46 spans and the unchanged A102/E43
    # ingress. Execution is only the actual physical IRQ; no new player exists.
    for entry in(0xc225,0xd500,0xbe60,0xf6b5):
        for sp in(0x7f,0xb3,0xfd):
            for pending in(0,128):
                m=IRQBus(raw,pending);c=NesMPU(memory=m,pc=entry)
                # py65 canonicalizes the virtual B/U bits on RTI. Use the
                # same canonical input as the existing native IRQ helpers.
                c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,sp
                before=(c.a,c.x,c.y,c.p,c.sp,c.pc);saved=bytes(list.__getitem__(m,slice(0,0x8000)))
                live=bytes(list.__getitem__(m,slice(0x101+sp,0x200)));clock=c.processorCycles
                c.irq()
                for _ in range(100):
                    if(c.pc,c.sp)==(entry,sp):break
                    assert 0x8000<=c.pc<0x8044;fetches.add(c.pc);c.step()
                else:raise AssertionError('IRQ bound')
                assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==before,('IRQ endpoint',before,(c.a,c.x,c.y,c.p,c.sp,c.pc))
                assert bytes(list.__getitem__(m,slice(0x101+sp,0x200)))==live
                assert m.tags==[0xfe,0xe6,0xae,0xab]
                assert all(at in(0x137,0x2005,0x2006,0x5128)or 0x17b<=at<0x101+sp for at,v in m.writes)
                assert all(a==b or at in(0x2005,0x2006,0x5128)or 0x17b<=at<0x101+sp
                    for at,(a,b)in enumerate(zip(saved,list.__getitem__(m,slice(0,0x8000)))))
                assert not any(0xa000<=at<0xe000 for at in m.reads)
                assert not any(0x5114<=at<=0x5117 for at,v in m.writes)
                scroll=saved[0x137];vertical=saved[0x138]&1
                assert [(at,v)for at,v in m.writes if at in(0x2005,0x2006,0x5128)]==[
                    (0x2006,vertical<<2),(0x5128,0),(0x2005,32),(0x2005,scroll),(0x2006,128|(scroll>>3))]
                costs[c.processorCycles-clock]+=1;cases+=1
    assert costs=={120:24}and fetches=={r[0]for r in listing}
    return dict(passed=True,cases=cases,logical_cycles=dict(costs),fixed_bank=126,
        fixed_IRQ_CPU=[0x8000,0x8044],fixed_IRQ_SHA256=IRQ_SHA,E_vector_banks=list(VIEWS),
        mapping_tags=[254,230,174,171],no_A_or_C_fetch_or_data_read=True,
        no_PRG_mapper_write=True,all_ZP_SMC_private_RAM_live_stack_and_regs_exact=True,
        minimum_cut_SP=127,hardware_pushes_plus_handler_stack_bytes=5,
        note='Actual fixed IRQ only. A forthcoming player still needs instruction-cut ABI testing and native timing; no physical DMC stall model.')


def retired(raw):
    old=Retire.Old.V3.program();rows=[]
    for bank,pc,blob,role in(
        (42,0xbcb9,old['universal']['images']['OM24_UNIVERSAL_AUDIO'],'old universal and pre-envelope'),
        (103,0xb812,old['helpers']['images']['OM24_PRE'],'old Parodius pre'),
        (51,0xb400,old['helpers']['images']['OM24_STATUS'],'old shared status'),
        (51,0xb4d0,old['helpers']['images']['OM24_RESETS'],'old shared resets')):
        a=off(bank,pc);assert raw[a:a+len(blob)]==blob
        rows.append(dict(slot(raw,a,a+len(blob)),role=role,immediately_allocatable=False))
    assert [r['bytes']for r in rows]==[193,326,204,124]
    # Retire proofs deliberately leave these controls literal. A guard range
    # BCB9..BD8F is not an exact source extent: live record60 begins BD7A.
    proof=json.loads((ROOT/'docs/qa/parodius-retire-1212.json').read_bytes())
    life=json.loads((ROOT/'docs/qa/parodius-retire-lifecycle-1212.json').read_bytes())
    assert proof['passed']and life['passed']and proof['candidate_SHA256']==life['candidate_SHA256']==PIN
    return dict(conditional_helpers=rows,conditional_source_bytes=847,additional_free_granted=0,
        record60_starts_at_A42_BD7A=True,three_old_entry_roots_redirected=True,
        proof_kept_shared_reset_and_UI_literals=True,
        reason='Old entry roots were redirected and sampled lifecycle has no helper entry; complete retained-caller read/fetch closure is not established here.')


def pit_records(raw):
    authority=Core.Native.Areas.Classes.Joint.authority()
    places={r['id']:r for r in authority['packing']['placements']};rows=[]
    for r in authority['records']:
        if not any(u['family']==6 for u in r['uses']):continue
        p=places[r['id']];a,z=p['new_span'];assert H(raw[a:z])==p['SHA256']
        rows.append(dict(id=r['id'],bytes=z-a,root=p['new_root'],file=[a,z],SHA256=p['SHA256'],
            registered_families=r['owners'],uses=r['uses'],immediately_retirable=False))
    assert [r['id']for r in rows]==[0,38,48,49]
    assert all(any(u['family']!=6 for u in r['uses'])for r in rows)
    return dict(rows=rows,bytes=sum(r['bytes']for r in rows),Pit_only_registered_records=0,
        retirement_granted_bytes=0,reason='All four Pit records still have non-Pit family7/12 selectors, including event fallbacks. A future replacement must prove all effective roots retired, not only Pit areas.')


def main():
    result=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,Git=False,Downloads_writes=0)
    try:
        raw=C.ROM.read_bytes();assert H(raw)==PIN
        parent=C.inverse(raw);assert H(parent)==C.PARENT and C.compose(parent)==raw
        result.update(input_SHA256=PIN,parent_SHA256=H(parent))
        free,ledger=geometry(raw,parent);result['ledger']=ledger
        chosen=[]
        for bank,lo,hi in TARGETS:
            a,z=off(bank,lo),off(bank,hi-1)+1
            assert(a,z)in free
            chosen.append(slot(raw,a,z))
        result['proposed_C46']=dict(passed=True,spans=chosen,bytes=sum(r['bytes']for r in chosen),
            live_Parodius_instrument_page_C46=[0xd400,0xd500],
            map_hardware_C=174,A102_unaffected=True,E43_unaffected=True,
            required_contract=['Use MMC5 8KB PRG mode; never change5114.',
                'Publish/restore logical CurrentBankC consistently with5116; preserve live SMC and loan ABI.',
                'Execute mapper store from A102/E43 or other stable window, not code being unmapped.',
                'Keep E43 pinned while active Parodius DMC; a Pit owner handoff must stop/drain DMC before changing E.',
                'Do not overwrite C46 D400..D500 or native Parodius A46 direct/score pages.',
                'Do not rely on A46 staying mapped: a C46 player can map a separate A score bank under its own bridge.'])
        result['IRQ']=irq(raw);result['conditional_old_helpers']=retired(raw);result['Pit_stream_retirement']=pit_records(raw)
        result['views']=dict(A42='Free spans alias C42; native Parodius C819..DA4B and retained records stay live.',
            A43='Only B6CE..B700 and BE00..BE11 free; C aliases usable under exclusive owner. E43 sample/writer/host/vectors stay live.',
            A46='C225..C300 and D500..E000 are free; default Parodius A score view is live elsewhere.',
            A103='Only explicit free spans are available; A000..B0F2 and B958..BF82 remain encoded data, B200..B800 native score.',
            E='No free E-bank residency grant is made; preserve vectors and DMC lifetime.')
        result['future_contiguous_capacity']=dict(current_max=2816,additional_3_to_5KB_granted=False,
            best_no_retirement_option='Split code3035B across the two C46 spans; use remaining2066B ledger fragments for separate score/data.',
            conditional_page_relocation='Relocating live C46 D400..D500 instrument page could extend D500 tail to3072B, but fixed instrument-reader operands/defaultA assumptions must be rebuilt and retested. No alternative aligned256B span exists in current free pool.',
            old_helper_reclamation='Exact847B conditional helpers remain scattered; they do not create an independent3KB span.')
        paths=[Path(__file__),Path(C.__file__),Path(Core.__file__),Path(Retire.__file__),
            ROOT/'docs/qa/parodius-retire-1212.json',ROOT/'docs/qa/parodius-retire-lifecycle-1212.json',Core.AUTHORITY]
        result['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
        assert H(C.ROM.read_bytes())==PIN
        result['passed']=True
    except BaseException as error:
        result['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        result['writer_stopped']=True;OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
        print('PIT_SPACE_RECEIPT',result['passed'],H(OUT.read_bytes()),OUT.stat().st_size,flush=True)


if __name__=='__main__':main()
