"""Bounded Task11 continuation plan; no changed schedule executes.

The untouched current public GetAreaMusic leaf is checked in an explicit
mapper fixture. The proposed32-byte render rewrite remains source-only.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from itertools import product
import argparse,json,zipfile,re
from py65.devices.mpu6502 import MPU
from py65.assembler import Assembler
from py65.disassembler import Disassembler
import study_card_music_lead_1215 as Frozen

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_BPL_plan_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
H=lambda b:sha256(b).hexdigest()
CODE_AT=16+3*8192+0x162c
PTR_AT=CODE_AT-0x3f0
BEFORE=Frozen.OLD[:32]
AFTER=Frozen.NEW[:14]+bytes.fromhex('1025')+Frozen.NEW[16:32]
FIELDS=dict(OperMode=0x771,AltEntranceControl=0x757,PlayerEntranceCtrl=0x713,
    AreaType=0x753,CloudTypeOverride=0x746,AreaMusicQueue=0x101)


def save(path,value):
    old=path.read_bytes();text=old.decode();decoder=json.JSONDecoder();at=text.index('{')+1;found=False
    while True:
        while text[at].isspace():at+=1
        if text[at]=='}':break
        key,end=decoder.raw_decode(text,at);at=end
        while text[at].isspace():at+=1
        assert text[at]==':';at+=1
        while text[at].isspace():at+=1
        _,end=decoder.raw_decode(text,at)
        if key==KEY:text=text[:at]+json.dumps(value,separators=(',',':'))+text[end:];found=True;break
        at=end
        while text[at].isspace():at+=1
        if text[at]==',':at+=1
        else:assert text[at]=='}'
    if not found:
        end=text.rfind('}');text=text[:end]+(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(value,separators=(',',':'))+text[end:]
    a,b=json.loads(old),json.loads(text)
    assert{k:v for k,v in a.items()if k!=KEY}=={k:v for k,v in b.items()if k!=KEY}
    temp=path.with_name('receipt.bpl.tmp');temp.write_text(text)
    assert path.read_bytes()==old;temp.replace(path)


def local_records(raw):
    assert H(raw)==PIN and len(BEFORE)==len(AFTER)==32
    assert raw[CODE_AT:CODE_AT+32]==BEFORE and raw[PTR_AT:PTR_AT+2]==bytes.fromhex('3bb6')
    assert raw[CODE_AT+32:CODE_AT+34]==bytes.fromhex('8760')
    assert bytes(Assembler(MPU()).assemble('BPL $B661',pc=0xb63a))==AFTER[14:16]==bytes.fromhex('1025')
    return(dict(offset=CODE_AT,before=BEFORE,after=AFTER,role='Exactly32-byte Task11/12 continuation envelope'),
        dict(offset=PTR_AT,before=bytes.fromhex('3b'),after=bytes.fromhex('3c'),role='ExistingTask12 table-pointer low byte'))


def apply(raw,records,reverse=False):
    image=bytearray(raw)
    for r in records:
        a,b=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert image[at:at+len(a)]==a;image[at:at+len(a)]=b
    return bytes(image)


class MapperBus(list):
    """Read-only current PRG plus explicit original RAM SMC/mapper semantics."""
    def __init__(self,raw):
        super().__init__([0]*65536);self.raw=raw;self.tags=[0xfe,0x83,0xe1,0xff];self.writes=[]
    def __getitem__(self,i):
        if isinstance(i,int)and i>=0x8000:
            return self.raw[16+(self.tags[(i-0x8000)//8192]&127)*8192+(i&8191)]
        if isinstance(i,int):assert not 0x2000<=i<=0x5130,('Unexpected I/O read',hex(i))
        return list.__getitem__(self,i)
    def __setitem__(self,i,v):
        if isinstance(i,int):
            assert i<0x8000,('Unexpected PRG write',hex(i))
            if 0x2000<=i<=0x5130:assert i==0x5115,('Unexpected PPU/APU/mapper access',hex(i))
            self.writes.append((i,v&255))
            if i==0x5115:assert v&128;self.tags[1]=v
        return list.__setitem__(self,i,v)


def leaf_domain(raw):
    m=MapperBus(raw);smc=raw[8208:8241]
    assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    outcomes=Counter();cycles=Counter();fetch=set();indices=set();inputs=sha256();cases=0
    table=raw[16+126*8192+0xd85:16+126*8192+0xd8b];assert table==bytes.fromhex('020104081020')
    # These are exact predicate classes, not a claim that256^4 tuples ran.
    # Alt tests equality2; entrance tests equality6/7; cloud tests zero/nonzero.
    # Native area fields are independently proved0..3 below.
    for mode,area,alt,entry,cloud,p in product(range(4),range(4),(0,2),(0,6,7),(0,3),range(256)):
        list.__setitem__(m,slice(0x15a,0x17b),smc)
        values=(mode,alt,entry,area,cloud,0x80)
        for address,value in zip(FIELDS.values(),values):list.__setitem__(m,address,value)
        list.__setitem__(m,0x145,0x83);m.tags=[0xfe,0x83,0xe1,0xff];m.writes.clear()
        c=MPU(memory=m,pc=0x8d8b);c.a,c.x,c.y,c.p,c.sp=p,p^0xaa,p^0x55,p,224
        incoming_x=c.x;c.stPushWord(0x5aff);m.writes.clear()
        for _ in range(256):
            if(c.pc,c.sp)==(0x5b00,224):break
            bank=m.tags[(c.pc-0x8000)//8192]&127 if c.pc>=0x8000 else-1
            fetch.add((bank,c.pc))
            if c.pc==0xbf9e:assert bank==8 and 0<=c.y<6;indices.add(c.y)
            assert m[c.pc];c.step()
        else:raise AssertionError(('GetAreaMusic instruction bound',hex(c.pc)))
        expected=0 if mode==0 else table[5 if alt!=2 and entry in(6,7) else 4 if cloud else area]
        assert c.a==expected and not c.p&128 and bool(c.p&2)==(expected==0)
        assert c.x==incoming_x and c.a==m[0x7ff5]and c.p==m[0x7ff4]
        assert m[0x145]==0x83 and m.tags==[0xfe,0x83,0xe1,0xff]
        assert[(a,v)for a,v in m.writes if 0x2000<=a<=0x5130]==[(0x5115,0x88),(0x5115,0x83)]
        queue=[v for a,v in m.writes if a==0x101]
        assert queue==([]if mode==0 else[expected])
        assert m[0x101]==(0x80 if mode==0 else expected)
        outcomes[c.a,bool(c.p&128),bool(c.p&2)]+=1;cycles[c.processorCycles]+=1;cases+=1
        inputs.update(bytes((mode,area,alt,entry,cloud,p,c.a,c.p)))
    assert cases==49152 and indices==set(range(6))
    # The unmodified installed producer's masked prefix is run only up to its
    # AreaType store, without CHR publication or any gameplay schedule.
    area_prefix=bytes.fromhex('29600a2a2a2a8d5307')
    at=16+126*8192+0xa41;assert raw[at:at+len(area_prefix)]==area_prefix
    area_results=Counter()
    for a,p in product(range(256),(0,255)):
        c=MPU(memory=m,pc=0x8a41);c.a,c.p=a,p
        for _ in range(7):
            if c.pc==0x8a4a:break
            c.step()
        assert c.pc==0x8a4a and m[0x753]==(a>>5)&3;area_results[m[0x753]]+=1
    return dict(passed=True,cases=cases,all256_incoming_P=True,all256_incoming_A=True,
        return_A_domain=sorted({a for a,n,z in outcomes}),return_N_domain=[False],
        outcomes=[dict(A=a,N=n,Z=z,cases=count)for(a,n,z),count in sorted(outcomes.items())],
        source_cycles=dict(sorted(cycles.items())),table_read_indices=sorted(indices),
        fetched_instruction_heads=[dict(physical_PRG=b,PC=f'{pc:04X}')for b,pc in sorted(fetch)],
        case_digest=inputs.hexdigest(),all_returns_real_RTS=True,actual_mapper_restore=True,
        original_SMC_load=dict(file_offset=8208,bytes=33,SHA256=H(smc)),
        AreaType_producer=dict(cases=512,masked_all256_inputs_and_both_carry_states=True,
            result_counts=dict(area_results),PC='126:8A41..<8A4A',hex=area_prefix.hex()),
        branch_partition_domain=dict(OperMode='0..3; zero/title and nonzero select identical code',
            AltEntranceControl='All256 values partition into2 andnot2',
            PlayerEntranceCtrl='All256 values partition into6,7,other; legitimate header values0..7',
            CloudTypeOverride='All256 values partition intozero andnonzero',AreaType='0..3 from exact masked producer'),
        scope='Only untouched GetAreaMusic public leaf plus native AreaType mask prefix execute. Fixture setup is explicit; no menu/lives/Main/NMI/changed scheduling or song playback executes.')


def static_bindings(raw):
    spans=(
        (126,0x8d85,'020104081020','Complete six-value MusicSelectData'),
        (126,0x8d8b,'8d6a01a96f8d6c01a9bf8d6d01a9884caa94','Public fixed thunk selects exactbank8 BF6F'),
        (126,0x9495,'8df57f08688df47fadf57f60adf47f48adf57f2860205a014ca194','Capture A/P, originalFarCall and real restoration'),
        (8,0xbf6f,'207bbf209594a9008df67f60ad7107f024ad5707c902f00da005ad1307c906f00ec907f00aac5307ad4607f002a004b9858d8d010160','Complete bank8 wrapper/core; only definedfields and six-entry ROMtable can affect returnA/N'),
        (126,0x8a41,'29600a2a2a2a8d5307','AreaType is exactly pointerbits5/6'),
        (126,0x8746,'8d6a01a91e8d6c01a9b28d6d01a9834c5a01','Actual far screen-routine caller maps physicalPRG3'))
    rows=[]
    for bank,pc,text,meaning in spans:
        b=bytes.fromhex(text);at=16+bank*8192+(pc&8191);assert raw[at:at+len(b)]==b
        rows.append(dict(physical_PRG=bank,PC=f'{pc:04X}',bytes=len(b),SHA256=H(b),hex=text,meaning=meaning))
    # Exact current native header masks. These are independent of the source
    # campaign's world labels and of the high/low area-number routing tables.
    native_header=raw[16+2*8192:16+2*8192+145]
    assert native_header.startswith(bytes.fromhex('ad550720418a'))
    assert bytes.fromhex('29384a4a4a8d1307')in native_header
    assert bytes.fromhex('29c0182a2a2ac903d0058d4607a9008d3607')in native_header
    refs={}
    labels=('GetAlternatePalette1','SetVRAMAddr_B','DrawTitleScreen','WriteTopScore')
    for path in(ROOT/'src').rglob('*.s'):
        text=path.read_text(encoding='utf-8-sig')
        for line_no,line in enumerate(text.splitlines(),1):
            for label in labels:
                if re.search(r'\b'+label+r'\b',line):
                    refs.setdefault(label,[]).append(dict(path=path.relative_to(ROOT).as_posix(),line=line_no,text=line.strip()))
    assert all(r['path']=='src/screen_render.s'for values in refs.values()for r in values)
    sources=('src/mmc5.s','src/bill_native_rare.s','src/common.s','src/level_tiles.s',
        'src/game.s','src/screen_render.s','src/crossover_helpers.s','inc/constants.inc',
        'tools/audit/study_card_music_lead_1215.py')
    return dict(exact_installed_spans=rows,native_header=dict(physical_PRG=2,PC='A000',bytes=145,SHA256=H(native_header)),
        source_bindings={p:H((ROOT/p).read_bytes())for p in sources},source_named_entry_references=refs,
        input_reader_closure='The complete BF7B..BFA5 core reads only OperMode, AltEntranceControl, PlayerEntranceCtrl, AreaType, CloudTypeOverride and MusicSelectData[Y]. Mode0 exits immediately withA0. Nonzero mode forcesY5 for entrance6/7 unlessAlt2; otherwiseY=AreaType or4 for nonzeroCloud. AllY0..5 haveNclear. The actual fixed/SMC transport restores capturedP, includingN; it adds no song-selection predicate.',
        render_entry_scope='Current authored native15-entry task table, genuine A3 mapping, all named source entry references and internal palette-store branch are bound. This is a normal initialized native caller closure; arbitrary/corrupted indirect execution or whole publicABI/interrupt qualification is not claimed.')


def campaign_headers():
    result={}
    for game in('smb2j','smbann'):
        p=ROOT/'docs/qa/checkpoints/2026-10-31'/(game+'-campaign-reference-v1')/'source-reference.zip'
        member='build/'+game+'-campaign-audit-1031-v1/source-audit.json'
        # Read precisely one frozen metadata member in memory; no extraction.
        with zipfile.ZipFile(p)as z:payload=z.read(member)
        q=json.loads(payload);assert q['passed']
        domains=Counter()
        for r in q['routes']:
            pointer=r['area_pointer'];header=r['terrain']['header'];assert len(header)==2
            area=(pointer>>5)&3;entry=(header[0]>>3)&7;cloud=3 if header[1]>>6==3 else 0
            assert area in range(4)and entry in range(8)
            domains[area,entry,cloud]+=1
        result[game]=dict(archive=str(p.relative_to(ROOT)),archive_SHA256=H(p.read_bytes()),
            metadata_member=member,metadata_SHA256=H(payload),retained_routes=len(q['routes']),
            area_domain=sorted({a for a,e,c in domains}),entry_domain=sorted({e for a,e,c in domains}),
            cloud_domain=sorted({c for a,e,c in domains}),
            scope='Original frozen campaign header metadata only, not a claim that this campaign is admitted or executed onAEC2. Every possible native interpretation of these headers is inside the stronger proven return-domain classes; alternateentrance is covered for all256 values.')
    return result


def plan(raw):
    records=local_records(raw);candidate=apply(raw,records);assert apply(candidate,records,True)==raw
    touched={i for i,(a,b)in enumerate(zip(raw,candidate))if a!=b}
    assert touched<={*range(CODE_AT,CODE_AT+32),PTR_AT}
    assert candidate[CODE_AT+32:CODE_AT+34]==raw[CODE_AT+32:CODE_AT+34]==bytes.fromhex('8760')
    table_at=16+3*8192+0x1224
    oldtable=raw[table_at:table_at+30];newtable=candidate[table_at:table_at+30]
    heads=lambda b:[int.from_bytes(b[i:i+2],'little')for i in range(0,len(b),2)]
    a,b=heads(oldtable),heads(newtable)
    assert len(a)==15 and a[11]==b[11]==0xb62c and a[12]==0xb63b and b[12]==0xb63c
    assert a[14]==b[14]==0xb645 and[a[i]for i in range(15)if i!=12]==[b[i]for i in range(15)if i!=12]
    # Decode only; the changed code is never executed.
    mem=[0]*65536;mem[0xb62c:0xb64e]=candidate[CODE_AT:CODE_AT+34];d=Disassembler(MPU(memory=mem))
    instructions=[];pc=0xb62c
    while pc<0xb64e:
        size,line=d.instruction_at(pc);instructions.append(dict(PC=f'{pc:04X}',hex=bytes(mem[pc:pc+size]).hex(),instruction=line));pc+=size
    assert pc==0xb64e
    return dict(passed=True,candidate_SHA256=H(candidate),exact_inverse_SHA256=H(raw),
        records=[dict(offset=r['offset'],before=r['before'].hex(),after=r['after'].hex(),role=r['role'])for r in records],
        budget=dict(render_source_bytes=32,existing_pointer_low_byte=1,new_allocation=0,
            preserved_trailing_literal='B64C=87/B64D=60',no_adjacent_space_inferred=True),
        original_dispatch_table=dict(physical_PRG=3,PC='B224',entries=a,SHA256=H(oldtable)),
        candidate_dispatch_table=dict(entries=b,SHA256=H(newtable)),decoded_plan=instructions,
        typed_entries=dict(Task11='B62C -> actualGetAreaMusic -> BPLB661 -> incrementScreenRoutineTask only',
            Task12='Existingtable lowbyte3B->3C; mode0/title path and gameplaymode advance stay separate',
            WriteTopScore='B645 remains literal entry; sharedtail changes8791->8794 as in rejected predecessor'),
        source_reader_closure='Native table dispatch11/12/14 and internal palette-store branch are bound above. Original authored source names these entries only in screen_render.s. No source/data range is retired or reallocated. Full publicreturn, interrupt and changedschedule qualification remain open.',
        status='Assembled source plan only. Actualpublicleaf Nclear proves BPLtaken for its full legitimate return domain, includingtitleA0. No changedschedule, extra tick, timing/song assertion, native qualification or installation.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==PIN
    q=dict(passed=False,input_SHA256=PIN,source_SHA256=H(Path(__file__).read_bytes()),
        frozen_predecessor_SHA256=H(Path(Frozen.__file__).read_bytes()),source_only=True,
        changed_schedule_executed=False,ROM_files=0,ROM_modified=False,Mesen=False,new_allocation=False)
    q['public_return_domain']=leaf_domain(raw);q['plan']=plan(raw)
    q['static_bindings']=static_bindings(raw);q['campaign_header_domains']=campaign_headers()
    q['passed']=True;assert H(rom.read_bytes())==PIN
    save(a.output/'receipt.json',q)
    print('TASK11_BPL_PLAN',q['passed'],q['public_return_domain']['cases'],q['public_return_domain']['return_A_domain'],q['plan']['candidate_SHA256'],flush=True)


if __name__=='__main__':main()
