"""Current physical-reader proof for Sonic's transient PointRead outputs.

Fresh instruction graphs and initialized pointer producers, not historical
NMI samples or an arbitrary-pointer claim. No CPU replay or output writer.
"""
from hashlib import sha256
from pathlib import Path
import json

from py65.devices.mpu6502 import MPU
import compose_shared_sonic_point_read_1204 as C
import check_shared_ff_body_readers_1203 as Readers
import check_shared_wwf_normal_video_1203 as Video
import check_shared_ff_gate_protocol_1203 as Protocol
import compose_shared_nmi_admission_1130 as Admission
import check_sonic_shared_audio_1110 as SonicAudio

ROOT=C.ROOT;H=C.H
READS={'LDA','LDX','LDY','CMP','CPX','CPY','AND','ORA','EOR','ADC','SBC','BIT','ASL','LSR','ROL','ROR','INC','DEC'}
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
SIZES=Video.SIZES
ALIASES=((0x6104,0x6116),(0x8104,0x8116),(0xa104,0xa116),(0xc104,0xc116),(0xe104,0xe116))


def get(raw,bank,pc,n):
    at=16+(bank&127)*8192+(pc&8191);return raw[at:at+n]


def overlaps(mode,value,lo=0xc104,hi=0xc116):
    if mode not in('abs','abx','aby'):return False
    return value<hi and value+(255 if mode!='abs'else 0)>=lo


