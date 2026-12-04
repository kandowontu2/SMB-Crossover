"""Contra/CV initialized source pointer domains under the valid-music ABI.

Checks actual relocated pointer fields and roots across both ROM windows,
current pointer producer/consumer bytes and index/carry bounds. This does not
grant arbitrary bytecode/queue/pointer corruption or run a CPU matrix.
"""
import argparse
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import re
import sys

import check_shared_ff_lease_ram_1203 as Base

ROOT=Base.ROOT;PARENT=Base.Lifetime.CURRENT
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
H=lambda q:sha256(q).hexdigest()
PROTECTED=(0x07EE,0x07EF,0x07F0)


def source_words(raw,w,bundle,path,prefix,bank):
    """Bind source .addr/.word at real relocated data labels, not guesses."""
    rows=[];pc=None
    def symbol(name):return w.address(bundle,prefix+name)
    def get(at,n):
        assert 0xA000<=at and at+n<=0xE000
        start=16+bank*8192+at-0xA000;return raw[start:start+n]
    for line_number,line in enumerate(path.read_text().splitlines(),1):
        code=line.split(';',1)[0].strip()
        label=re.fullmatch(r'([A-Za-z_]\w*):',code)
        if label:
            name=label[1]
            if prefix+name in bundle['syms']:pc=symbol(name)
            else:pc=None
            continue
        if not code or re.match(r'^\w+\s*=',code):continue
        directive=re.match(r'^\.(addr|word|byte)\s+(.+)$',code,re.I)
        if directive and pc is not None:
            kind,args=directive[1].lower(),[q.strip()for q in directive[2].split(',')]
            if kind=='byte':pc+=len(args);continue
            for arg in args:
                assert re.fullmatch(r'[A-Za-z_]\w*',arg),(path,line_number,arg)
                target=symbol(arg);value=target.to_bytes(2,'little')
                assert get(pc,2)==value,(path.name,line_number,hex(pc),arg,get(pc,2).hex(),value.hex())
                rows.append(dict(line=line_number,PC=pc,target_symbol=prefix+arg,target=target))
                pc+=2
            continue
        # Instruction runs are irrelevant here; every data table resumes
        # at its own linked label. Alias directives do not emit bytes.
        if not code.startswith(('.', '@')):pc=None
    assert rows and all(0xA000<=q['target']<0xE000 for q in rows)
    return rows


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert H(Path(Base.__file__).read_bytes())=='f194f21ab1198bbca92e91d5319acc549efa9e242a0353efbb90b0dbbfc14f2c'
    w=Base.Readers.C.Study.T.W;b=w.Symbols.bundle()
    contra=ROOT/'src/audio/roster/contra.inc';cv=ROOT/'src/audio/roster/castlevania.inc'
    generated=[ROOT/'build/generated/guest-audio/contra.inc',ROOT/'build/generated/guest-audio/castlevania.inc']
    sys.path.insert(0,str(ROOT/'tools'))
    import prepare_guest_audio as Prepare
    assert generated[0].read_text()==Prepare.transform(contra.read_text())
    expected=Prepare.transform(cv.read_text());store='  STA ::GuestNativeApu+$0c\n'
    assert expected.count(store)==1
    expected=expected.replace(store,'.if ::ENABLE_MMC5_EXPANDED\n  JSR ::Cv3NoiseVolumeStore\n.else\n'+store+'.endif\n')
    assert generated[1].read_text()==expected
    segments={s['name'].strip('"'):s for s in b['segs'].values()if s.get('name')in('"CONTRA_AUDIO"','"CV_AUDIO"')}
    images={}
    for name,first,size in(('CONTRA_AUDIO',23,0x2E6E),('CV_AUDIO',27,0x3BDF)):
        seg=segments[name];assert int(seg['start'],0)==0xA000 and int(seg['ooffs'],0)==16+first*8192
        assert int(seg['size'],0)==size
        data=raw[int(seg['ooffs'],0):int(seg['ooffs'],0)+size]
        images[name]=dict(first_bank=first,second_bank=first+1,logical_half_open=[0xA000,0xA000+size],bytes=size,SHA256=H(data))
    def logical(bank,pc,n):return raw[16+bank*8192+pc-0xA000:16+bank*8192+pc-0xA000+n]
    # Source names are not a byte bridge. Bind the actual persistent-pointer
    # loads, header/child reads, saved-parent recovery and unsigned-Y/carry
    # updates to their current relocated instructions as well as the complete
    # two-window image hashes above.
    producer_bytes=[]
    fragments=(
      (23,'ContraNative::load_sound_code_addr','a000bd4f6f85e0bd556f85e160'),
      (23,'ContraNative::move_sound_code_read_addr','c8b1e09d4f6fc8b1e09d556f60'),
      (23,'ContraNative::adv_sound_cmd_addr','c8981865e09d4f6fa90065e19d556f60'),
      (23,'ContraNative::restore_parent_sound_cmd_addr','bda36f85e0bda96f85e1bd616f29f79d616fa000'),
      (23,'ContraNative::sound_cmd_routine_03','c90ef020b0d6202aa6c8981865e09da36fa900a865e19da96f'),
      (23,'ContraNative::load_sound_code_entry','a5eb0a1865eba8b1ec2907aaad5f6fdd436f9075a9009d436fc8b1ec9d4f6f85'),
      (27,'Cv81a0','a185e0ad86a185e1a5e51865e085e0a90065e185e1cad0f0a00084e4'),
      (27,'Cv8226','b1e09dc06e85bec8b1e09dc16e85bf'),
      (27,'Cv8254','b1bef0034cb6a285e5'),
      (27,'Cv8347','c8b1ba9dc06ec8b1ba9dc16e60'),
      (27,'Cv8352','bdc36e186901c8d1bad0034c25a410034c13a438e9019dc36ec8b1ba9dc06ec8'),
      (27,'Cv83d7','85babdc16e85bb'),
      (27,'Cv848d','20f0a3c8981865ba9dcb6ea90065bb9dcc6e'),
      (27,'Cv8743','c8981865baae686f9dc06eb0034c71a9a5bb69009dc16e60'),
    )
    for bank,name,hexbytes in fragments:
        pc=w.address(b,name);data=bytes.fromhex(hexbytes)
        assert logical(bank,pc,len(data))==data,(name,hex(pc))
        producer_bytes.append(dict(first_bank=bank,symbol=name,PC=pc,bytes=data.hex(),SHA256=H(data)))
    cw=source_words(raw,w,b,contra,'ContraNative::',23)
    vw=source_words(raw,w,b,cv,'',27)
    assert len(cw)==371 and len(vw)==236,(len(cw),len(vw))
    pointer_census=[]
    for path,bank,prefix in((contra,23,'ContraNative::'),(cv,27,'')):
        label=None
        for number,line in enumerate(path.read_text().splitlines(),1):
            code=line.split(';',1)[0].strip();m=re.fullmatch(r'([A-Za-z_]\w*):',code)
            if m and prefix+m[1]in b['syms']:label=m[1]
            if re.match(r'^(LDA|CMP|JMP)\s+\(',code,re.I):
                assert label is not None
                pc=w.address(b,prefix+label)
                pointer_census.append(dict(source=path.relative_to(ROOT).as_posix(),line=number,
                    logical_PC=pc,label=prefix+label,statement=code,
                    actual_at_label=logical(bank,pc,4).hex()))
    # Exact serialized header/root tables, including multichannel rows.
    ctable=w.address(b,'ContraNative::sound_table_00')
    contra_roots=[]
    for index in range(1,0x5E):
        row=logical(23,ctable+3*index,3);target=int.from_bytes(row[1:],'little')
        assert 0xA000<=target<0xA000+0x2E6E and row[0]&7<=5
        count=((row[0]>>3)&3)+1
        assert index+count<=0x5E
        contra_roots.append(dict(index=index,control=row[0],source_slots=count,target=target))
    vtable=w.address(b,'Cv879f')
    cv_ids=sorted(set((0,1,2,0x0B,0x0D,0x16,0x1A,0x27,0x2A,0x30,0x33,0x3C,0x3F,0x42,0x48,0x4B,0x4E,0x51)))
    cv_roots=[]
    for index in cv_ids:
        if index==0:continue # Native Cv8187 zero request clears state, no stream.
        row=logical(27,vtable+3*index,3);count=(row[0]>>6)+1
        lanes=[]
        for j in range(count):
            entry=logical(27,vtable+3*(index+j),3);target=int.from_bytes(entry[1:],'little')
            assert 0xA000<=target<0xDBDF
            lanes.append(dict(control=entry[0],channel=0x80+4*(entry[0]&12),target=target))
        cv_roots.append(dict(index=index,rows=lanes))
    wrapper=(ROOT/'src/roster_audio.s').read_text()
    assert 'Areas: .byte $2a,$36,$3e,$3a,$32,$26,$36'in wrapper
    assert 'Events:.byte $1c,$4e,$4a,$46,$4e,$46,0'in wrapper
    assert 'Shots: .byte $0a,$0c,$12'in wrapper
    assert 'Areas: .byte $2a,$30,$33,$3c,$30,$27,$42'in wrapper
    assert 'Events:.byte $4e,$51,$4b,$48,$51,$48,$3f'in wrapper
    assert 'sta RgAudioRam,x'in wrapper and 'sta RgAudioZp,x'in wrapper
    assert 'ldx #ZpCount-1'in wrapper and 'jsr $dc00'in wrapper
    # Current pointer producer instructions and cursor update routines.
    csource=contra.read_text();vsource=cv.read_text()
    needed=('lda SOUND_CMD_HIGH_ADDR,x','sta SOUND_CMD_HIGH_ADDR,x',
      'lda NEW_SOUND_CODE_HIGH_ADDR,x','sta NEW_SOUND_CODE_HIGH_ADDR,x',
      'lda pulse_volume_ptr_tbl+1,y','sta SOUND_TABLE_PTR+1','lda (SOUND_TABLE_PTR),y')
    for term in needed:assert term.lower()in csource.lower(),term
    for term in('LDA ($e0),Y','LDA ($ba),Y','LDA ($be),Y','STA $e1','STA $bf','STA $bb'):
        assert term in vsource,term
    # Both source engines use unsigned8bitY. At the largest declared cursor
    # even an overapproximated255-byte read/update stays far below16bit wrap.
    bounds=[]
    for label,size,words in(('Contra',0x2E6E,cw),('CV',0x3BDF,vw)):
        last=0xA000+size-1;maximum=last+255
        assert maximum<0x10000 and maximum>=0xA000
        bounds.append(dict(engine=label,declared_cursor_half_open=[0xA000,0xA000+size],
            maximum_8bit_index=255,maximum_one_step_address=maximum,
            any_initialized_declared_cursor_plus_index_can_wrap_to_native_RAM=False,
            all_relocated_source_pointer_targets_half_open=[min(x['target']for x in words),max(x['target']for x in words)+1]))
    source_valid_rule='Existing valid-music ABI: stream positions/argument fields remain the source-declared immutable records; a pointer control consumes its declared relocated .addr/.word field, FD/FE shared/jump/repeat and FF termination/parent-return follow those authored records, and valid channel/timer/table indices retain the original driver bounds. This supplement checks the actual roots/targets/producer/index domains under that ABI. It does not reinterpret every malformed byte offset as a valid opcode or prove arbitrary queue/pointer corruption.'
    paths=[Path(__file__),Path(Base.__file__),contra,cv,*generated,
      ROOT/'src/roster_audio.s',ROOT/'src/sound_test.s',ROOT/'src/sound_test_tables.inc',
      ROOT/'src/cv3_source_audio.s',ROOT/'src/cv3_remaining_source_fx.s',ROOT/'tools/prepare_guest_audio.py',Path(w.Symbols.__file__)]
    return dict(passed=True,source_CPU_only=True,CPU_cases=0,input_SHA256=H(raw),
      protected_addresses=PROTECTED,initialized_valid_music_pointer_domain_closed=True,
      complete_malformed_stream_grammar_proved=False,inherited_valid_music_ABI=source_valid_rule,
      actual_two_window_images=images,Contra_relocated_pointer_fields=cw,CV_relocated_pointer_fields=vw,
      all_pointer_word_targets_are_current_native_ROM=True,
      actual_indirect_source_read_or_dispatch_census=pointer_census,
      actual_pointer_producer_instruction_fragments=producer_bytes,
      generated_APU_buffering_source_reconstructed_exactly=True,
      Contra_sound_headers=dict(PC=ctable,roots=contra_roots,zero_index='DPCM descriptor, not a soundstream request; typed original wrapper/internal percussion roots are1..5D.'),
      CV_sound_headers=dict(PC=vtable,roots=cv_roots,
        internal_restarts='Cv83AC restores the previously accepted song request from saved$60; E9/EA commands initialize1/2 noise headers, included explicitly. Zero init clears channel state and doesnotread a new stream.'),
      cursor_index_and_wrap_bounds=bounds,
      producer_roles=dict(Contra='E0/E1 from persistent command pointers; E4/E5 from volume/dispatch ROM tables; E8/E9 from accepted sound header; EC/ED=master table+3*bounded request. Persistent pointer high comes from relocated header/child words, source parent-return image, or carry from valid unsignedY advance.',
        CV='E0/E1 starts from current relocated Cv879F header table+3*accepted request; BE/BF receives header stream; BA/BB receives the scoped channel cursor. Child/loop fields are current relocated words; saved-parent fields hold a prior valid cursor; cursor updates use unsignedY and carry. BC/BD are frequency values, not indirect read pointers.'),
      sound_test='Actual browser invokes the same typed audio wrapper; music queues select listed area/event IDs, Bill shots use the existing0..2 power domain, and modern CV3 FX queue uses its separately typed source-effect dispatcher. It doesnot supply raw E0/BA/BE/EC addresses.',
      native_07EE_EF_F0_consumer_identified=False,
      global_RAM_allocation_qualified=False,RAM_reserved=False,ROM_edits=False,
      source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths},
      symbol_table_SHA256=H(b['raw']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);a=p.parse_args()
    result=qualify(Base.ROM.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=result['passed'],source_SHA256=H(Path(__file__).read_bytes()),
      receipt_SHA256=H(a.output.read_bytes()),Contra_fields=len(result['Contra_relocated_pointer_fields']),
      CV_fields=len(result['CV_relocated_pointer_fields'])),separators=(',',':')),flush=True)
