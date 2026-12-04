"""Finite read-only $07EE allocation audit; deliberately fails closed.

This inventories existing allocations and source-bound consumers. It does not
reserve RAM, implement a lease, execute a CPU, or certify an unresolved
imported pointer merely because its ordinary data is expected to be ROM.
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
import check_shared_ff_auth_lifetime_1203 as Lifetime
import check_shared_ff_body_readers_1203 as Readers
import check_shared_ff_window_writers_1203 as Writers
import check_shared_wwf_proxy_stack_1203 as Pointers
from sonic_sms_relocated_core_1110 import expression

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/ff-lease-ram-source-1203/receipt.json'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda q:sha256(q).hexdigest()
ADDRESS=0x07ee
OPS={'lda','ldx','ldy','sta','stx','sty','adc','sbc','and','ora','eor',
     'cmp','cpx','cpy','bit','asl','lsr','rol','ror','inc','dec'}
LINE=re.compile(r'^\s*(?:[\w.@]*:\s*)?([a-z]{3})\s+(.*)$',re.I)


def metadata(bundle):
    records=[]
    for key,seg in bundle['segs'].items():
        if seg.get('type')!='rw':continue
        lo=int(seg['start'],0);hi=lo+int(seg['size'],0)
        if lo<0x800 and hi>0x700:
            records.append(dict(key=key,name=seg['name'],start=lo,end_exclusive=hi))
    assert records and all(q['end_exclusive']==0x7eb for q in records),records
    syms=bundle['syms'];pending=int(syms['SmFreezePalettePending']['val'],0)
    assert pending==0x7ea
    freeze=(ROOT/'src/samus_freeze_render.s').read_text()
    assert 'SmFreezePalettePacket: .res 7' in freeze
    assert 'SmFreezePalettePending: .res 1' in freeze
    assert all(not(q['start']<=ADDRESS<q['end_exclusive'])for q in records)
    return dict(passed=True,native_BSS_records=records,last_allocated_byte=pending,
        linker_unallocated_half_open=[0x7eb,0x800],proposed_byte=ADDRESS,
        optional_adjacent_byte=0x7ef,reservation_implemented=False,
        Metroid_comment='The EC/ED comment does not establish page07 ownership. The actual imported audio uses zero-page EC/ED; these are different CPU addresses.')


def native_arrays(bundle,bindings):
    defs={k:int(v['val'],0)for k,v in bundle['syms'].items()}
    # Existing native producer/loop bounds, not arbitrary-index equivalence.
    limits={'ScoreAndCoinDisplay':15,'DisplayDigits':24,'OnscreenPlayerInfo':6,
      'OffscreenPlayerInfo':6,'EnemyVerticalFlip':5,'EnemyIntervalTimer':6,
      'EnemyFrameTimer':6,'ScreenEdge_X_Pos':1,'ScreenEdge_PageLoc':1,
      'PseudoRandomBitReg':8,'PseudoRandomBitReg+1':7,'PseudoRandomBitReg+2':6,
      'Timers':0x22,'AreaObjectLength':2,'AreaObjOffsetBuffer':2,
      'MushroomLedgeHalfLen':2,'ObjectVerticalFlip':6,'BubbleMetasprite':2,
      'FirebarSpinDirection':5,'TopScoreDisplay':5,'PlayerScoreDisplay':5,
      'SmFreezePalettePacket':9,'SmFreezePalettePacket+3':2,
      'MUSIC_MEMORY_START':defs['MUSIC_MEMORY_END']-defs['MUSIC_MEMORY_START']-1,
      '$06fa':6}
    paths=sorted(set(Path(ROOT/'src').rglob('*.s'))|set(Path(ROOT/'src').rglob('*.inc'))|
                 set(Path(ROOT/'tools/reference').glob('*.s')))
    rows=[];bases=Counter()
    for path in paths:
        text=path.read_text();local=[]
        for ln,line in enumerate(text.splitlines(),1):
            m=LINE.match(line.split(';',1)[0])
            if not m or m[1].lower()not in OPS:continue
            arg=m[2].strip();index=re.match(r'^(?:a:|z:)?(.+?),\s*([xy])$',arg,re.I)
            if arg.startswith('#')or '('in arg:continue
            expr=(index[1]if index else arg).replace('::','').strip()
            try:base=expression(expr,defs)
            except (ValueError,KeyError,TypeError,SyntaxError,NameError,AssertionError):continue
            if not(0<=base<0x2000):continue
            physical=base&0x7ff
            if not physical<=ADDRESS<=physical+(255 if index else 0):continue
            assert index and expr in limits,(str(path),ln,m[1],arg,base)
            maximum=limits[expr];endpoint=physical+maximum
            assert endpoint<ADDRESS,(str(path),ln,expr,endpoint)
            scope='Existing source producer/loop bound'
            if expr=='Timers'and path.name in('mario_source.s','roster_weapons.s'):
                scope='Scoped immutable ROM Timers table, not the native global Timers alias'
                symbol='MarioSourceAnimation::Timers'if path.name=='mario_source.s'else'BillLaserSpacingParameters::Timers'
                assert int(bundle['syms'][symbol]['val'],0)>=0x8000
            local.append(dict(path=path.relative_to(ROOT).as_posix(),line=ln,op=m[1],operand=arg,
                conservative_global_base=base,maximum_index=maximum,maximum_native_address=endpoint,scope=scope))
            bases[expr]+=1
        if local:bindings[path.resolve().as_posix()]=H(path.read_bytes());rows+=local
    assert len(bases)==25 and max(q['maximum_native_address']for q in rows)==0x7e9
    source=(ROOT/'src/samus_freeze_render.s').read_text()
    assert 'ldx #9\nClear:\n  sta SmFreezePalettePacket,x\n  dex\n  bpl Clear' in source
    memory=(ROOT/'src/memory.s').read_text()
    assert 'RESERVE PseudoRandomBitReg, 9' in memory
    assert 'RESERVE EnemyIntervalTimer, 7' in memory
    return dict(passed=True,source_operand_census=rows,distinct_bases=dict(bases),
       source_bounds='Native object slots, declared arrays and bounded loops; arbitrary corrupted object indices are not admitted. Historical reference rows are a conservative source superset, not assertions that every historical routine remains installed.',
       highest_bound=0x7e9,opaque_bytecode_or_unresolved_indirect_coverage_claim=False)


def exact_alias(raw,bundle,bindings):
    rows=[];prg=raw[16:16+128*8192]
    for i in range(len(prg)-2):
        mn,mode=MPU.disassemble[prg[i]];at=prg[i+1]|prg[i+2]<<8
        if mn.lower()in OPS and mode=='abs'and at<0x2000 and(at&0x7ff)==ADDRESS:
            rows.append((i//8192,0xa000+i%8192,mn,at))
    assert rows==[(86,0xac87,'LDY',ADDRESS)],rows
    w=Readers.C.Study.T.W
    assert w.address(bundle,'DpNEB81')==0xac83 and w.address(bundle,'DpNEB83')==0xac88
    get=lambda pc,n:raw[16+86*8192+(pc&8191):16+86*8192+(pc&8191)+n]
    assert get(0xac83,8)==bytes.fromhex('30034ce9acee075c')
    path=ROOT/'src/dragon_power_native.inc';text=path.read_text()
    assert 'DpNEB81:\n jpl DpNEBC9' in text and 'DpNEB83:\n inc DpVertical' in text
    bindings[path.resolve().as_posix()]=H(path.read_bytes())
    return dict(passed=True,all_PRG_byte_offsets_checked=True,CPU_mirrors_checked=[0x7ee,0xfee,0x17ee,0x1fee],
        raw_unindexed_memory_patterns=rows,classification='AC87 is the high operand of JMP ACE9 emitted by source jpl; AC88 is INC5C07. It is not an LDY07EE instruction head.',
        actual_instruction_heads=[0xac83,0xac85,0xac88],private_CHR_payload_head_claim=False)


def metroid(raw,bundle,bindings):
    w=Readers.C.Study.T.W;defs={k:int(v['val'],0)for k,v in bundle['syms'].items()}
    source=ROOT/'.upstream/metroid/Source_Files'
    dp=source/'Metroid_Defines.asm';aliases={k:int(v,16)for k,v in re.findall(
        r'^\.alias\s+(\w+)\s+\$([0-9A-Fa-f]+)',dp.read_text(),re.M)}
    bindings[dp.resolve().as_posix()]=H(dp.read_bytes());rows=[]
    for bank in(0,1,2,4,5):
        generated=ROOT/f'build/generated/guest-audio/metroid{bank}.inc'
        cells=bytearray();active=True;stack=[]
        for line in generated.read_text().splitlines():
            s=line.split(';',1)[0].strip()
            if s.startswith('.if '):
                assert s=='.if ::MAPPER_MMC5';stack.append((active,True));continue
            if s=='.else':outer,branch=stack[-1];stack[-1]=(outer,not branch);active=outer and not branch;continue
            if s=='.endif':active=stack.pop()[0];continue
            if not active or not s or s.endswith(':')or s.startswith('.segment'):continue
            if s.startswith('.byte '):cells.extend(int(v.strip()[1:],16)for v in s[6:].split(','))
            elif s.startswith('.word '):cells.extend(expression(s[6:].replace('::',''),defs).to_bytes(2,'little'))
            else:
                op,arg=s.split(None,1);cells.append({'JSR':0x20,'STA':0x8d,'STX':0x8e,'STY':0x8c}[op.upper()])
                cells.extend(expression(arg.replace('::',''),defs).to_bytes(2,'little'))
        at=w.location(bundle,f'MetroidAudio{bank}')
        assert len(cells)==8192 and raw[at:at+8192]==cells
        path=source/f'Bank{bank:02d}.asm';original=path.read_text()
        labels={};pending=[]
        for line in original.splitlines():
            code=line.split(';',1)[0].strip()
            label=re.match(r'^([A-Za-z_]\w*):$',code)
            address=re.match(r'^L([A-F0-9]{4}):',code)
            if label:pending.append(label[1])
            elif address:
                for name in pending:labels[name]=int(address[1],16)
                pending=[]
            elif code:pending=[]
        heads=0;indirect=[];unresolved=[];hits=[]
        for m in re.finditer(r'^L([A-F0-9]{4}):\s*\*?\s*([A-Z]{3})\s+([^;\n]+)',original,re.M):
            pc=int(m[1],16);op=m[2];arg=m[3].strip()
            if not 0xb200<=pc<0xc000 or op.lower()not in OPS or arg.startswith('#'):continue
            if not arg or arg=='A':continue
            heads+=1
            if '('in arg:indirect.append((pc,op,arg));continue
            term=arg.split(',')[0].strip();address=aliases.get(term)
            if address is None and re.fullmatch(r'\$[0-9a-fA-F]{2,4}',term):address=int(term[1:],16)
            if address is None:
                try:address=expression(term,dict(aliases,**labels))
                except (ValueError,KeyError,TypeError,SyntaxError,NameError,AssertionError):pass
            if address is None:unresolved.append((pc,op,arg));continue
            if term.split('+',1)[0]in labels:
                assert address>=0x8000 and int.from_bytes(cells[pc-0xa000+1:pc-0xa000+3],'little')==address
            if 0x600<=address<=0x68d:continue # exact generated .word SmAudioRam relocation
            if address<0x2000 and(address&0x7ff)<=ADDRESS<=(address&0x7ff)+(255 if ','in arg else 0):hits.append((pc,op,arg,address))
        assert not hits and not unresolved,(bank,hits,unresolved)
        for p in(generated,path):bindings[p.resolve().as_posix()]=H(p.read_bytes())
        rows.append(dict(original_bank=bank,current_offset=at,bytes=8192,SHA256=H(cells),
            documented_audio_memory_heads=heads,direct_indexed_candidate_hits=hits,
            indirect_heads=indirect,indirect_initialized_pointer_proof_complete=False))
    return dict(passed=True,all5_current_banks_freshly_reconstructed=True,banks=rows,
        page07_PPU_string='Original Metroid07A1..07F0 is video state outside this audio region. No direct/indexed instruction in the documented audio region accesses it.',
        scope='Fresh source/current-byte proof for direct/indexed audio operands; this is not a complete initialized E0/E2/E4/E6/EC stream-pointer theorem.')


def retained_graphs(raw,bindings):
    base,current,_=Lifetime.loaded_parent(raw)
    audio,ap=Readers.graph(Readers.Audio,base,'heads',22)
    video,vp=Readers.graph(Readers.Video,base,'seen')
    aux,aux_heads=Readers.auxiliary_graph(base)
    groups=[('Guest_selected22',list(Writers.rows(audio.pop('_heads'),False))),
            ('Video_all_native_branches',list(Writers.rows(video.pop('_heads'),True))),
            ('Expanded_audio_selected22',list(Writers.rows(aux_heads,True)))]
    result=[]
    for label,heads in groups:
        hits=[];indirect=[]
        for bank,pc,mn,mode,at in heads:
            if mn.lower()not in OPS or mode in('imm','imp','acc'):continue
            size=Readers.Video.SIZES[mode]
            assert Lifetime.get(base,bank,pc,size)==Lifetime.get(current,bank,pc,size)
            if mode in('inx','iny','ind'):indirect.append((bank,pc,mn,mode,at));continue
            if any(v<0x2000 and(v&0x7ff)==ADDRESS for v in Writers.domain(mode,at)):
                hits.append((bank,pc,mn,mode,at))
        # Do not convert all-index conservative hits into real conflicts.
        # The source-array stage owns native bounds; callers still need to
        # bind any imported/opaque index or indirect domain independently.
        result.append(dict(group=label,heads=len(heads),conservative_indexed_or_direct_hits=hits,indirect_heads=indirect))
    pointers=Pointers.pointer_complement(base)
    for p in(Path(Lifetime.__file__),Path(Readers.__file__),Path(Writers.__file__),Path(Pointers.__file__),
              Path(Readers.Audio.__file__),Path(Readers.Video.__file__)):
        bindings[p.resolve().as_posix()]=H(p.read_bytes())
    return dict(passed=True,source_graphs=result,derived_graph_AST_SHA256=dict(audio=ap,video=vp),
        native_RDA_VRAM_pointer_material=pointers,
        all_owner_audio_or_private_pointer_closure_claim=False,
        limitation='The retained Guest and expanded-audio graphs are selected22. They are not an all-owner allocation theorem. The video graph includes both native normal/busy branches. RDA descriptors have highsAF..BF;07E0 extra VRAM packet needs its actual seven-byte initialized packet bound, not page-gap reasoning.')


def unresolved(raw,bundle,bindings):
    w=Readers.C.Study.T.W;rows=[]
    for name,n,path,reason in(
      ('Mm3::_read_audio_data',9,'audio/megaman3/imported.s',
       'Current helper receives pointer low inY/high inA and stores C1/C2 before LDA(C1),Y. A global initialized caller/stream/table range theorem is not present in the reused selected22 graph.'),
      ('ZeldaNative::lbl_9d2c',17,'src/audio/roster/zelda.inc',
       'Current LDA(musicData66),Y consumes a persistent imported stream pointer. Its complete initialized song/control-flow roots require separate all-owner source binding.'),
      ('MetaspriteRenderLoop',7,'src/metasprite_engine.s',
       'Native LDA(R0),Y accepts descriptor pointers from all owning producers and the prepared HpNativeDraw override. The source-valid FF buffer proof alone does not cover every other character or private payload.')):
        at=w.location(bundle,name);code=raw[at:at+n]
        rows.append(dict(symbol=name,PC=w.address(bundle,name),physical_PRG_bank=(at-16)//8192,
            current_bytes=code.hex(),source=path,unresolved_contract=reason))
        p=ROOT/path;bindings[p.resolve().as_posix()]=H(p.read_bytes())
    assert rows[0]['current_bytes']=='84c185c2a000b1c160'
    assert rows[1]['current_bytes']=='ce4e70d052ac4770ee4770b166f0041028'
    assert rows[2]['current_bytes']=='aede06a000b103'
    return rows


def qualify(raw):
    raw=bytes(raw);assert H(raw)==Lifetime.CURRENT,H(raw)
    bundle=Readers.C.Study.T.W.Symbols.bundle();bindings={}
    for p in(Path(__file__),ROOT/'src/memory.s',ROOT/'src/reset.s',ROOT/'src/samus_freeze_render.s'):
        bindings[p.resolve().as_posix()]=H(p.read_bytes())
    alloc=metadata(bundle);arrays=native_arrays(bundle,bindings);alias=exact_alias(raw,bundle,bindings)
    imported=metroid(raw,bundle,bindings);graphs=retained_graphs(raw,bindings)
    pending=unresolved(raw,bundle,bindings)
    reset=(ROOT/'src/reset.s').read_text()
    assert 'ldy #ColdBootOffset'in reset and 'ldy #WarmBootOffset'in reset
    assert 'sta (InitializeMemoryRAMLo),y'in reset
    return dict(passed=False,finite_audit_completed=True,allocation_prerequisite_qualified=False,
        identified_live_conflict=False,proposed_native_byte=ADDRESS,
        input_SHA256=H(raw),read_only=True,CPU_cases=0,Mesen=False,RAM_reservation_implemented=False,
        metadata=alloc,native_named_indexed_domains=arrays,exact_PRG_mirror_operand_census=alias,
        Metroid_current_source=imported,retained_typed_graphs=graphs,
        unresolved_initialized_domains=pending,
        decision='BLOCKED:07EE is genuinely outside linker allocations, but the all-character common-hook prerequisite is not qualified. Do not reserve/write/use it based on this receipt.',
        explicit_initialization_required=True,
        reset='Current ColdBootOffsetC4/WarmBootOffsetA9 mean InitializeMemory does not initialize07EE in its first page. A future dedicated lease must explicitly initialize before any read; no RAM-power-zero assumption.',
        next_proof='Bind the complete actual initialized imported stream/descriptor pointer roots (including all current private providers), or choose an explicit reallocation with its own consumer proof. No arbitrary corrupted-pointer API equivalence is requested.',
        bindings=bindings)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=qualify(ROM.read_bytes())
    assert all(H(Path(p).read_bytes())==digest for p,digest in result['bindings'].items())
    OUT.parent.mkdir(parents=True,exist_ok=True)
    assert not OUT.exists(),'One immutable finite-audit receipt only'
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(result,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_LEASE_RAM_AUDIT '+json.dumps(dict(passed=result['passed'],finite_audit_completed=True,
        allocation_prerequisite_qualified=False,proposed_native_byte=ADDRESS,
        unresolved_symbols=[q['symbol']for q in result['unresolved_initialized_domains']],
        output=str(OUT),SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,checker_SHA256=H(Path(__file__).read_bytes()))),flush=True)


if __name__=='__main__':main()
