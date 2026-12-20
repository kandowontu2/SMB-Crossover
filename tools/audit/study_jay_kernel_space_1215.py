"""Source-only compact Jay header. No ROM/emulator/install output.

Rebuild only the granted 1280-byte header; retain its authenticated B800
bootstrap, genuine cooperative stacks, original direct/scatter outputs and
header-last commit. The optional FIFO worker is deliberately not bound here.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse, inspect, json, re
import study_jay_lives_pending_1215 as P

H=lambda b:sha256(b).hexdigest()
ORIGIN=0xb836
KEY_CENSUS_SOURCE='tools/audit/check_jay_cooperative_failures_1215.py'
KEY_CENSUS_SHA256='cef7ab75e76b5ca167676b621e880b22e67e01b8fcbc65c4856b73ace3c9fcff'

MAIN='''
Entry:
 tsx
 stx ColdStack
 ldx #0
 stx ComparePass
DirectNext:
 stx DirectIndex
 ldy #0
 sty $03
 sty InputHigh
 lda DirectRows,x
 pha
 and #31
 ora #192
 sta $04
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 jsr SetC
 lda DirectRows+1,x
 sta $07
 lda DirectRows+2,x
 sta $0a
 beq DirectZero
 eor #255
DirectZero:
 sta $05
 lda #4
 cpx #0
 bne DirectHigh
 lda #1
DirectHigh:
 sta $06
 jsr MapInput
DirectByte:
 lda $2007
 ldx ComparePass
 bne DirectCompare
 sta ($03),y
DirectCompare:
 cmp ($03),y
 beq DirectGood
 jmp Failed
DirectGood:
 inc $03
 bne DirectCount
 inc $04
DirectCount:
DirectQuota:
 jsr Decrease
 bne DirectByte
 ldx DirectIndex
 lsr ComparePass
 bcs AdvanceDirect
 inc ComparePass
 bne DirectNext
AdvanceDirect:
 txa
 adc #2
 tax
 cpx #18
 beq DirectComplete
 cpx #3
 bne DirectNext
BootOrContinue:
 lda $bfcb
 beq ContinueCold
 lda #0
 sta DirectQuota+1
 lda #0
 sta DirectQuota+2
Suspend:
 jsr Yield
ContinueCold:
 jmp DirectNext
DirectComplete:
 lda #3
 jsr SetC
 tya
 ldy #64
ClearScratch:
 sta $d3bf,y
 dey
 bpl ClearScratch
 ldy #32
 ldx #12
 jsr MountCopy
 jsr ReturnCold
 lda #241
 sta $016c
 lda #167
 sta $016d
 lda #3
 jsr $015a
FontReturn:
 bcs FontGood
 jmp Failed
FontGood:
 lda #0
 sta ComparePass
DecodePass:
 lda #98
 sta ReloadQuota+1
 lda #168
 sta RingStore+2
 lda #0
 sta $07
 sta BitsLeft
 sta BlockIndex
 sta RingStore+1
 sta $0a
 sta Value
 tay
 inc $07
 lda #1
 sta InputHigh
 jsr MapInput
 ldx #0
Dictionary:
 jsr ReadByte
 sta Dict,x
 inx
 cpx #16
 bne Dictionary
 jsr NextBlock
Token:
 lda $05
 ora $06
 bne Control
 lda ComparePass
 bne Commit
 inc ComparePass
 jmp DecodePass
Control:
 lda BitsLeft
 bne HaveControl
 jsr ReadByte
 sta Flags
 lda #4
 sta BitsLeft
HaveControl:
 dec BitsLeft
 lsr Flags
 bcs Odd
 lsr Flags
 bcs Short
 jsr ReadByte
Literal:
 jsr PutByte
 jmp Token
Odd:
 lsr Flags
 bcs Extended
 lda Value
 bmi Cached
 jsr ReadByte
 pha
 lsr a
 lsr a
 lsr a
 lsr a
 ora #128
 sta Value
 pla
 and #15
 tax
 jmp Lookup
Cached:
 and #15
 tax
 asl Value
Lookup:
 lda Dict,x
 jmp Literal
Short:
 jsr ReadByte
 sta OffsetLow
 jsr ReadByte
 pha
 and #15
 clc
 adc #3
 sta MatchLeft
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 sta OffsetHigh
 jmp Setup
Extended:
 jsr ReadByte
 bmi Long
 clc
 adc #1
 sta MatchLeft
RawRun:
 jsr ReadByte
 jsr PutByte
 dec MatchLeft
 bne RawRun
 jmp Token
Long:
 and #127
 clc
 adc #19
 sta MatchLeft
 jsr ReadByte
 sta OffsetLow
 jsr ReadByte
 sta OffsetHigh
Setup:
 lda RingStore+1
 sec
 sbc OffsetLow
 sta Back+1
 lda RingStore+2
 sbc OffsetHigh
 and #15
 eor #8
 clc
 adc #168
 sta Back+2
Copy:
Back:
 lda $ffff
 jsr PutByte
 ldx #0
 jsr AdvanceHistory
 dec MatchLeft
 bne Copy
 jmp Token
Failed:
 ldx ColdStack
 txs
 lda #1
 jsr SetC
 lda #0
 sta $dfe0
 clc
 bcc Complete
Commit:
 ldx #1
 lda #1
 jsr SetC
 ldy #15
CommitByte:
 lda Expected,y
 sta $dfe0,y
 cmp $dfe0,y
 bne Failed
 dey
 bpl CommitByte
 sec
Complete:
 bcc ReturnCold
 lda #128
 sta $bfcb
ReturnCold:
 lda #2
 jsr SetC
ReturnInstruction:
 rts
SetC:
 sta $7da1
 sta $5116
 rts
ReadByte:
 lda $2007
 pha
 inc $0a
 bne ReadDone
 inc InputHigh
 lda InputHigh
 cmp #4
 bne ReadDone
 inc $07
 lda #0
 sta InputHigh
 lda $07
 cmp #9
 bne ReadMap
 lda #192
 sta $0a
ReadMap:
 jsr MapInput
ReadDone:
 pla
 rts
MapInput:
 txa
 pha
 ldx $07
 lda SourceHigh,x
 sta $5130
 lda SourceLow,x
 sta $5123
 lda #0
 sta $5130
 bit $2002
 lda InputHigh
 ora #12
 sta $2006
 lda $0a
 sta $2006
 lda $2007
 pla
 tax
 rts
PutByte:
 ldx ComparePass
 bne CompareByte
 sta ($03),y
CompareByte:
 cmp ($03),y
 beq OutputGood
 jmp Failed
OutputGood:
RingStore:
 sta $a800
 ldx #0
 jsr AdvanceHistory
 inc $03
 bne OutputCount
 inc $04
OutputCount:
 jsr Quota
 bne BlockDone
 lda BlockIndex
 cmp #88
 beq BlockDone
NextBlock:
 ldx BlockIndex
 lda Blocks,x
 sta $03
 lda Blocks+1,x
 pha
 and #31
 ora #192
 sta $04
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 jsr SetC
 lda Blocks+2,x
 sta $05
 cmp #1
 lda Blocks+3,x
 adc #0
 sta $06
 txa
 clc
 adc #4
 sta BlockIndex
BlockDone:
 rts
AdvanceHistory:
 inc Back+1,x
 bne Advanced
 inc Back+2,x
 lda Back+2,x
 cmp #184
 bne Advanced
 lda #168
 sta Back+2,x
Advanced:
 rts
Quota:
 dec $bfc3
 bne Count
 lda $bfcb
 lsr a
 bcc Count
ReloadQuota:
 lda #225
 sta $bfc3
 jsr Yield
Count:
Decrease:
 dec $05
 bne CountDone
 dec $06
CountDone:
 rts
NextPage:
 inc MountStore+2
 inc MountCompare+2
 lda $bfcb
 beq PageNoYield
 jsr Yield
PageNoYield:
 dex
 rts
'''

CONTEXT='''
Resume:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #96
 jsr Save
 ldy #0
 jmp Load
Yield:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #0
 jsr Save
 lda $bfcb
 lsr a
 bcs RestoreOuter
 dec $bfcb
 jmp Failed
RestoreOuter:
 ldy #96
 jmp Load
Save:
 ldx #7
SaveZp:
 lda $03,x
 sta $bf00,y
 iny
 dex
 bpl SaveZp
 ldx #32
SaveSmc:
 lda $015a,x
 sta $bf00,y
 iny
 dex
 bpl SaveSmc
 lda $7da1
 sta $bf00,y
 iny
 tsx
 inx
 inx
 txa
 sta $bf00,y
 inx
 txa
 cpy #96
 bcs SaveNoXor
 eor #128
SaveNoXor:
 tay
SaveStack:
 lda $0100,x
 sta $be00,y
 iny
 inx
 bne SaveStack
 rts
Load:
 ldx #7
LoadZp:
 lda $bf00,y
 sta $03,x
 iny
 dex
 bpl LoadZp
 ldx #32
LoadSmc:
 lda $bf00,y
 sta $015a,x
 iny
 dex
 bpl LoadSmc
 lda $bf00,y
 jsr $80c2
 iny
 lda $bf00,y
 tax
 txs
 inx
 txa
 cpy #96
 bcs LoadNoXor
 eor #128
LoadNoXor:
 tay
LoadStack:
 lda $be00,y
 sta $0100,x
 iny
 inx
 bne LoadStack
SetSp:
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''


def assemble_relaxed(source,origin,fields):
    """py65 silently truncates long branches; explicitly relax and verify."""
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    inverse=dict(beq='bne',bne='beq',bcs='bcc',bcc='bcs',bpl='bmi',bmi='bpl',bvc='bvs',bvs='bvc')
    for turn in range(12):
        code,labels=P.Mount.assemble(source,origin,fields)
        memory=[0]*65536;memory[origin:origin+len(code)]=code
        decoder=Disassembler(MPU(memory=memory));pc=origin;lines=[];changed=False
        for number,line in enumerate(source.splitlines()):
            text=line.strip()
            if not text or text.endswith(':'):
                lines.append(line);continue
            size,_=decoder.instruction_at(pc)
            match=re.fullmatch(r'(b\w{2})\s+(\w+)',text)
            if match and match[1] in inverse and match[2] in labels:
                target=labels[match[2]];delta=target-pc-2
                if not -128<=delta<128:
                    skip=f'Relaxed_{turn}_{number}'
                    lines.extend((f' {inverse[match[1]]} {skip}',f' jmp {match[2]}',skip+':'))
                    changed=True
                else:
                    assert memory[pc+1]==delta&255
                    lines.append(line)
            else:lines.append(line)
            pc+=size
        assert pc==origin+len(code)
        if not changed:return code,labels,source
        source='\n'.join(lines)+'\n'
    raise AssertionError('Branch relaxation failed to converge')


def program(old):
    direct=old[0x2e7:0x317]
    source=old[0x317:0x337]
    blocks=old[0x337:0x3a5]
    assert len(direct)==48 and len(blocks)==110
    compact_direct=bytearray()
    for at in range(0,48,8):
        lo,hi,bank,row,ilo,ihi,nlo,nhi=direct[at:at+8]
        assert lo==ihi==0 and 0xc0<=hi<0xe0 and bank in(1,2,3)
        expected_low=(ilo^255)if ilo else 0
        expected_high=1 if at==0 else 4-(expected_low>>7)
        assert (nlo,nhi)==(expected_low,expected_high)
        compact_direct.extend(((hi&31)|(bank<<5),row,ilo))
    compact_blocks=bytearray()
    for at in range(0,110,5):
        lo,hi,bank,nlo,nhi=blocks[at:at+5]
        assert 0xc0<=hi<0xe0 and bank in(1,2,3)
        compact_blocks.extend((lo,(hi&31)|(bank<<5),nlo,nhi))
    # Four current direct-transfer states are live while the 23-byte copy
    # routine occupies exactly the 23 later decoder-state bytes.
    copier='''MountCopy:
 lda $c3e0,y
MountStore:
 sta $d3e0,y
MountCompare:
 cmp $d3e0,y
 bne MountFailure
 iny
 bne MountCopy
 inc MountCopy+2
 jsr NextPage
 bne MountCopy
 rts
MountFailure:
 jmp Failed
'''
    # Keep all labels in one assembly to resolve genuine forward references.
    # Direct descriptors and source mapping must be in the initial verified
    # KiB: they are read to fetch the fifth page itself. Coroutine and later
    # copy routines may cross BC00 only after that first two-pass row.
    resume,context_tail=CONTEXT.split('Yield:\n',1)
    set_c='SetC:\n sta $7da1\n sta $5116\n rts\n'
    assert MAIN.count(set_c)==1
    main=MAIN.replace(set_c,'')
    # The current child has explicitly retired B836's old quota initializer.
    # Root assigned the remaining historical-key envelope after reader closure.
    prefix=resume+set_c+'BootstrapState:\n nop\n nop\n nop\n'
    source_text=prefix+main+'\nData:\n'+' nop\n'*155+'Yield:\n'+context_tail+copier
    fields={name:0xbf00 for name in('ColdStack','DirectIndex','ComparePass','InputHigh',
        'BlockIndex','Flags','BitsLeft','Value','OffsetLow','OffsetHigh','MatchLeft','Dict',
        'DirectRows','SourceLow','SourceHigh','Blocks','Expected')}
    for _ in range(4):
        code,labels,source_text=assemble_relaxed(source_text,ORIGIN,fields)
        # The dormant copy code doubles as initialized-on-use decoder state.
        state=labels['MountCopy']
        assert labels['MountFailure']-state==23
        data_origin=labels['Data']
        assert labels['Entry']==0xb850 and labels['BootstrapState']==0xb84d
        fields=dict(ColdStack=labels['BootstrapState'],DirectIndex=labels['BootstrapState']+1,
            ComparePass=labels['BootstrapState']+2,InputHigh=data_origin,
            **{name:state+i for i,name in enumerate(('BlockIndex','Flags','BitsLeft','Value',
                'OffsetLow','OffsetHigh','MatchLeft'))},Dict=state+7,
            DirectRows=data_origin+1,SourceLow=data_origin+19,SourceHigh=data_origin+35,
            Blocks=data_origin+51,Expected=data_origin+139)
    # Patch self-modifying literal arguments using proved label addresses.
    code=bytearray(code)
    def immediate(label,value):
        at=labels[label]-ORIGIN
        assert code[at]==0xa9
        code[at+1]=value
    start=labels['BootOrContinue']-ORIGIN
    assert code[start:start+3]==bytes.fromhex('adcbbf') and code[start+5]==code[start+10]==0xa9
    code[start+6]=labels['Quota']&255
    code[start+11]=labels['Quota']>>8
    at=labels['OutputGood']-ORIGIN+3
    assert code[at:at+2]==b'\xa2\x00'
    delta=labels['RingStore']-labels['Back']
    assert 0<=delta<256,delta
    code[at+1]=delta
    data=bytes(1)+bytes(compact_direct)+source+bytes(compact_blocks)+old[0x3a5:0x3b5]
    assert len(data)==155 and fields['SourceHigh']+16<=0xbc00
    at=labels['Data']-ORIGIN
    code[at:at+155]=data
    prefix_at=labels['BootstrapState']-ORIGIN
    code[prefix_at:prefix_at+3]=bytes(3)
    head=old[:54]+bytes(code)
    labels|=fields
    return head,labels,dict(code=len(code)-158,header_used=len(head),header_spare=1280-len(head),
        original_header_used=1280,source_tables_literal=True,direct_rows=6,scatter_rows=22,
        compact_direct_bytes=len(compact_direct),compact_scatter_bytes=len(compact_blocks),
        context_bytes=labels['MountCopy']-labels['Yield']+16,
        boot_first54_literal=True,external_B850_literal=True,private_prefix_bytes=26,
        old_key_SHA256=H(old[0x40:0x50]),old_prefix_SHA256=H(old[0x36:0x50]),
        old_quota_initializer_retired_by_inline_operand_patch=True,
        shared_copy_decoder_state_bytes=23)


def prototype(raw):
    image,old=P.prototype(raw,quotas=(225,98))
    head,labels,fit=program(old['header'])
    assert len(head)<=1280,fit
    # Original resident code refers only to these public coroutine entries.
    front=bytearray(old['frontend_source'])
    mapping={old['labels'][key]:labels[key] for key in('RestoreOuter','Resume')}
    for i in range(len(front)-2):
        if front[i:i+1]==b'\xa9':
            for old_pc,new_pc in mapping.items():
                expected=bytes((0xa9,old_pc&255,0x8d,0x6c,1,0xa9,old_pc>>8,0x8d,0x6d,1))
                if front[i:i+10]==expected:
                    front[i+1]=new_pc&255;front[i+6]=new_pc>>8
    cookie=bytes.fromhex('aa102014')+sha256(b'Jay compact header source1215\0'+head+front+old['encoded']).digest()[:12]
    head=bytearray(head.ljust(1280,b'\xea'))
    where=labels['Expected']-0xb800
    head[where:where+16]=cookie
    data=bytes(head)+old['encoded']
    import compose_jay_steve_byte_group_1215 as Packet
    carrier=data.ljust(Packet.P.CAPACITY,b'\xff')
    image=bytearray(image)
    for index,page in enumerate(Packet.P.PAGES):
        at=Packet.P.CHR+page*1024
        image[at:at+1024]=carrier[index*1024:(index+1)*1024]
    at=Packet.P.CHR+Packet.P.WAVE*1024+192
    image[at:at+832]=carrier[9216:]
    for at in Packet.P.COOKIE_SITES[:2]:image[at:at+16]=cookie
    image[888642:888848]=bytes(front).ljust(206,b'\xff')
    return bytes(image),dict(old,header=bytes(head),cookie=cookie,labels=labels,fit=fit,
        frontend_source=bytes(front),original_labels=old['labels'])


def inverse(image):
    """Exact source-preimage inverse for this private, single-parent study."""
    parent=P.Inputs.current()
    expected,_=prototype(parent)
    assert bytes(image)==expected,'Exact private candidate; no descendant claim'
    return parent


def source_run(image, labels, name, variant=None, header=None):
    """Run genuine native constructor/callers with relocated observation PCs."""
    S=P.Inputs.S;Base=S.Current.CPU
    cards=[];streams=[bytearray(),bytearray()];returns=[];mounts=[]
    recent=[];extra_verified=False
    class CPU(Base):
        def step(self):
            nonlocal extra_verified
            m=self.memory
            if isinstance(m,S.Bus):
                m.jay_point=S.T.point(self)
                recent.append((m.jay_point,self.sp))
                del recent[:-12]
                if variant and self.pc==P.ORIGIN and m.rawtags[1]==0xec:
                    for address,value in variant.items():m[address]=value
                if m.rawtags[1]==1:
                    if header is not None:
                        if self.pc==labels['BootOrContinue'] and not extra_verified:
                            assert bytes(m.ram[1][0x1c00:0x1d00])==header[1024:1280]
                            extra_verified=True
                        if 0xbc00<=self.pc<0xbd00:
                            assert extra_verified,'Fifth-page execution before independent readback'
                    if self.pc==labels['Entry']:m.jay_active=True
                    if self.pc==labels['DecodePass']:
                        m.jay_passes.append(dict(compare=m.ram[1][labels['ComparePass']&8191],AXYP_SP=S.T.regs(self)))
                    if self.pc==labels['PutByte']:
                        assert self.y==0
                        streams[m.ram[1][labels['ComparePass']&8191]].append(self.a)
                    if self.pc==labels['DirectByte'] and m.ram[1][labels['DirectIndex']&8191]==0:
                        mounts.append(self.pc)
                    if self.pc==labels['ReturnInstruction']:
                        returns.append(self.p&1)
                        if self.p&1 and m.ram[1][0x1fcb]==128:
                            m.jay_returns.append(dict(AXYP_SP=S.T.regs(self),carry=self.p&1))
                            m.jay_active=False;m.jay_after=True
                if self.pc==0x82d9 and m[0x771]==1 and m[0x73f]==7:
                    cards.append((m.ram[1][0x1fcb],len(m.jay_passes),m.jay_cycles))
                before=self.processorCycles
                result=super().step()
                m.jay_cycles+=self.processorCycles-before;m.jay_steps+=1
                return result
            return super().step()
    driver=S.T.Q.P
    fixture=inspect.getsource(driver.start)
    assert fixture.count('range(300)')==1
    scope=dict(vars(driver));exec(fixture.replace('range(300)','range(1600)'),scope)
    try:
        with patch.object(S,'CPU',CPU),patch.object(driver,'start',scope['start']):
            m,result=S.cold(image,name)
    except BaseException:
        print('SOURCE_FAILURE',name,'cards',cards[-4:],'recent',recent,flush=True)
        raise
    assert len(streams[0])==10855 and streams[0]==streams[1]
    return m,dict(name=name,CPU=m.jay_cycles,quanta=len(cards),returns=returns,
        output_SHA256=H(streams[0]),mount_first_row_visits=len(mounts),
        public_return=m.jay_returns,source=result,
        extra_page_independently_readback_verified_before_execution=extra_verified if header is not None else None)


def whole(output):
    raw=P.Inputs.current();image,info=prototype(raw)
    # Separate baseline instrumentation keeps its real fixed private labels.
    baseline,old=P.prototype(raw,quotas=(225,98))
    original=dict(old['labels'],Entry=0xb850,DecodePass=0xb8f0,PutByte=0xba63,
        ComparePass=0xbace,DirectByte=0xb88b,DirectIndex=0xbacd)
    q=layout(output);q['layout_only']=False;q['rows']=[]
    for name,variant in [('JAY MCCRAY',None),('STEVE HERMANN',None),
                         ('JAY MCCRAY',{0x76e:1}),('STEVE HERMANN',{0x757:1})]:
        a,before=source_run(baseline,original,name,variant)
        b,after=source_run(image,info['labels'],name,variant,info['header'])
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
            b.ram[bank][0x1fe0:0x1ff0]=old['cookie']
        differences=[(bank,i) for bank in range(8)
            for i,(x,y) in enumerate(zip(a.ram[bank],b.ram[bank])) if x!=y]
        assert all(bank==1 and 0x1800<=i<0x1fe0 for bank,i in differences),differences[:32]
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))
            for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,native[:32]
        assert (a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert [v['AXYP_SP'][:5]for v in before['public_return']]==[v['AXYP_SP'][:5]for v in after['public_return']],(before['public_return'],after['public_return'])
        assert before['output_SHA256']==after['output_SHA256']==H(info['decoded'])
        q['rows'].append(dict(name=name,variant=variant,parent=before,candidate=after,
            initialized_native_8WRAM_PPU_CHR_maps_public_AXYP_SP_exact_except_owned_kernel=True))
        print('JAY_COMPACT_SOURCE',name,variant,after['quanta'],before['CPU']-after['CPU'],flush=True)
        (output/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    q['actual_pending_and_skip_constructor_comparison']=True
    q['qualified']=False
    (output/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


def layout(output):
    raw=P.Inputs.current();image,info=prototype(raw)
    assert inverse(image)==raw
    census=P.Mount.ROOT/KEY_CENSUS_SOURCE
    q=dict(passed=True,source_only=True,layout_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        fit=info['fit'],labels=info['labels'],packet_used=10043,capacity=10048,
        no_FIFO_bound=True,qualified=False,exact_source_preimage_inverse=True,
        source_dependencies={str(path.relative_to(P.Mount.ROOT)):H(path.read_bytes()) for path in
            (Path(P.__file__),Path(P.Mount.__file__),P.Mount.GRANT)},
        key_reader_closure=dict(source=KEY_CENSUS_SOURCE,observed_source_SHA256=H(census.read_bytes()),
            reported_census_source_SHA256=KEY_CENSUS_SHA256,current_private_parent='add518b7',
            key_reads_after_fault_and_fixed_retry=[[[3,251,44968],16],[[3,251,44976],16],[[3,3,40972],32]],
            semantic_RAM1_B840_B850_reads=0,
            scope='Static typed reader closure plus cold acquisition/rejection/retry literal-key lifetime. RAM3 reads are native staging copy/readback and boot copy; semantic publication uses relocated ExpectedCookie. Warm/foreign census remains open. Root assigned private prefix reuse within the existing source grant.'),
        not_qualified=['FIFO/NMI transport','failure/retry equivalence','interrupt cuts','warm/foreign key census','native emulator','delivery'])
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JAY_KERNEL_SPACE',json.dumps(info['fit'],separators=(',',':')),flush=True)
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--whole',action='store_true');a=ap.parse_args()
    whole(a.output)if a.whole else layout(a.output)
