"""Candidate743..755 typed CHR leases after the native HUD upper reset.

Current bytes plus the bounded normal-profile producer contracts are checked.
This does not grant arbitrary RAM tuples, malformed callback/descriptor roots,
pre-change savestates, a physical allocation, or mounted native/IRQ behavior.
"""
from collections import Counter
from pathlib import Path
import json
import traceback
from verify_native_relocation import NesMPU
import component_hud_chr_upper_reset_1212 as Hud
import component_chr_zero_alias_local_1212 as Local
import audit_celeste_chr_tail_current_1212 as Prior

ROOT,H,ROM,PIN=Hud.ROOT,Hud.H,Hud.ROM,Hud.PIN
OUT=ROOT/'build/celeste-chr-tail-leases-current-1212/receipt.json'
TAIL=set(range(743,756))
PRIOR_RECEIPT=ROOT/'build/celeste-chr-tail-current-1212/receipt.json'
PRIOR_SHA='b0f5609dbcdd22b0836d3e3bb4410d6efc95810576b57bcff71e8bfe592c43c0'
HUD_RECEIPT=ROOT/'build/hud-chr-upper-reset-1212/receipt.json'
HUD_SHA='a5f214e8f81964666e123a35c02519d82629267cf4ee0749518d814f857bc7bc'


def at(raw,bank,pc,n):return raw[16+bank*8192+(pc&8191):16+bank*8192+(pc&8191)+n]


class Memory(list):
    def __init__(self,raw,bank):
        super().__init__([0]*65536)
        self[0xa000:0xc000]=raw[16+bank*8192:16+(bank+1)*8192]
        self[0xc000:0xe000]=raw[16+bank*8192:16+(bank+1)*8192]
        self[0xe000:]=raw[16+127*8192:16+128*8192]
        self.writes=[]
    def __setitem__(self,key,value):
        if isinstance(key,int)and hasattr(self,'writes'):self.writes.append((key,value))
        super().__setitem__(key,value)


def call(m,pc,a=0,x=0,y=0,p=0x65,sp=0xd7,stop=None):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,sp
    if stop is None:c.stPushWord(0x7aff);stop=0x7b00
    for _ in range(300):
        if c.pc==stop:return c
        c.step()
    raise AssertionError(('CPU bound',hex(c.pc)))


