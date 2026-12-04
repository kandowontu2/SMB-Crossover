"""Read-only initialized pointer complements for the dedicated RAM audit.

No RAM reservation, runtime change, CPU execution or ROM writer. Public raw
pointer injection is not an initialized owning producer.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import os
import re
import sys

from py65.devices.mpu6502 import MPU
import check_shared_ff_lease_ram_1203 as Base
import compose_shared_pointer_delta_1130 as Delta

ROOT=Path(__file__).resolve().parents[2]
ROM=Base.ROM
OUT=ROOT/'build/ff-lease-ram-source-1203/receipt.json'
BASE_SHA='f194f21ab1198bbca92e91d5319acc549efa9e242a0353efbb90b0dbbfc14f2c'
DOCS=(
 ('shared-ff-lease-ram-checkpoint-1203.json','5d316ba490e39ce1925d619b77d94f1314ce657836b6bcd96806321dcbe77ac4'),
 ('shared-ff-lease-ram-mm3-source-1203.json','83e2273a8f7613dc3202459621d4d1e430eb1ee4cdc6d3be641a3a968d15abe4'),
 ('shared-ff-lease-ram-proto-mm3-source-1203.json','def34c91d317446a9197f53612385a938779a1a933b6fd4ce3db7040bc768e59'))
H=lambda q:sha256(q).hexdigest()
CELLS=(0x7ee,0x7ef,0x7f0)
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
MEMORY=set(q.upper()for q in Base.OPS)
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def get(raw,bank,pc,n):
    at=16+(bank&127)*8192+(pc&8191)
    return raw[at:at+n]


def symbols():
    w=Base.Readers.C.Study.T.W
    return w,w.Symbols.bundle()


def symbol(raw,bundle,name,n):
    w=Base.Readers.C.Study.T.W;at=w.location(bundle,name)
    return raw[at:at+n]


def any_index_safe(pointer,cells=CELLS):
    return all(not(0<=((pointer+y)&65535)<0x2000 and(((pointer+y)&65535)&0x7ff)in cells)for y in range(256))


def cfg(raw,bank,roots):
    todo=list(roots);heads={};external=[]
    while todo:
        pc=todo.pop()
        if pc in heads:continue
        assert 0xa000<=pc<0xc000,(bank,hex(pc),'Unbound code window')
        op=get(raw,bank,pc,1)[0];mn,mode=MPU.disassemble[op]
        assert mn not in('???','BRK'),(bank,hex(pc),op)
        size=SIZES[mode];code=get(raw,bank,pc,size)
        at=int.from_bytes(code[1:],'little')if size>1 else None
        heads[pc]=(mn,mode,at,code.hex())
        if mn in('RTS','RTI'):continue
        if mn=='JMP':
            assert mode=='abs',(bank,hex(pc),mn,mode,at)
            todo.append(at);continue
        if mn=='JSR':
            if 0xa000<=at<0xc000:todo.append(at)
            else:external.append((pc,at))
        if mode=='rel':todo.append((pc+2+(at if at<128 else at-256))&65535)
        todo.append(pc+size)
    return heads,sorted(set(external))


def zelda(raw,bundle):
    """Every actual root, all four byte-offset voice decoders, all requests."""
    w=Base.Readers.C.Study.T.W
    source=ROOT/'src/audio/roster/zelda.inc';text=source.read_text()
    assert len(re.findall(r'(?m)^\.byte songDescriptor\w* - songTable$',text))==36
    writers=[(i+1,line.strip())for i,line in enumerate(text.splitlines())
             if re.search(r'(?i)^\s*(?:STA|STX|STY|INC|DEC|ASL|LSR|ROL|ROR)\s+musicData(?:\+1)?\s*(?:;.*)?$',line)]
    assert len(writers)==2 and all('STA musicData'in line for _,line in writers),writers
    table=w.address(bundle,'ZeldaNative::songTable');assert table==0xa000
    descriptor_offsets=symbol(raw,bundle,'ZeldaNative::songTable',36)
    roots=[]
    for index,offset in enumerate(descriptor_offsets,1):
        row=get(raw,25,table+offset,8);pointer=int.from_bytes(row[1:3],'little')
        assert pointer>=0x8000 and any_index_safe(pointer)
        roots.append(dict(selector_Y=index,descriptor_offset=offset,pointer=pointer,
                          descriptor_bytes=row.hex(),all256_voice_offsets_safe=True))
    # Exact source selection graph. Each repeat edge keeps currentMusic and
    # the bounded private6C cursor; commands never store musicData66/67.
    def select(request,cursor,first):
        if first:
            if request==6:return 36,cursor
            if request&128:cursor=25
            elif request==1:cursor=8
            elif request==0x40:cursor=15
            elif request==0x10:cursor=17
        for _ in range(4):
            if request&128:
                cursor=(cursor+1)&255
                if cursor==36:cursor=25;continue
                return cursor,cursor
            if request in(1,0x40,0x10):
                cursor=(cursor+1)&255
                end,reset={1:(16,9),0x40:(18,15),0x10:(26,20)}[request]
                if cursor==end:cursor=reset;continue
                return cursor,cursor
            assert request
            return (request&-request).bit_length(),cursor
        raise AssertionError(('Song-selector bound',request,cursor))
    states=[];selectors=set()
    for request in range(1,256):
        seen=set();cursor=0;first=True
        while(first,cursor)not in seen:
            seen.add((first,cursor));y,cursor=select(request,cursor,first)
            assert 1<=y<=36
            selectors.add(y);states.append((request,first,cursor,y));first=False
            if request&0xf1==0:break # Actual end_of_song clears currentMusic.
    assert selectors==set(range(1,37))-{7,8},selectors
    start=w.address(bundle,'ZeldaNative::process_music')
    heads,external=cfg(raw,25,[start])
    pointer_writers=[];readers=[]
    for pc,(mn,mode,at,encoded)in heads.items():
        if mn in WRITES and mode in('zpg','abs')and at in(0x66,0x67):pointer_writers.append((pc,mn,mode,at,encoded))
        if mode in('iny','inx')and at in(0x66,0x67):readers.append((pc,mn,mode,at,encoded))
    expected=get(raw,25,w.address(bundle,'ZeldaNative::lbl_9ce5'),23)
    assert expected==bytes.fromhex('b9ff9fa8b900a08d3170b901a08566b902a08567b903a0')
    assert sorted((a,b,c,d)for a,b,c,d,e in pointer_writers)==[(0xaf92,'STA','zpg',0x66),(0xaf97,'STA','zpg',0x67)],pointer_writers
    assert readers and all(mn=='LDA'and mode=='iny'and at==0x66 for pc,mn,mode,at,enc in readers)
    # External callees are the generated fixed APU status/store bridges.
    external_names=[]
    for pc,target in external:
        names=sorted(n for n in bundle['syms']if int(bundle['syms'][n].get('val','0'),0)==target and n.startswith('Guest'))
        assert names,(hex(pc),hex(target),'Unknown external Zelda callee')
        external_names.append((pc,target,names))
    reset=(ROOT/'src/roster_audio.s').read_text()
    assert 'sta RgAudioRam,x'in reset and 'sta RgAudioRam+$100,x'in reset
    return dict(passed=True,scope='All255 nonzero native/SoundTest requests and source-valid initialized/repeated music state; request0 does not start a song. No raw untyped66/67 pointer injection.',
        physical_bank=25,entry=start,whole_bank_SHA256=H(get(raw,25,0xa000,8192)),
        selector_state_count=len(states),selector_states=states,reachable_selector_values=sorted(selectors),
        all36_descriptor_roots=roots,two_additional_conservative_rows=[7,8],
        reached_official_heads=len(heads),actual_pointer_writers=sorted(pointer_writers),actual_indirect_readers=sorted(readers),
        external_APU_callees=external_names,source_pointer_writer_rows=writers,
        command_closure='Actual reachable command handlers contain no additional66/67 writer. All voice advancement/loop/reset counters are bytes; all256 Y values at every one of the36 root bases are covered, so no stream terminator/tempo/branch sampling assumption is needed.',
        initialization='Source NativeRosterWrapper clears private RgAudioRam and the borrowed ZeldaZP image on owner acquisition. currentMusic0 returns before reading66; every admitted nonzero start writes both bytes from a rooted descriptor before the voice readers.',
        source_SHA256={source.resolve().as_posix():H(source.read_bytes()),(ROOT/'src/roster_audio.s').resolve().as_posix():H((ROOT/'src/roster_audio.s').read_bytes())})


def native_tables(raw,bundle):
    left=Delta.tables(raw);right=Delta.right_pointers(raw)
    code,moved,proof=Delta.draw()
    assert get(raw,4,Delta.START,len(code))==code
    assert len(left)==len(right)==252 and all(any_index_safe(p)for p in left+right)
    w=Base.Readers.C.Study.T.W
    helper=w.address(bundle,'HpNativeSmallDescriptor');assert helper==0x73c8
    assert any_index_safe(helper)and any_index_safe(0x6e1)and any_index_safe(0)
    return dict(passed=True,actual_current_pointer_delta_decoder=True,decoder_SHA256=H(code),
        left_records=left,right_records=right,all252_logical_native_records_allY_safe=True,
        helper_descriptor=helper,empty_06E1_maximum_with_anyY=0x7e0,
        retired_B6D2_RightHi_slab_not_misread_as_table=True,
        source_SHA256={Path(Delta.__file__).resolve().as_posix():H(Path(Delta.__file__).read_bytes())})


def paired_tables(raw,bundle):
    """Current immutable ART tables under their existing typed-index ABI.

    The raw symbol bundle also contains standalone lab views and tables that
    were replaced by packed getters. They are not silently read as current.
    """
    w=Base.Readers.C.Study.T.W;seen=set();safe=[];other=[]
    for name,s in bundle['syms'].items():
        if not name.endswith('Hi'):continue
        low=name[:-2]+'Lo'
        if low not in bundle['syms']or s.get('seg')!=bundle['syms'][low].get('seg'):continue
        seg=bundle['segs'].get(s.get('seg'),{})
        if seg.get('type')!='ro'or'ooffs'not in seg:continue
        a=w.address(bundle,name);lo=w.address(bundle,low);count=a-lo
        if not 0<count<=256:continue
        hi_at=w.location(bundle,name);lo_at=w.location(bundle,low)
        key=lo_at,hi_at,count
        if key in seen:continue
        seen.add(key)
        # Physical0 records here include detached private symbol bundles;
        # their current loaded views are not PRG0 and require separate roots.
        if(hi_at-16)//8192==0:continue
        values=[raw[lo_at+i]|raw[hi_at+i]<<8 for i in range(count)]
        row=dict(high_symbol=name,low_symbol=low,count=count,low_offset=lo_at,
            high_offset=hi_at,pointers=values,low_SHA256=H(raw[lo_at:lo_at+count]),
            high_SHA256=H(raw[hi_at:hi_at+count]),CPU_low=lo,CPU_high=a,
            physical_bank=(hi_at-16)//8192)
        if all(any_index_safe(p)for p in values):safe.append(row)
        else:other.append(row)
    return safe,other


def current_relocations(raw,bundle):
    """Replacement roots that cannot be read through stale table symbols."""
    rows=[]
    def pair(name,bank,lo,hi,count,bias=0):
        low=get(raw,bank,lo+bias,count);high=get(raw,bank,hi+bias,count)
        values=[a|b<<8 for a,b in zip(low,high)]
        assert all(any_index_safe(p)for p in values),(name,values)
        rows.append(dict(name=name,physical_ART_bank=bank,CPU_low=lo,CPU_high=hi,
            valid_index_half_open=[bias,bias+count],pointers=values,
            low_SHA256=H(low),high_SHA256=H(high)))
    # Exact relocated27-entry Proto tables. A12E owns the DE map, not Sunny.
    assert get(raw,66,0xa12e,11)==bytes.fromhex('a9de20c280bd64d28d086b')
    assert get(raw,66,0xa140,9)==bytes.fromhex('bd2ed28d066bbd49d2')
    assert get(raw,66,0xa14c,9)==bytes.fromhex('bdf8d18d066bbd13d2')
    pair('Proto current left',94,0xd1f8,0xd213,27)
    pair('Proto current right',94,0xd22e,0xd249,27)
    # Actual relocated CV3 V1/V2 fields use X1..count (biased operands).
    cv=((0xab85,83,0xc7c1,0xc7ea,41),(0xab9d,83,0xc813,0xc83c,41),
        (0xabbf,83,0xcfcf,0xcffa,43),(0xabd7,83,0xd025,0xd050,43),
        (0xac03,85,0xc723,0xc745,34),(0xac1b,85,0xc767,0xc789,34))
    for pc,bank,lo,hi,n in cv:
        assert get(raw,82,pc-9,12)==b'\xbd'+lo.to_bytes(2,'little')+bytes.fromhex('8d066bbd')+hi.to_bytes(2,'little')+bytes.fromhex('8d076b')
        pair('CV3 current '+f'{pc:04X}',bank,lo,hi,n,1)
    # Packed Sunny high getters are literal-value leaves. No old RHi data
    # at D1B1 is substituted for the executed JSR getter.
    sunny=get(raw,94,0xd1d1,39)
    assert sunny==bytes.fromhex('a9cee0199020e01af01ca9cf60a9cfe00b9013f00fe00f900de01af009e0209003a9d160a9d060')
    assert get(raw,81,0xb506,6)==bytes.fromhex('20ded18d076b')
    # Both leaves can return only CE/CF/D0/D1 for ANY X. The low byte is
    # irrelevant to native07EE exclusion for those high-byte values.
    rows.append(dict(name='Sunny packed high leaves',physical_ART_bank=94,
        CPU_start=0xd1d1,bytes=sunny.hex(),possible_return_high_bytes=[0xce,0xcf,0xd0,0xd1],
        all_low_bytes_and_all_Y_safe=True,old_SunnyRHi_not_read_as_current=True))
    # Mike's50B unique leaf pool precedes14 body,14 item,52 shot and60 bat
    # pointer tables. The bat high is a current C0 literal, not old C3CD.
    pair('Mike compact body',97,0xc032,0xc040,14)
    pair('Mike compact item',97,0xc04e,0xc05c,14)
    pair('Mike compact shot',97,0xc06a,0xc09e,52)
    bat=[v|0xc000 for v in get(raw,97,0xc0d2,60)]
    assert all(any_index_safe(p)for p in bat)
    assert get(raw,96,0xa29a,6)==bytes.fromhex('a9c1ea8d076b')
    rows.append(dict(name='Mike compact bat',physical_ART_bank=97,CPU_low=0xc0d2,
        count=60,constant_high=0xc0,pointers=bat,source='build_mike_alternate_prototypes_1110.py compact_source/reader retargets'))
    # The current S2 body getter is arithmetic, not its removed large table.
    # Source body records0..69 are21 bytes, followed by three object records.
    arithmetic=get(raw,118,0xb6bf,0xb713-0xb6bf)
    assert arithmetic==bytes.fromhex('aac946b04f8d066ba9008d076b0e066b2e076b0e066b2e076b8a186d066b8d066b9003ee076b0e066b2e076b0e066b2e076b8a186d066b8d066bad076b69008d076bad066b1869c88d066bad076b69ce8d076b60')
    body=[0xcec8+21*i for i in range(70)]
    assert all(any_index_safe(p)for p in body)
    rows.append(dict(name='S2 current arithmetic body',physical_ART_bank=80,
        valid_record_half_open=[0,70],formula='CEC8 +21*record',pointers=body,
        actual_getter_bytes=arithmetic.hex(),intermediate_high_byte_domain=[0,1,2,3,4,5],
        final_high_byte_domain=sorted(set(p>>8 for p in body))))
    assert get(raw,118,0xb713,13)==bytes.fromhex('bd5bd48d066bbd5ed48d076b60')
    pair('S2 current object',80,0xd45b,0xd45e,3,70)
    # Source Victory uses the existing ART table starting at record7.
    pair('Rogue current Victory suffix',94,0xd4af,0xd500,74)
    cold=get(raw,83,0xb5c3,4);pointers=[int.from_bytes(cold[i:i+2],'little')for i in(0,2)]
    assert pointers==[0xd551,0xd534]and all(any_index_safe(p)for p in pointers)
    rows.append(dict(name='Bowser cold portrait interleaved words',physical_ART_bank=83,
        CPU_start=0xb5c3,CPU_low=0xb5c3,CPU_high=0xb5c4,valid_index_values=[0,2],
        pointers=pointers,current_bytes=cold.hex()))
    w=Base.Readers.C.Study.T.W
    pools=[]
    for index in range(18):
        low_name=f'PnPool{index}Lo';high_name=f'PnPool{index}Hi'
        low=w.address(bundle,low_name);high=w.address(bundle,high_name);n=high-low
        lo_at=w.location(bundle,low_name);hi_at=w.location(bundle,high_name)
        values=[raw[lo_at+j]|raw[hi_at+j]<<8 for j in range(n)]
        assert 0<n<=256 and all(any_index_safe(p)for p in values)
        physical=(lo_at-16)//8192
        assert symbol(raw,bundle,'PnPoolBank',18)[index]&127==physical
        assert (symbol(raw,bundle,'PnPoolLo',18)[index]|symbol(raw,bundle,'PnPoolHi',18)[index]<<8)==low
        assert (symbol(raw,bundle,'PnPoolPtrHiLo',18)[index]|symbol(raw,bundle,'PnPoolPtrHiHi',18)[index]<<8)==high
        pools.append(dict(pool=index,physical_ART_bank=physical,CPU_low=low,CPU_high=high,
            valid_record_half_open=[0,n],pointers=values,low_SHA256=H(raw[lo_at:lo_at+n]),high_SHA256=H(raw[hi_at:hi_at+n])))
    rows.append(dict(name='Parodius actual eighteen nested record pools',pools=pools,
        contract='PnRecordPointer first selects FrameIndexV1/2/3, then the current pool low/high-address tables. The original valid profile/frame/pool-record index domain is retained; both indirection levels are actual current pointer-table roots.'))
    deaths=[]
    for variant,n in((1,5),(2,3),(3,5)):
        lname=f'PnDeathRecordLoV{variant}';hname=f'PnDeathRecordHiV{variant}'
        low=symbol(raw,bundle,lname,n);high=symbol(raw,bundle,hname,n)
        values=[a|b<<8 for a,b in zip(low,high)]
        assert all(any_index_safe(p)for p in values)
        for stem,name in(('Lo',lname),('Hi',hname)):
            addr=symbol(raw,bundle,f'PnDeathRecord{stem}AddrLo',3)[variant-1]|symbol(raw,bundle,f'PnDeathRecord{stem}AddrHi',3)[variant-1]<<8
            assert addr==w.address(bundle,name)
        deaths.append(dict(variant=variant,count=n,pointers=values,low_bytes=low.hex(),high_bytes=high.hex()))
    assert symbol(raw,bundle,'PnDeathFrameCounts',3)==bytes((5,3,5))
    rows.append(dict(name='Parodius death nested thirteen records',forms=deaths,
        caller='PnDeathGraphics subtracts the exact first-frame and compares the per-form5/3/5 count before any nested table read.'))
    files=('tools/reference/jay_silius_cold_resident_1110.s','tools/audit/check_jay_silius_cold_resident_1110.py',
        'tools/audit/build_mike_alternate_prototypes_1110.py','src/cv3_render.s','src/smb2_roster_render.s',
        'src/rogue_dawn_host_lifecycle.s','tools/reference/bowser_cold_host_v1.s',
        'src/parodius_render.s','src/parodius_death.s','src/parodius_art.inc','src/parodius_death_art.inc')
    return dict(passed=True,roots=rows,source_SHA256={str((ROOT/p).resolve()):H((ROOT/p).read_bytes())for p in files})


def private_publications(raw):
    """Current direct global publications, including real packed Prince."""
    import prince_cold_header_compact_1130 as Prince
    rows=[];pos=0;pattern=bytes.fromhex('8d076b')
    while True:
        pos=raw.find(pattern,pos)
        if pos<0:break
        where=dict(offset=pos,context=raw[max(0,pos-12):pos+3].hex())
        if pos<1048592:
            where.update(view='PRG',bank=(pos-16)//8192,PC=0xa000+(pos-16)%8192)
        else:where.update(view='current raw CHR host source',page=(pos-1048592)//1024,page_offset=(pos-1048592)%1024)
        if raw[pos-2]==0xa9:
            high=raw[pos-1]
            if high==6:
                assert raw[pos-7:pos-2]==bytes.fromhex('a9e18d066b')
                domain='Fixed06E1, maximum with any Y is07E0'
            else:
                assert high<6 or high>=32,(where,high)
                domain='Constant high-byte excludes all native07EE mirrors for any low/Y'
            where.update(kind='constant',high=high,domain=domain)
        elif raw[pos-3:pos-1]==bytes.fromhex('a9c1')and raw[pos-1]==0xea:
            where.update(kind='Mike constantC1 plusNOP',high=0xc1)
        elif raw[pos-3]in(0xbd,0xb9):
            where.update(kind='typed ART table',operand=int.from_bytes(raw[pos-2:pos],'little'))
        elif raw[pos-3]==0x4c and raw[pos-6]in(0xbd,0xb9):
            assert int.from_bytes(raw[pos-2:pos],'little')==where.get('PC')
            where.update(kind='typed ART table',operand=int.from_bytes(raw[pos-5:pos-3],'little'),
                exact_self_join_preserves_A=True)
        elif raw[pos-2:pos]==bytes.fromhex('a504'):
            where.update(kind='typed descriptor R1 alias',domain='Parodius/Rogue rooted pointer return; no new pointer value')
        elif raw[pos-2:pos]==bytes.fromhex('b103'):
            assert where.get('bank')==77 and where['PC']==0xbef5
            where.update(kind='Parodius rooted nested death high',domain='Current three high-address tables and thirteen records')
        elif raw[pos-3]==0x20:
            where.update(kind='Sunny constant-high leaf',callee=int.from_bytes(raw[pos-2:pos],'little'))
        elif raw[pos-1]==0x68:where.update(kind='S2 saved-pointer restore',domain='Restore prior typed SmPosePtr from live stack')
        elif raw[pos-2]==0x69:
            assert where.get('bank')==118 and where['PC']in(0xb6fe,0xb70f)
            where.update(kind='S2 bounded arithmetic high',operand=raw[pos-1])
        else:raise AssertionError(('Unclassified actual SmPoseHi publication',where))
        rows.append(where);pos+=1
    assert len(rows)==83
    chunks,layout,cookie,used=Prince.extract(raw);packed=[]
    for role,(chunk,descriptor)in enumerate(zip(chunks,layout)):
        at=0
        while True:
            at=chunk.find(pattern,at)
            if at<0:break
            assert chunk[at-7:at]==bytes.fromhex('a9058d066ba96b')
            packed.append(dict(role=role,offset=at,kind='Fixed6B05',context=chunk[at-7:at+3].hex()))
            at+=1
    assert len(packed)==1
    return dict(passed=True,current_raw_publications=rows,decoded_Prince_publications=packed,
        actual_Prince_chunks_SHA256=[H(q)for q in chunks],Prince_cookie=cookie.hex(),
        no_historical_ROM_or_source_tree_extraction=True,
        source_SHA256={Path(Prince.__file__).resolve().as_posix():H(Path(Prince.__file__).read_bytes())})


def descriptor_domains(raw,bundle):
    native=native_tables(raw,bundle);tables,other=paired_tables(raw,bundle)
    relocated=current_relocations(raw,bundle);published=private_publications(raw)
    # Publish only actual ART data candidates. Numerical split-coordinate,
    # CHR-page, dispatch and superseded data are not pointer records.
    numeric={'GmOnlyHi','M3Form4ChrHi','M3Form3ChrHi','M3Form0ChrHi','LeftHi','RightHi',
       'HpDataXHi','OffsetHi','XgEventHi','XgAreaHi','SquareHi','X5MenuCursorHi',
       'BillFlareExtendedLeftYHi','BillFlareExtendedLeftXHi','BillFlareExtendedRightYHi',
       'BillFlareExtendedRightXHi','BillFlareLeftYHi','BillFlareRightYHi','BillFlareRightXHi',
       'OuterDistanceHi','SpringHi','HuQHigh'}
    superseded={'SunnyRHi','JnBatRecordHi','JnShotAllHi','JnBodyRHi','ProtoPoseRightHi','MetaspriteTableRightHi'}
    assert all(q['high_symbol']in numeric|superseded for q in other),[q['high_symbol']for q in other]
    assert superseded<=set(q['high_symbol']for q in other)
    # Bind all current indexed SmPoseHi operands, not merely the old labels.
    known={q['CPU_high']for q in tables}
    known.update(q['CPU_high']for q in relocated['roots']if 'CPU_high'in q)
    indexed=[q for q in published['current_raw_publications']if q['kind']=='typed ART table']
    assert all(q['operand']in known for q in indexed),[q for q in indexed if q['operand']not in known]
    # Source-only generic calls include deliberately inactive historical
    # branches; their argument contracts are a conservative caller superset.
    callers=[];source_bindings={}
    paths=set((ROOT/'src').rglob('*.s'))|set((ROOT/'src').rglob('*.inc'))
    paths|=set((ROOT/'tools/reference').glob('*.s'))|set((ROOT/'tools/reference').glob('*.inc'))
    for path in sorted(paths):
        local=[]
        for ln,line in enumerate(path.read_text().splitlines(),1):
            if re.search(r'(?i)\b(?:farcall|jsr|jmp|\w*Far)\s+(?:::)?MetaspriteRenderLoop\b',line.split(';',1)[0]):
                local.append(dict(path=path.relative_to(ROOT).as_posix(),line=ln,source=line.strip()))
        if local:callers+=local;source_bindings[path.resolve().as_posix()]=H(path.read_bytes())
    assert len(callers)>=45
    return dict(passed=True,scope='Existing initialized valid pose/record indices and coherent ART maps. No arbitrary raw pointer, malformed pose index, corrupt mapper or injected native renderer call.',
        protected_native_bytes=list(CELLS),unsigned_index_rule='A read of(pointer+Y)&FFFF for any byteY can touch these bytes only when pointer belongs to the four native mirror intervals06EF..07F0,0EEF..0FF0,16EF..17F0,1EEF..1FF0. Every rooted record below is checked against the exact arithmetic, including carry/wrap.',
        native_pointer_delta=native,current_immutable_paired_table_candidates=tables,
        numerical_or_retired_raw_symbol_views=[dict(high_symbol=q['high_symbol'],classification='superseded/current getter bound separately'if q['high_symbol']in superseded else'numerical coordinates/CHR/dispatch/music or non-current metadata, not a native descriptor root')for q in other],
        actual_relocations=relocated,current_publication_census=published,
        source_generic_renderer_caller_superset=callers,
        preserved_preconditions=['Every table load retains its original declared valid pose/record index domain.',
            'Every native/private owner retains its authenticated constructed-state and existing coherent ART mapping contract.',
            'A native descriptor argument is produced by these source builders, not an externally fabricated R0/R1 pointer.',
            'Save/restore aliases reproduce the preceding typed descriptor; they do not introduce an independently supplied pointer.'],
        source_SHA256={**source_bindings,**native['source_SHA256'],**relocated['source_SHA256'],**published['source_SHA256']})


def qualify(raw):
    raw=bytes(raw);assert H(raw)==Base.Lifetime.CURRENT
    assert H(Path(Base.__file__).read_bytes())==BASE_SHA
    w,bundle=symbols();inputs=[];bindings={}
    for name,digest in DOCS:
        path=ROOT/'docs/qa'/name;data=path.read_bytes();assert H(data)==digest
        item=json.loads(data);assert item['input_SHA256']==H(raw)
        for p,h in item.get('bindings',{}).items():
            assert H(Path(p).read_bytes())==h,p;bindings[Path(p).resolve().as_posix()]=h
        for p,h in item.get('source_SHA256',{}).items():
            target=ROOT/p;assert H(target.read_bytes())==h,p;bindings[target.resolve().as_posix()]=h
        bindings[path.resolve().as_posix()]=digest;inputs.append(item)
    assert not inputs[0]['allocation_prerequisite_qualified']
    for item,bank in zip(inputs[1:],(11,64)):
        assert item['passed']and item['physical_bank']==bank and item['initialized_pointer_domain_closed']
        assert item['CPU_cases']==0 and item['protected_addresses']==list(CELLS)
        digest=item.get('current_bank_SHA256',item.get('current_native_bank_SHA256'))
        assert H(get(raw,bank,0xa000,8192))==digest
    z=zelda(raw,bundle);d=descriptor_domains(raw,bundle)
    for result in(z,d):bindings.update(result['source_SHA256'])
    for p in(Path(__file__),Path(Base.__file__),Path(Delta.__file__)):
        bindings[p.resolve().as_posix()]=H(p.read_bytes())
    assert all(H(Path(p).read_bytes())==h for p,h in bindings.items())
    return dict(passed=False,named_closures_passed=True,global_all_owner_07EE_exclusion=False,
        allocation_prerequisite_qualified=False,scope='The three named frozen-checkpoint contracts are completed. Additional imported audio pointer domains remain explicit; no global allocation approval is implied.',
        input_SHA256=H(raw),protected_addresses=list(CELLS),CPU_cases=0,Mesen=False,
        RAM_reserved=False,runtime_changes=False,frozen_base_checkpoint=DOCS[0][1],
        retained_base_result=inputs[0],MM3_physical11=inputs[1],ProtoMM3_physical64=inputs[2],
        Zelda_physical25=z,native_and_private_descriptor_roots=d,
        metadata_symbol_and_segment_digest=H(json.dumps(dict(syms=bundle['syms'],segs=bundle['segs']),sort_keys=True).encode()),
        residual_audio_contracts=[
            'Metroid actual E0/E2/E4/E6/EC initialized stream/volume/APU pointer producers and reachable data.',
            'Other imported all-owner Contra/CV pointer domains if not already supplied by an exact retained source theorem.'],
        explicit_initialization_required=True,arbitrary_untyped_pointer_or_corrupt_index_injection_excluded=True,
        bindings=bindings)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('zelda','native','descriptor'));args=ap.parse_args()
    raw=ROM.read_bytes();assert H(raw)==Base.Lifetime.CURRENT
    if args.stage is None:
        result=qualify(raw);assert not OUT.exists()
        OUT.parent.mkdir(parents=True,exist_ok=True)
        with OUT.open('w',encoding='utf-8',newline='\n')as stream:
            json.dump(result,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        print('LEASE_POINTER_CHECKPOINT '+json.dumps(dict(passed=False,named_closures_passed=True,
            global_all_owner_07EE_exclusion=False,source_SHA256=H(Path(__file__).read_bytes()),
            output=str(OUT),SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,bindings=len(result['bindings']))),flush=True)
        return
    w,b=symbols();result=zelda(raw,b)if args.stage=='zelda'else descriptor_domains(raw,b)if args.stage=='descriptor'else native_tables(raw,b)
    summary=dict(stage=args.stage,passed=result['passed'],result_SHA256=H(json.dumps(result,sort_keys=True).encode()))
    if args.stage=='zelda':summary.update(heads=result['reached_official_heads'],roots=len(result['all36_descriptor_roots']),
        selector_states=result['selector_state_count'],indirect_readers=len(result['actual_indirect_readers']))
    elif args.stage=='native':summary.update(native_records=len(result['left_records'])+len(result['right_records']))
    else:summary.update(paired_tables=len(result['current_immutable_paired_table_candidates']),
        relocated_roots=len(result['actual_relocations']['roots']),publications=len(result['current_publication_census']['current_raw_publications']))
    print('LEASE_POINTER_STAGE '+json.dumps(summary,separators=(',',':')),flush=True)


if __name__=='__main__':main()