def vanilla(raw):
    # The Sonic fallback maps physical5 A-ROM and invokes this exact root.
    todo=[(0xaa23,None,None,None,None)];seen=set();heads={};calls=[]
    while todo:
        pc,a,c,z,n=todo.pop();key=pc,a,c,z,n
        if key in seen:continue
        seen.add(key);assert len(seen)<20000
        assert 0xa000<=pc<0xc000,('Vanilla external code obligation',hex(pc))
        op=get(raw,5,pc,1)[0];mn,mode=MPU.disassemble[op]
        assert mn not in('???','BRK')and mode in SIZES,(hex(pc),op,mn,mode)
        size=SIZES[mode];code=get(raw,5,pc,size);v=int.from_bytes(code[1:],'little')if size>1 else None
        heads[pc]=(mn,mode,v,code.hex())
        def add(dest,aa=a,cc=c,zz=z,nn=n):todo.append((dest,aa,cc,zz,nn))
        if mn in('RTS','RTI'):continue
        if mn=='JMP':assert mode=='abs';add(v);continue
        if mn=='JSR':calls.append((pc,v));add(v);add(pc+size,None,None,None,None);continue
        if mode=='rel':
            decision={'BEQ':z,'BNE':None if z is None else not z,'BMI':n,'BPL':None if n is None else not n,
                'BCS':c,'BCC':None if c is None else not c}.get(mn)
            if decision is not False:add((pc+2+(v if v<128 else v-256))&65535)
            if decision is not True:add(pc+size)
            continue
        if mn=='LDA':
            a=v if mode=='imm'else 1 if mode=='abs'and v==0x771 else 43 if mode=='abs'and v==0x6002 else None
            z=None if a is None else a==0;n=None if a is None else bool(a&128)
        elif mn in('LDX','LDY'):z=v==0 if mode=='imm'else None;n=bool(v&128)if mode=='imm'else None
        elif mn in('AND','ORA','EOR'):
            a=(a&v if mn=='AND'else a|v if mn=='ORA'else a^v)if mode=='imm'and a is not None else None
            z=None if a is None else a==0;n=None if a is None else bool(a&128)
        elif mn=='CMP':
            if mode=='imm'and a is not None:c=a>=v;z=a==v;n=bool((a-v)&128)
            else:c=z=n=None
        elif mn in('ADC','SBC'):a=c=z=n=None
        elif mn in('CPX','CPY'):c=z=n=None
        elif mn in('ASL','LSR','ROL','ROR'):
            if mode=='acc':a=None
            c=z=n=None
        elif mn in('PLA','TXA','TYA'):a=z=n=None
        elif mn in('TAX','TAY'):z=None if a is None else a==0;n=None if a is None else bool(a&128)
        elif mn in('INX','DEX','INY','DEY','INC','DEC','TSX'):z=n=None
        elif mn=='BIT':z=n=None
        elif mn=='PLP':c=z=n=None
        elif mn=='CLC':c=False
        elif mn=='SEC':c=True
        add(pc+size,a,c,z,n)
    direct=[];indirect=[];pointer_writers=[];mapper=[];dmc=[];status=[]
    for pc,(mn,mode,v,encoded)in heads.items():
        if mn in READS and mode not in('imm','imp','acc'):
            if mode in('inx','iny','ind'):indirect.append((pc,mn,mode,v))
            elif overlaps(mode,v):direct.append((pc,mn,mode,v))
        if mn in WRITES and mode!='acc':
            assert mode not in('inx','iny','ind')
            if v in(0xda,0xdb):pointer_writers.append((pc,mn,mode,v))
            if v in(0x5113,0x5115,0x5116,0x5117):mapper.append((pc,mn,v))
            if v in(0x4012,0x4013):dmc.append((pc,mn,mode,v))
            if v==0x4015:
                before=get(raw,5,pc-2,2)
                assert before[0]=={'STA':0xa9,'STX':0xa2,'STY':0xa0}.get(mn)and not before[1]&0x10,('DMC-enable producer',hex(pc),mn,before.hex())
                status.append((pc,before[1]))
    assert not direct and not mapper and not dmc
    assert indirect and all(mn=='LDA'and mode=='iny'and v==0xda for pc,mn,mode,v in indirect)
    assert len(pointer_writers)==2 and all(mn=='STA'and mode=='zpg'for _,mn,mode,_ in pointer_writers)
    # Actual immutable offset/header bytes are the only MusicData producers.
    header=0xb0ba;offsets=get(raw,5,header,49);records=[]
    for y,offset in enumerate(offsets,1):
        target=header+offset;value=int.from_bytes(get(raw,5,target+1,2),'little')
        assert 0xa000<=value and value+255<0xc000,(y,hex(target),hex(value))
        records.append((y,offset,value))
    for pc,mn,mode,v in pointer_writers:
        code=get(raw,5,pc-3,5)
        assert code[0]==0xb9 and int.from_bytes(code[1:3],'little')==header+(1 if v==0xda else 2)
        assert code[3:]==bytes((0x85,v))
    source=(ROOT/'src/music_drivers/vanilla_music.s').read_text()
    assert source.count('sta MusicDataLow')==source.count('sta MusicDataHigh')==1
    assert 'lda MusicHeaderData+1,y\n        sta MusicDataLow'in source
    assert 'lda MusicHeaderData+2,y\n        sta MusicDataHigh'in source
    assert 'cmp #$01' in source and 'cpy #$32'in source and 'ldy #$11'in source
    return dict(passed=True,selected=43,OperMode=1,official_heads=len(heads),abstract_states=len(seen),
        C104_C115_direct_or_any256_indexed_readers=direct,indirect_readers=indirect,
        only_initialized_pointer_producers=pointer_writers,actual49_header_offset_and_pointer_roots=records,
        anybyte_Y_pointer_upper_exclusive=max(v+256 for _,_,v in records),
        PRG_or_lowerRAM_mapper_writers=mapper,
        DMC_address_or_length_writers=dmc,only_4015_enable_values=status,
        code_graph_SHA256=H(json.dumps(sorted((pc,*q)for pc,q in heads.items()),separators=(',',':')).encode()),
        source_scope='Initialized original event/area/ground headers: event indexes1..8, area9..16, ground17..49; channel offsets are bytes. No corrupt MusicData pointer or arbitrary SoundTest inner-driver actor call.',
        native_queue_note='Native SoundEngine reads CPU0104/0105 queues. Those internal CPU bytes are not physicalWRAM2 offsets0104/0105 (which appear asC104/C105 at the query).'),heads


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    assert H(Path(C.__file__).read_bytes())=='7fdca0d27cee9b20482f725aec0a6465b252f0282c68f7e762872a6397c899ef'
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    # Normal+busy native video is re-derived on the actual current bytes.
    video,vp=Readers.graph(Video,raw,'seen');vh=video.pop('_heads')
    assert video['VRAM_no_C_remap_and_all_external_entries_C116']
    assert video['mapper_owned_video_windows']['temporaryC']==[70,93,116,117]
    assert not any(q['operand']==0x5113 for q in video['writers'])
    direct=[];indirect=[]
    for(bank,pc),(mn,mode,encoded)in vh.items():
        code=bytes.fromhex(encoded);v=int.from_bytes(code[1:],'little')if len(code)>1 else None
        assert get(raw,bank,pc,len(code))==get(image,bank,pc,len(code))
        if mn not in READS or mode in('imm','imp','acc'):continue
        if mode in('inx','iny','ind'):
            assert mn=='LDA'and mode=='iny'and v==0
            assert bank==116 or bank==126 and 0x8044<=pc<0x8092
            indirect.append((bank,pc,mn,mode,v))
        elif overlaps(mode,v):
            assert bank in(70,93,116,117)and 0xc000<=pc<0xe000
            direct.append((bank,pc,mn,mode,v,'C-window is executing this nativeROM bank'))
    native,ah=vanilla(raw)
    for pc,(mn,mode,v,code)in ah.items():assert get(raw,5,pc,len(bytes.fromhex(code)))==get(image,5,pc,len(bytes.fromhex(code)))
    irq=get(raw,126,0x8000,68)
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    irqrows=Protocol.instructions(irq,0x8000)
    assert all(mode not in('inx','iny','ind')and not overlaps(mode,v)for _,_,mode,v,_ in irqrows)
    # Exact selected43 audio selector, including previous25 full fallback.
    for at,old,new,label in Admission.changes():assert raw[at:at+len(new)]==image[at:at+len(new)]==new
    audio= SonicAudio.Asm.assemble(SonicAudio.SOURCE.read_text(),{'AUDIO':(SonicAudio.START,SonicAudio.END-SonicAudio.START)})['images']['AUDIO']
    assert get(raw,63,0xb53b,len(audio))==get(image,63,0xb53b,len(audio))==audio
    assert get(raw,127,0xf0d8,22)==bytes.fromhex('a9008d1550ad450148a9858d15512023aa688d155160')
    assert get(raw,63,0xb433,12)==bytes.fromhex('ad7107f00ead0260c902d007')
    # Before the full gate maps C=E0, selected43 rejects the owning29 arm.
    cold=get(raw,96,0xb632,20)
    assert cold==bytes.fromhex('ad0260c91dd00bade85f2907c906b00238601860')
    assert get(raw,96,0xbcbc,12)==bytes.fromhex('489848ada17d482032b69028')
    assert get(raw,96,0xbcf0,11)==bytes.fromhex('a9de48a99e48a9e04cc580')
    # Current B600 wrapper's exact return-frame peeks are CPU stack bytes.
    wrapper=get(raw,63,0xb600,54)
    assert wrapper[-11:]==bytes.fromhex('a9dd48a99348a9d24cc580')
    assert bytes.fromhex('bd0501')in wrapper and bytes.fromhex('bd0401')in wrapper
    # Full C82 source is byte-bridged, not replayed as a historical result.
    proof=ROOT/'docs/qa/shared-ff-frame-cache-funding-source-1203.json'
    funding=json.loads(proof.read_bytes());row=funding['previous25_retirement']['C82']
    code=get(raw,82,row['start'],row['bytes']);assert H(code)==row['SHA256']and len(code)==558
    ops=Protocol.instructions(code,row['start']);assert not any(mode in('inx','iny','ind')for _,_,mode,_,_ in ops)
    assert not any(mn in WRITES and v==0x5113 for _,mn,mode,v,_ in ops)
    assert get(raw,82,0xddb4,10)==bytes.fromhex('ad0260c919f0034cbade')
    assert get(raw,82,0xdeba,16)==bytes.fromhex('688da17da9b448a94748ada17d4cc580')
    # Native Crestore maps old2 only immediately before returning to B448.
    assert get(raw,126,0x80c5,4)==bytes.fromhex('8d165160')
    leaves=[]
    for leaf in funding['previous25_retirement']['retire_leaves']:
        blob=bytes.fromhex(leaf['bytes'])
        assert get(raw,leaf['bank'],leaf['PC'],len(blob))==get(image,leaf['bank'],leaf['PC'],len(blob))==blob
        for pc,mn,mode,v,encoded in Protocol.instructions(blob,leaf['PC']):
            assert mode not in('inx','iny','ind')and not overlaps(mode,v)
            assert not(mn in WRITES and v in(0x5113,0x5116))
        leaves.append(leaf)
    paths=[Path(m.__file__)for m in(C,Readers,Video,Protocol,Admission,SonicAudio,SonicAudio.Asm)]
    paths += [Path(__file__),SonicAudio.SOURCE,ROOT/'src/music_drivers/vanilla_music.s',
              ROOT/'src/sound_test.s',ROOT/'src/reset.s',proof]
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),source_CPU_only=True,CPU_cases=0,
        physical_transient_output_half_open=[0x104,0x116],logical_aliases=ALIASES,
        vanilla_Sonic_audio=native,normal_and_busy_video=video,
        video_derived_AST_SHA256=vp,video_C_numeric_aliases_bound_to_ROM=direct,video_indirect_readers=indirect,
        IRQ=dict(bytes=68,SHA256=H(irq),no_indirect_or_private_output_readers=True),
        previous25_full_gate=dict(C82_code_SHA256=H(code),official_heads=len(ops),
            native_selector_cold_bytes=cold.hex(),C82_Selected43_rejects_to_foreign=True,
            actual_unchanged_retirement_leaves=leaves,
            invariant='C82 executes with C=ROM82; its selected43 reject restores oldC only at80C5 immediately before nativeBF:B448. Retire25 cancellation leaves use nativeROM/globalSRAM, no Sonic live workspace or HostMain/Point invocation.'),
        mapping_contract='At coherent Point cuts A=private3 and C=private2, lowerSRAMbank0. Native wrappers map A only to ROM63/5/62 or restore3; normal video maps C to ROM70/93/116/117, retirement uses ROM82/74. E is ROM. Native13 VRAM indirect reads run with C116. Therefore no supported mapped consumer resolves to physicalRAM2:0104..<0116.',
        admitted_scope='Initialized selected43 Sonic/SuperSonic world/native-frame Shape/Sweep ancestry and normal-ready public world callbacks; original nonnested IRQ/NMI and valid channel/VRAM/descriptor pointers. Menu8 SoundTest inner-driver plus a hand-built Shape call, arbitrary indirect pointers, forged bank/shadow state and nested-NMI overrun are excluded.',
        no_historical_execution_relabeling=True,ROM_files=0,Mesen=False,
        bindings={p.resolve().relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    q=qualify(C.ROM.read_bytes())
    print('SONIC_POINT_ASYNC '+json.dumps(dict(passed=True,audio_heads=q['vanilla_Sonic_audio']['official_heads'],
        video_heads=q['normal_and_busy_video']['reached_official_instruction_heads'],
        audio_indirect=len(q['vanilla_Sonic_audio']['indirect_readers']),video_indirect=len(q['video_indirect_readers']),
        bindings=len(q['bindings']),source_SHA256=H(Path(__file__).read_bytes())),separators=(',',':')),flush=True)