def generic_and_slot11(raw,old):
    ledger=json.loads(Prior.Art.LEDGER.read_bytes());assert H(Prior.Art.LEDGER.read_bytes())==Prior.Art.LEDGER_PIN
    domains=dict(ledger['exact_finite_domains'])
    domains['SMB3 seven forms81frames']=list(range(524,544))
    domains['Celeste']=[740,741,742]
    pages=sorted({p for values in domains.values()for p in values})
    assert all(0<=p<1024 for p in pages)and not TAIL.intersection(pages)
    # This is the source-owned public setter, not a new abstract mapper.
    constants=dict(Local.CONSTANTS,X5WideChrActive=0x73ee,ReloadCHRBank=0x146)
    text=(ROOT/'src/mmc5_expanded.s').read_text()
    source=text.split('X5SetPhysicalChr:\n',1)[1].split('X5ClearChrModes:',1)[0]
    # Keep only the first public routine; the next comment describes special4.
    source='X5SetPhysicalChr:\n'+source.split('; Selected weapon art',1)[0]
    asm=Hud.Base.Compiler.Joint.Kirby.V1.assemble
    built=asm(Hud.Base.Compiler.Joint.declarations(constants)+'.segment "SETTER"\n'+source,{'SETTER':(0xa275,22)})
    assert built['images']['SETTER']==at(raw,62,0xa275,len(built['images']['SETTER']))
    m=Memory(raw,62);cases=0;pairs=set()
    for page in pages:
        for window in range(12):
            m.writes=[];c=call(m,0xa275,a=page&255,x=page>>8,y=window,p=(page*17+window)&255)
            assert m[0x147+window]==page&255 and m[0x73e0+window]==0x80|(page>>8)
            assert m[0x73ee]==m[0x146]==1 and c.y==window
            assert {a for a,_ in m.writes if a not in(0x1d7,0x1d6)}=={0x147+window,0x73e0+window,0x73ee,0x146}
            assert (m[0x147+window]+256*(m[0x73e0+window]&3))==page
            cases+=1
        pairs.add((page&255,0x80|(page>>8)))
    pairs.update((low,0)for low in range(256));pairs.add((139,0x81))
    # All current literal absolute slot11 writers are bound. The paired
    # ZeldaII saved value is an identity on this same typed pair domain.
    bindings=[(66,0xa643,'a93c8d4f01a93d8d5001a93e8d5101a93f8d5201'),
        (69,0xac36,'ad855d8d5201ad865d8deb73'),
        (69,0xacce,'ad52018d855dadeb738d865d'),
        (69,0xadac,'a98b8d5201a9818deb73'),
        (126,0xea4b,'b9878acd4f01f030aa8e4f01e88e5001e88e5101e88e5201')]
    for b,pc,h in bindings:assert at(raw,b,pc,len(bytes.fromhex(h)))==bytes.fromhex(h),(b,hex(pc))
    assert at(raw,126,0xea87,4)==bytes((0,4,8,12))
    assert at(raw,126,0xea63,10)==bytes.fromhex('a20ba9009de073cad0fa')
    assert at(raw,76,0xbbfa,11)==bytes.fromhex('a207bdc6e09d4701ca10f7')
    assert at(raw,126,0xea6d,11)==bytes.fromhex('a206bdc7e09d4801ca10f7')
    z=Memory(raw,69);roundtrips=0
    for low,mode in sorted(pairs):
        z[0x152],z[0x73eb]=low,mode
        call(z,0xacce,stop=0xacda)
        assert(z[0x5d85],z[0x5d86])==(low,mode)
        z[0x152],z[0x73eb]=139,0x81
        call(z,0xac36,stop=0xac42)
        assert(z[0x152],z[0x73eb])==(low,mode)
        roundtrips+=1
    # Real loader restoration prefixes consume the same coherent pair,
    # including Z2's valid direct-font mode81, not an assumed all-zero mode.
    restores=[]
    for bank,pc in ((78,0xcf20),(82,0xdd14),(96,0xddda)):
        m=Memory(raw,bank);count=0;heads=[]
        for low,mode in sorted(pairs):
            m[0x152],m[0x73eb],m[0x73ee]=low,mode,1;m.writes=[]
            c=NesMPU(memory=m,pc=pc);c.p=0x65;c.sp=0xd7
            for _ in range(40):
                if any(a==0x512b for a,_ in m.writes):break
                heads.append(c.pc);c.step()
            else:raise AssertionError(('restore bound',bank,hex(c.pc)))
            io=[(a,v)for a,v in m.writes if a in(0x5130,0x512b)]
            assert len(io)==2 and io[0][0]==0x5130 and io[1][0]==0x512b
            page=256*io[0][1]+io[1][1]
            assert page not in TAIL
            if mode&0x80:assert page==low+256*(mode&3)
            else:assert page==raw[16+127*8192+0xe36+low]
            count+=1
        restores.append(dict(bank=bank,PC=pc,typed_pairs=count,instruction_heads=len(set(heads)),
            prefix_hex=at(raw,bank,pc,40).hex()))
    return dict(passed=True,scope='Initialized current normal-profile table domains and paired publications; no malformed callback or detached low/high tuple.',
        inherited_finite_source_domains=len(domains),source_valid_physical_pages=len(pages),generic_actual_CPU_cases=cases,
        valid_hardware_windows=list(range(12)),Y12_invalid=True,source_setter_exact=True,
        current_slot11_literal_bindings=[dict(bank=b,PC=pc,hex=h)for b,pc,h in bindings],
        area_logical_slot11=[3,7,11,15],area_update_clears_all12_modes=True,
        menu_restore0_7_and_world_restore1_7_do_not_touch11=True,
        ZeldaII_actual_CPU_pair_roundtrips=roundtrips,actual_loader_restore_prefixes=restores,
        typed_input_basis=dict(current_table_bindings=old['typed_keepers']['tables'],
            ten_moved_or_retired_tables_rebound=old['typed_keepers']['changed_tables_source_rebound'],
            FF_current_candidate_exclusion=old['typed_keepers']['FF_current']['target743_755_exclusion']['passed']))


