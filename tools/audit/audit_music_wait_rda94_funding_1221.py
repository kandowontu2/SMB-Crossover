"""Current-byte Rogue page94 funding audit, never an allocation or ROM.

The only edited image is an in-memory DATA-reader poison fixture.  Native,
graphics/alternate-map and DMC closure are independently reported; a reader
comparison cannot supply those missing ownership proofs.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,re
from verify_native_relocation import NesMPU
from py65.disassembler import Disassembler

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
BANK_SHA='412a900c3498f62a303512e072e8f74eddf4690b8815b52c59d950dbc71667ff'
PAGE_SHA='3574a5efbb8dd0c3b5708ef977aa329e487ccbf28f3630a2352aadedd8ed429c'
READER=bytes.fromhex('2010c4ad517060a5e9c9a0b02ea6237d63c438e980aabd67bc85e9bda7bb3005103eea103b8d45018d1551a000b1e88d5170a9be8d45018d155160e9a0aabd5fbe85e9bd3fbeb0dba52ff0050af0049002491d852f49f0852e600020406080a009808d45018d1551a00049dad0062005b74c38c44c00bf')
LEAF=bytes.fromhex('a5e829f8d00aa4e8b915bfa0004c38c4a9004c38c4adad1e2020000000')
at=lambda bank,pc:16+bank*8192+(pc&8191)


def values(source,label):
    block=re.search(r'^'+label+r':\s*(.*?)(?=^\w[\w:]*:|^\.segment|^\.assert|\Z)',source,re.M|re.S)[1]
    return bytes(int(v,16) for v in re.findall(r'\$([0-9a-fA-F]{2})\b',block))


def bindings(raw):
    assert H(raw)==PIN
    bank=raw[at(87,0xa000):at(88,0xa000)];page=bank[-256:]
    assert H(bank)==BANK_SHA and H(page)==PAGE_SHA
    assert page==bytes.fromhex('adad1e2020')+bytes(251)
    assert raw[at(97,0xc409):at(97,0xc480)]==READER
    text=(ROOT/'src/rogue_dawn_audio_pages_v3.s').read_text()
    assert values(text,'RdaPage94')==page
    upper=(ROOT/'src/rogue_dawn_audio_upper_map_v4.inc').read_text()
    rows=[];tables=[]
    for mode,count,bank_pc,high_pc,source,stem in (
        ('lower',192,0xbba7,0xbc67,text,'RdaLower'),
        ('upper',32,0xbe3f,0xbe5f,upper,'RdaUpperRaw')):
        tags=raw[at(62,bank_pc):at(62,bank_pc)+count]
        highs=raw[at(62,high_pc):at(62,high_pc)+count]
        original_tags=values(source,stem+'BankTable');original_highs=values(source,stem+'HighTable')
        assert len(original_tags)==len(original_highs)==count
        tables.append(dict(mode=mode,bank_file=at(62,bank_pc),high_file=at(62,high_pc),
            current_bank_SHA256=H(tags),current_high_SHA256=H(highs),
            source_differences=[dict(row=i,source=[a,b],current=[c,d])for i,(a,b,c,d)in
                enumerate(zip(original_tags,original_highs,tags,highs))if(a,b)!=(c,d)]))
        for i,(tag,high)in enumerate(zip(tags,highs)):
            rows.append(dict(mode=mode,row=i,tag=tag,high=high,bank_table_file=at(62,bank_pc)+i))
    owners=[r for r in rows if r['tag']&127==87 and r['high']==0xbf]
    assert owners==[dict(mode='lower',row=126,tag=0xd7,high=0xbf,bank_table_file=515125)]
    return rows,dict(current_ROM_SHA256=H(raw),bank87_SHA256=H(bank),page_SHA256=H(page),
        reader_SHA256=H(READER),reader_hex=READER.hex(),table_rows=len(rows),tables=tables,page_consuming_rows=owners,
        source_bindings={p:H((ROOT/p).read_bytes())for p in ('src/rogue_dawn_audio_pages_v3.s',
            'src/rogue_dawn_audio_upper_map_v4.inc','tools/audit/compose_rogue_reader_music_1212.py')})


class Bus(list):
    def __init__(self,raw):
        super().__init__([0]*65536);self.raw=raw;self.maps=[0xfe,0xbe,0xe1,0xff];self.events=[];self.reads=[]
        for i,v in enumerate(self.maps):self.map(i,v)
    def map(self,slot,value):
        self.maps[slot]=value
        start=0x8000+slot*8192;pos=16+(value&127)*8192
        list.__setitem__(self,slice(start,start+8192),self.raw[pos:pos+8192])
    def __getitem__(self,a):
        if isinstance(a,int)and a>=0x8000:self.reads.append((self.maps[(a-0x8000)//8192],a))
        return list.__getitem__(self,a)
    def __setitem__(self,a,v):
        if isinstance(a,int):
            assert a<0x8000,('ROM store',hex(a))
            v&=255;self.events.append((a,v));list.__setitem__(self,a,v)
            if 0x5114<=a<=0x5117:self.map(a-0x5114,v)
        else:list.__setitem__(self,a,v)


def call(m,row,offset,flags):
    m.map(1,0xbe);m.map(2,0xe1)
    list.__setitem__(m,0x145,0xbe);list.__setitem__(m,0x7da1,0xe1)
    m[0xe8]=offset;m[0xe9]=0x80+row['row']%32 if row['mode']=='lower'else 0xa0+row['row']
    m[0x23]=row['row']//32 if row['mode']=='lower'else 0
    m.events=[];m.reads=[]
    c=NesMPU(memory=m,pc=0xc410);c.a,c.x,c.y,c.p,c.sp=0x83,0x69,0x77,flags,224;c.stPushWord(0x5aff)
    for _ in range(200):
        if c.pc==0x5b00:break
        assert m[c.pc],('Reader BRK',row,offset,hex(c.pc));c.step()
    else:raise AssertionError(('Reader instruction bound',row,offset,hex(c.pc)))
    assert c.sp==224 and m.maps==[0xfe,0xbe,0xe1,0xff] and m[0x145]==0xbe
    result=(c.a,c.x,c.y,c.p,c.sp,m[0x7051],m[0xe8],m[0xe9],tuple(m.maps),tuple(m.events))
    return result,c.processorCycles


def reader_proof(raw,rows):
    fixture=bytearray(raw);fixture[at(87,0xbf00):at(88,0xa000)]=LEAF+bytes([0xaa])*227;fixture[515125]=0x57
    pair=[Bus(r)for r in (raw,bytes(fixture))];counts=Counter();costs={};digest=sha256();poison_reads=0
    def compare(row,offset,flags,group):
        nonlocal poison_reads
        (left,lc),(right,rc)=[call(m,row,offset,flags)for m in pair]
        assert left==right,(row,offset,flags,left,right)
        for tag,pc in pair[1].reads:
            assert not(tag&127==87 and 0xbf1d<=pc<0xc000),('Poison residual read',hex(pc),row,offset)
        expected=(bytes.fromhex('adad1e2020')+bytes(251))[offset]if group=='page94'else None
        if expected is not None:assert left[5]==expected
        delta=rc-lc;counts[group]+=1
        lo,hi=costs.get(group,(delta,delta));costs[group]=[min(lo,delta),max(hi,delta)]
        digest.update(bytes((row['row'],offset,flags,left[5],left[3])))
    for row in rows:
        group='page94'if row['mode']=='lower'and row['row']==126 else 'other_rows'
        for offset in range(256):compare(row,offset,(0x20,0x21,0x60,0x65,0x2c,0xe9)[(row['row']+offset)%6],group)
    print('RDA94_CURRENT_ALL_ROWS',sum(counts.values()),dict(costs),flush=True)
    affected=next(r for r in rows if r['mode']=='lower'and r['row']==126)
    for flags in range(256):
        for offset in (0,1,4,5,7,8,127,255):compare(affected,offset,flags,'arbitrary_P_boundary')
    assert counts['other_rows']==57088 and counts['page94']==256 and costs['other_rows']==[0,0]
    return dict(passed=True,all224_rows_all256_offsets=57344,arbitrary_P_boundary_cases=2048,
        counts=dict(counts),cycle_delta=costs,comparison_digest=digest.hexdigest(),
        exact_raw_AXYP_SP_logical_value_mapper_sequence_and_touched_RAM=True,
        fixture_only=True,leaf_bytes=len(LEAF),leaf_hex=LEAF.hex(),poisoned_residual_bytes=227,
        residual_poison_never_read_by_tested_logical_reader=True,
        native_graphics_DMC_ownership_proved=False,production_allocation=False)


def native_anchor(raw):
    oldpath=ROOT/'build/kirby-approach-owner-1101-v3/candidate.nes'
    old=oldpath.read_bytes();lo=at(87,0xa000);a=old[lo:lo+8192];b=raw[lo:lo+8192]
    spans=[]
    for i,(x,y)in enumerate(zip(a,b)):
        if x!=y:
            if spans and spans[-1][1]==i:spans[-1][1]+=1
            else:spans.append([i,i+1])
    assert spans==[[0x1097,0x10bb],[0x10bc,0x1100]]
    assert a[:0x1097]==b[:0x1097]and a[0x1100:]==b[0x1100:]
    m=[0]*65536;m[0xa000:0xc000]=b;c=NesMPU(memory=m);dis=Disassembler(c)
    router=[];pc=0xb08e
    while pc<0xb100:
        width,text=dis.instruction_at(pc);router.append(dict(PC=pc,bytes=bytes(m[pc:pc+width]).hex(),instruction=text));pc+=width
    # Literal-byte inventory deliberately does not pretend to identify every
    # instruction head, pointer producer, mapper choice, or native domain.
    literals=[]
    for i in range(0x1100-2):
        if b[i]in(0x20,0x4c):
            target=int.from_bytes(b[i+1:i+3],'little')
            if 0xbf00<=target<0xc000:literals.append([0xa000+i,target])
    return dict(old_ROM_SHA256=H(old),old_debug_SHA256=H(oldpath.with_suffix('.dbg').read_bytes()),
        current_bank_changed_bytes=104,current_changed_CPU_half_open=[[0xb097,0xb0bb],[0xb0bc,0xb100]],
        retained_prefix_exact=[0xa000,0xb097],retained_depot_exact=[0xb100,0xc000],
        BT_router_current_listing=router,local_literal_JSR_JMP_page94_targets=literals,
        complete_native_indirect_or_alternate_map_closure=False,
        retained_bytes_only_do_not_authenticate_foreign_pointer_or_mapper_producers=True)


def tmnt_graphics(raw):
    """Actual retained pointer constructors, deliberately not all renderers."""
    path=ROOT/'build/kirby-approach-owner-1101-v3/candidate.dbg';segs={};syms={}
    for line in path.read_text().splitlines():
        if not line.startswith(('seg\t','sym\t')):continue
        z=dict(x.split('=',1)for x in line.split('\t',1)[1].split(',')if'='in x)
        if line.startswith('seg\t'):segs[z['id']]=z
        elif'val'in z:syms[z['name'].strip('"')]=z
    def addr(name):return int(syms[name]['val'],0)
    def where(name):
        s=syms[name];g=segs[s['seg']]
        return int(g['ooffs'],0)+int(s['val'],0)-int(g['start'],0)
    assert (where('TnArtStart')-16)//8192==(where('TnWorldArtStart')-16)//8192==88
    counts={'body':addr('TnBodyRHi')-addr('TnBodyRLo'),'world':addr('TnWorldRHi')-addr('TnWorldRLo')}
    assert counts==dict(body=99,world=84)
    m=Bus(raw);records=set();constructors=Counter();maximum=0
    for role,count in counts.items():
        stem='TnBody'if role=='body'else'TnWorld';entry='TnSetPose'if role=='body'else'TnWorldPointer'
        pc=addr(entry);assert(where(entry)-16)//8192==87 and pc<0xb020
        for index in range(count):
            for face in (1,2):
                current_c=0xe1 if role=='body'else 0xd8
                m.map(1,0xd7);m.map(2,current_c);m[0x145]=0xd7;m[0x7da1]=current_c
                m[addr('PlayerFacingDir')]=face
                c=NesMPU(memory=m,pc=pc);c.a=index;c.x=index;c.y=face;c.p=0x31;c.sp=224;c.stPushWord(0x5aff)
                for _ in range(200):
                    if c.pc==0x5b00:break
                    assert m[c.pc],('Tn pointer BRK',role,index,face,hex(c.pc));c.step()
                else:raise AssertionError('Tn pointer bound')
                pointer=addr('SmPosePtr')if role=='body'else addr('R0')
                value=m[pointer]+256*m[pointer+1]
                table=stem+('L'if face==2 else'R')
                expected=raw[where(table+'Lo')+index]+256*raw[where(table+'Hi')+index]
                assert value==expected and 0xc000<=value<0xe000,(role,index,face,hex(value),hex(expected),m.maps)
                if role=='body':assert m.maps[2]==0xd8 and m[0x7da1]==0xd8
                else:
                    # Its real caller maps C88; WorldPointer itself preserves C.
                    assert m.maps[2]==0xd8
                pos=at(88,value);n=raw[pos]
                assert n%4==0 and value+1+n<=0xe000,(role,index,face,value,n)
                maximum=max(maximum,value+1+n);records.add((value,n,H(raw[pos:pos+n+1])))
                constructors[role]+=1
    return dict(passed=True,current_ROM_SHA256=H(raw),actual_pointer_constructor_cases=dict(constructors),
        body_indices=99,world_indices=84,both_facings=True,unique_records=len(records),maximum_record_end=maximum,
        actual_body_constructor_publishes_physical_C88=True,
        world_caller_source='src/tmnt_equipment_draw.s:TnDrawEquipment BankPRGC bank(TnWorldArtStart)',
        world_constructor_preserves_existing_C_map=True,all_record_pointers_C000_DFFF_in_physical88=True,
        record_digest=H(json.dumps(sorted(records),separators=(',',':')).encode()),
        full_render_caller_lifetimes_portrait_and_foreign_alternate_maps_qualified=False)


def dmc_anchors(raw):
    # Exact current gate identity is useful, but does not close every sample
    # dispatch, status transition, sample extent or persistent DMA mapper.
    prefix=bytes.fromhex('8d6071ada17d8d5f71a9fd20c28020f7daad5f714cc280')
    aliases=[119,120,125,127]
    assert all(raw[at(b,0xfe15):at(b,0xfe2c)]==prefix for b in aliases)
    source=(ROOT/'src/smb2_roster_audio_writers.inc').read_text()
    line=re.search(r'^S2AudioSampleBank:\s*\.byte\s*(.*)$',source,re.M)[1]
    banks=[int(v)for v in line.split(',')]
    assert banks==[120,120,120,119,120,120,119,119]
    return dict(actual_fixed_gate_aliases=aliases,gate_half_open=[0xfe15,0xfe2c],gate_SHA256=H(prefix),
        authored_SMB2_sample_bank_rows=banks,authored_Rogue_channels_enable=15,
        source_only_alias_evidence_excludes_physical87=True,
        all_current_native_DMC_dispatch_sample_extents_and_mapper_lifetimes_closed=False,
        scope='Current fixed gate bytes checked in all four known resident E mirrors; SMB2 bank rows are authored source, not fresh dispatch execution.')


def setc_roster(raw):
    path=ROOT/'build/roster-lives-costs-1221/receipt.json'
    assert H(path.read_bytes())=='73db16943f3d8f50922ad47de53557bb1886159a91d3193e0344e956d8e81d30'
    rows=json.loads(path.read_bytes())['cases']
    owners=sorted({v['roster']['raw']for v in rows.values()})
    assert owners==[*range(30),*range(31,42),43]
    code=raw[at(126,0x80af):at(126,0x80c9)]
    assert code==bytes.fromhex('ae0260e00cd009addf73f004a9c4d003bdc3808da17d8d165160')
    results=[]
    for owner in owners:
        for variant in (0,1):
            m=Bus(raw);m[0x6002]=owner;m[0x73df]=variant
            c=NesMPU(memory=m,pc=0x80af);c.a,c.x,c.y,c.p,c.sp=0x83,0x69,0x77,0x71,224;c.stPushWord(0x5aff)
            for _ in range(30):
                if c.pc==0x5b00:break
                c.step()
            else:raise AssertionError('SetC roster bound')
            expected=0xc4 if owner==12 and variant else raw[at(126,0x80c3)+owner]
            assert c.sp==224 and c.a==m[0x7da1]==m.maps[2]==expected and m.maps[3]==0xff
            assert expected&127!=87
            results.append(dict(raw=owner,DarkwingVariant_nonzero=bool(variant),tag=expected,cycles=c.processorCycles))
    return dict(passed=True,roster_receipt_SHA256=H(path.read_bytes()),raw_IDs=owners,cases=results,
        current_fixed_SetC_hex=code.hex(),all_current_roster_rows_exclude_physical87=True,
        direct_80C2_arbitrary_A_and_other_C_E_writers_not_qualified=True)


def writer_inventory(raw):
    """Conservative byte census to expose, not dismiss, remaining writers."""
    counts=Counter();unknown=[];e=[];mode=[];calls=[]
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            needle=q[i:i+3];item=dict(bank=bank,physical_offset=i,context_hex=q[max(0,i-12):i+3].hex())
            if needle in (b'\x20\xc2\x80',b'\x4c\xc2\x80'):calls.append(item)
            if needle in (b'\x8d\x00\x51',b'\x8e\x00\x51',b'\x8c\x00\x51'):
                assert q[i-2:i]==b'\xa9\x03' and needle==b'\x8d\x00\x51'
                mode.append(item)
            if needle in (b'\x8d\x17\x51',b'\x8e\x17\x51',b'\x8c\x17\x51'):e.append(item)
            if needle not in (b'\x8d\x16\x51',b'\x8e\x16\x51',b'\x8c\x16\x51'):continue
            op=q[i];load={0x8d:0xa9,0x8e:0xa2,0x8c:0xa0}[op]
            shadow={0x8d:b'\x8d\xa1\x7d',0x8e:b'\x8e\xa1\x7d',0x8c:b'\x8c\xa1\x7d'}[op]
            p=i-3 if q[max(0,i-3):i]==shadow else i
            if p>=2 and q[p-2]==load:
                counts['immediate']+=1;assert q[p-1]&127!=87
            elif p>=1 and q[p-1]==0x68:counts['PLA_restore_unproved']+=1
            else:counts['other_unproved']+=1;unknown.append(item)
    assert len(mode)==7 and len(e)==29 and len(calls)==43
    return dict(byte_pattern_inventory_only=True,instruction_heads_and_actual_caller_domains_not_established=True,
        direct_C_pattern_classes=dict(counts),constant_C_pattern_tags_all_exclude_physical87=True,
        C_dynamic_pattern_contexts=unknown,E_pattern_contexts=e,direct_80C2_pattern_contexts=calls,
        direct_PRG_mode_writes=mode,all_direct_mode_pattern_values_are3=True,
        E_joint_token_table_CF20_first10=list(raw[at(108,0xcf20):at(108,0xcf2a)]),
        E_joint_source_typed_index_hint='compose_kirby_smb3_host_1211.py JTokenBanks emits exactly10 SMB3 sample-bank entries; current caller/index proof remains separate.',
        complete_C_E_writer_or_indirect_store_closure=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();rows,bound=bindings(raw)
    result=dict(bound,source_only=True,allocation_granted=False,installable=False,ROM_files=0,Mesen=False,
        source_SHA256=H(Path(__file__).read_bytes()),reader=reader_proof(raw,rows),native_anchor=native_anchor(raw),
        TMNT_pointer_constructors=tmnt_graphics(raw),DMC_anchors=dmc_anchors(raw),
        SetC_roster=setc_roster(raw),writer_inventory=writer_inventory(raw),
        closure_gaps=[
            'Both actual TMNT pointer constructors cover198 body and168 world cases in physical88, but full render/portrait lifetimes and every foreign C/E/A alternate mapping of physical87 remain open.',
            'Current BT router B08E..<B100 has104 changed bytes versus retained metadata input; its real continuations and any temporary C/E alias must be qualified.',
            'Rogue itself initializes buffered channels15 and declares no DMC, but this does not exclude foreign DMC DMA while physical87 is mapped at C/E.',
            'CV3/Bass/remaining/SMB2/Parodius and other native DMC dispatch/sample extents need exact current-byte binding, persistent mapper-lifetime and IRQ/NMI ownership proof.',
            'The84 actual fixed SetC roster cases exclude87, but the43 direct80C2 byte hits and other C/E writers require actual instruction/caller and restore/table-domain closure. The inventory is not that proof.',
            'No new helper or gateway is laid out. Source storage funding and any production change require root review after full closure.'])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    previous=H(json.dumps(outer['Music_bank_staging_controller_1221'],separators=(',',':')).encode())
    outer['Music_wait_Rda94_funding_1221']=result
    assert H(json.dumps(outer['Music_bank_staging_controller_1221'],separators=(',',':')).encode())==previous
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('RDA94_CURRENT_FUNDING_SOURCE',result['reader']['cycle_delta'],'ALLOCATION_FALSE',flush=True)


if __name__=='__main__':main()