def descriptors(raw):
    import check_sonic_compact_cold_worker_1110 as Compact
    program=Compact.B.build()['new']
    for name,(pc,size)in Compact.B.LAYOUT.items():
        blob=program['images'][name]
        assert at(raw,123,pc,len(blob))==blob,(name,'Current compact worker source mismatch')
    assert at(raw,65,0xaf03,30)==bytes.fromhex('38e925c907b017aabd91ab8506bd98ab8507bdafab8508bdb7ab85093860')
    pointers=[a+256*b for a,b in zip(at(raw,65,0xab91,7),at(raw,65,0xab98,7))]
    assert pointers==[0xafd2,0xbf93,0xafe5,0xdfe0,0xb9f9,0xafcb,0xaffa]
    rows=[]
    for owner,pointer in zip(range(37,44),pointers):
        bank,pc=(65,0xa7dc)if owner==40 else(123,pointer)
        header=at(raw,bank,pc,3);n=header[0];blob=at(raw,bank,pc,3+2*n)
        pages=[int.from_bytes(blob[3+2*i:5+2*i],'little')for i in range(n)]
        assert n and not TAIL.intersection(pages)
        rows.append(dict(owner=owner,pointer=pointer,immutable_bank=bank,immutable_PC=pc,
            rows=n,code_rows=blob[1],zero_pages=blob[2],pages=pages,bytes=blob.hex()))
    assert at(raw,65,0xabc9,12)==bytes.fromhex('a006b9dca799e0df8810f760')
    # Real bounded registry selector: no arbitrary index into descriptor planes.
    m=Memory(raw,65);count=0
    for flags in range(256):
        for owner in range(256):
            m[6],m[7]=0x13,0x57
            c=call(m,0xaf03,a=owner,p=flags)
            valid=37<=owner<44;assert bool(c.p&1)==valid
            assert (m[6]+256*m[7])==(pointers[owner-37]if valid else 0x5713)
            count+=1
    staged=[]
    for bank,pc,n,entry,head in (
        (65,0xa721,7,0xa69d,'8a48a206bd21a748ca10f92000ae'),
        (84,0xbef8,8,0xbe4b,'a207bdf8be48ca10f9bae88606a9018507')):
        blob=at(raw,bank,pc,n);pages=[int.from_bytes(blob[3+2*i:5+2*i],'little')for i in range(blob[0])]
        assert not TAIL.intersection(pages)
        assert at(raw,bank,entry,len(bytes.fromhex(head)))==bytes.fromhex(head)
        staged.append(dict(bank=bank,PC=pc,immutable_bytes=blob.hex(),pages=pages,
            actual_stack_constructor_entry=entry,actual_stack_constructor_hex=head))
    assert at(raw,65,0xa6e5,25)==bytes.fromhex('babd1701c9aad01bbd1801c9a6d0148a1869198506a9018507')
    # Current seven-owner typed worker is entered only by the old source
    # FarCall lane. Complete immediate-target lead census finds the manager
    # adapter and the independently staged Gimmick caller; no new lane.
    needle=bytes.fromhex('a9408d6c01a9af8d6d01a9fb205a01')
    hits=[(o//8192,0xa000+o%8192)for o in range(1048576)if raw[16+o:16+o+len(needle)]==needle]
    assert hits==[(84,0xbe5c),(91,0xb1ba)]
    # Execute the actual compact mapper on every authentic descriptor row.
    map_cases=0;pages_observed=set()
    for row in rows+staged:
        blob=bytes.fromhex(row.get('bytes',row.get('immutable_bytes')))
        for index,page in enumerate(row['pages']):
            m=Memory(raw,123);m[0x7800:0x7800+len(blob)]=blob;m[6],m[7],m[5]=0,0x78,index;m.writes=[]
            call(m,0xb9d6)
            io=[(a,v)for a,v in m.writes if a in(0x5130,0x5123)]
            assert io==[(0x5130,page>>8),(0x5123,page&255)]
            pages_observed.add(page);map_cases+=1
    return dict(passed=True,source_reassembled_current_common_worker=True,registered_owner_selector_CPU_cases=count,
        owners37_43=rows,staged_typed_descriptors=staged,DK_source7B_copy_into_DFE0_bound=True,
        Jay_stack_frame_return_guard_bound=True,immediate_common_worker_FarCall_leads=hits,
        actual_mapper_cases=map_cases,all_observed_pages=sorted(pages_observed),
        scope='Seven registered current descriptors plus staged Jay/Gimmick immutable constructors; source FarCall/stack ownership contracts retained, arbitrary R3/R4 descriptors excluded.')


def bounded_mappers(raw):
    binds=[(65,0xa92e,'a9008505'),(65,0xa97d,'e605a505c909d0ad'),
        (65,0xa950,'2004aa'),(65,0xa969,'2004aa'),
        (36,0xbf46,'86052075bf'),(36,0xbf6a,'e605a505c90cd0d6'),
        (36,0xbf78,'a99e8d6c01a9bd8d6d01a9a2205a01')]
    for bank,pc,h in binds:assert at(raw,bank,pc,len(bytes.fromhex(h)))==bytes.fromhex(h)
    results=[]
    for bank,entry,lo,hi,count in ((65,0xaa04,0xaa66,0xaa6f,9),(34,0xbd9e,0xbde2,0xbdee,12)):
        pages=[]
        for index in range(count):
            m=Memory(raw,bank);m[5]=index;m.writes=[];call(m,entry)
            io=[(a,v)for a,v in m.writes if a in(0x5130,0x5123,0x512b)]
            page=at(raw,bank,lo,count)[index]+256*at(raw,bank,hi,count)[index]
            assert io[:2]==[(0x5130,page>>8),(0x5123 if bank==65 else 0x512b,page&255)]
            assert page not in TAIL;pages.append(page)
        results.append(dict(bank=bank,entry=entry,actual_CPU_cases=count,index_domain=[0,count-1],pages=pages))
    return dict(passed=True,current_loop_and_FarCall_bindings=[dict(bank=b,PC=pc,hex=h)for b,pc,h in binds],
        current9row_self_initializes_R2_zero_and_terminates_at9=True,
        current12row_normal_cold_entry_X0_contract=True,
        twelve_row_entry_contract_source='check_metal_head_bridge_1112.py genuine cold-constructor lane; root independent entry-X0 binding and native observations.',
        actual_mappers=results)


def hud_domain(raw):
    expected={(59,0xa914),(77,0xa84a),(77,0xa91d),(77,0xbd3d),(77,0xbfb1),
        (90,0xa93c),(116,0xab7b),(116,0xacf4),(116,0xab2d)}
    found=[]
    for o in range(1048574):
        if raw[16+o:19+o]in(bytes.fromhex('8d9f7d'),bytes.fromhex('8e9f7d'),bytes.fromhex('8c9f7d')):
            found.append((o//8192,0xa000+o%8192))
    assert set(found)==expected and len(found)==9
    assert at(raw,59,0xa90f,8)==bytes.fromhex('a888b9dab78d9f7d')
    assert at(raw,59,0xb7da,8)==bytes(range(236,244))
    immutable=[(77,0xa848,138,1),(77,0xa91b,138,1),(90,0xa93a,33,2)]
    for bank,pc,low,upper in immutable:
        h=bytes((0xa9,low,0x8d,0x9f,0x7d,0xa9,upper,0x8d,0xed,0x73))
        assert at(raw,bank,pc,len(h))==h
    for bank,pc in ((77,0xbd37),(77,0xbfab),(116,0xab75),(116,0xacee)):
        assert at(raw,bank,pc,9)==bytes.fromhex('adea5f18698b8d9f7d')
    # Native standard font now has a complete local upper constructor. Other
    # owned low values138..142,33 or inactive queueoffset0 cannot hit low231..243
    # even if the previous high-latch byte is retained transiently.
    repaired=Hud.compose(raw);assert Hud.inverse(repaired)==raw
    low_only={138,139,140,141,142,33,0}
    assert not TAIL.intersection({low+256*upper for low in low_only for upper in range(4)})
    assert not TAIL.intersection(range(236,244))
    return dict(passed=True,actual_direct_low_writer_sites=found,native_current_table=list(range(236,244)),
        native_upper_reset_required=True,required_overlay_source_SHA256=H(Path(Hud.__file__).read_bytes()),
        required_overlay_receipt_SHA256=HUD_SHA,foreign_low_values_disjoint_for_any4upper=sorted(low_only),
        normal_Parodius_variant_domain=[1,2,3],pending_queue_offset_zero_inactive=True,
        immutable_low_high_constructor_sites=[dict(bank=b,PC=pc,low=lo,upper=hi)for b,pc,lo,hi in immutable],
        scope='Native standard-font constructor repaired; current Gradius/Parodius/SMB3 font and inactive queueoffset values are candidate-disjoint.')


def main():
    q=dict(passed=False,source_CPU_only=True,installed=False,ROM_files=0,allocation_granted=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Hud.parent();assert H(PRIOR_RECEIPT.read_bytes())==PRIOR_SHA and H(HUD_RECEIPT.read_bytes())==HUD_SHA
        old=json.loads(PRIOR_RECEIPT.read_bytes());hr=json.loads(HUD_RECEIPT.read_bytes());assert hr['passed']
        q.update(parent_SHA256=H(raw),candidate_pages=sorted(TAIL),candidate_bytes=13312,
            source_SHA256=H(Path(__file__).read_bytes()),prior_exact_current_receipt_SHA256=PRIOR_SHA,
            prior48_current_writer_boundaries=old['raw_explicit_writer_census']['instruction_boundary_review']['explicit_instruction_boundaries'],
            prior54_current_table_bindings=old['typed_keepers']['tables'],
            prior_current_FF_targeted_exclusion=old['typed_keepers']['FF_current']['target743_755_exclusion']['passed'],
            inherited_complete_writer_ledger_scope='Current table-rebound normal profile producers only; no claim that historical FF37-root full equivalence holds. Its actual current26-root candidate-specific exclusion remains separate.');save()
        q['generic_setter_and_slot11']=generic_and_slot11(raw,old);save()
        q['current_shared_descriptors']=descriptors(raw);save()
        q['bounded_current_mappers']=bounded_mappers(raw);save()
        q['HUD_font_constructor']=hud_domain(raw);save()
        q.update(passed=True,normal_initialized_typed_candidate_producer_clauses_passed=True,
            required_overlay='component_hud_chr_upper_reset_1212.py',
            remaining=['Root combined native physical PPU-read census and mounted header/cache/IRQ integration.',
                'Root allocation decision and exact archive/CHR journal; this script grants no space.',
                'The typed normal-profile/constructor/paired-shadow contracts exclude corrupt or detached callbacks, arbitrary low/high mixtures and pre-change savestates.'],
            bindings={str(p.relative_to(ROOT)):H(p.read_bytes())for p in(Path(__file__),Path(Hud.__file__),Path(Prior.__file__),
                Prior.Art.LEDGER,ROOT/'src/mmc5_expanded.s',ROOT/'src/zelda2_pause_panel.s',ROOT/'src/inventory.s',
                ROOT/'src/parodius_hud_queue.s',ROOT/'src/parodius_render.s',ROOT/'src/smb3_mario_world.s',
                ROOT/'tools/audit/check_sonic_compact_cold_worker_1110.py',ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')})
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('CELESTE_TAIL_LEASES_CURRENT',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
