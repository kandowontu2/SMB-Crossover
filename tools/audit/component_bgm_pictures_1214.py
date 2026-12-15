"""Private BGM picture staging prototype; no install/runtime claim.

The code is measured before assignment to prevent silent pool overruns.
Only normal initialized stopped-browser publishers are in this contract.
"""
from pathlib import Path
import json
import component_bgm_remote_names_1214 as Remote
import compose_shared_ui_preview_1214 as Shared
import compose_menu_chr_atomicity_1214 as Atomic

Nav,Huff,Prior,Names=Remote.Nav,Remote.Huff,Remote.Prior,Remote.Names
H,off=Remote.H,Remote.off
EXTRAS=(0x5fe2,0x5fee,0x7308,0x6002,0x7309,0x073f,0x703d,0x715d,0x715e,0x7175,0x7da1)
_JOURNALS=[]

PIC='''
.segment "PICTURE"
PictureQueue:
 lda $73c9
 cmp $02ff
 beq PictureReady
 sta $02ff
 jsr Picture
PictureReady:
 ldx $73c9
 jmp $a3aa
Picture:
 lda #0
 sta $4015
 sta $5015
 sta $4011
 lda #$ff
 sta $5117
 ldx #11
SaveBrowser:
 txa
 asl a
 asl a
 tay
 lda $73c5,x
 sta $02c3,y
 dex
 bpl SaveBrowser
 ldx #31
SaveContext:
 lda ContextLo,x
 sta R0
 lda ContextHi,x
 sta R1
 beq SaveNext
 ldy #0
 lda (R0),y
 jsr ContextCell
 sta $0200,y
 cpx #24
 bcs SaveNext
 ldy #0
 tya
 sta (R0),y
SaveNext:
 dex
 bpl SaveContext
 ldx $73c9
StageVariant:
 jsr $a1f2
 lda $73c9
 sec
 sbc #56
 cmp #2
 bcs StageCF
 adc #1
 sta $5ffe
StageCF:
 lda $73c9
 sbc #61
 cmp #4
 bcs StageReady
 asl a
 asl a
 asl a
 sta $5fe8
StageReady:
 lda $73d0
 sta $6002
 tax
 cmp #8
 bcc NativeSlotReady
 lda NativeSlots-8,x
NativeSlotReady:
 sta $7309
 ldx $73c9
 lda EncodedHeroIds,x
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 lda RouteLow,x
 sta $016c
 lda RouteHigh,x
 sta $016d
 lda RouteBank,x
 sta $016a
 jsr $015a
 lda $6002
 cmp #41
 bne TranslatePicture
 ldx #5
MiniPaletteCopy:
 lda MiniPalette,x
 sta $04af,x
 dex
 bpl MiniPaletteCopy
 lda #6
 sta $04ae
TranslatePicture:
 ldx #0
TranslateY:
 lda $0200,x
 cmp #$f0
 bcs Hidden
 sec
 sbc #72
 sta $0200,x
Hidden:
 inx
 inx
 inx
 inx
 bne TranslateY
 ldx #0
RestoreContext:
 lda ContextLo,x
 sta R0
 lda ContextHi,x
 sta R1
 beq RestoreNext
 jsr ContextCell
 lda $0200,y
 ldy #0
 sta (R0),y
RestoreNext:
 inx
 cpx #32
 bcc RestoreContext
 ldx #11
RestoreBrowser:
 txa
 asl a
 asl a
 tay
 lda $02c3,y
 sta $73c5,x
 dex
 bpl RestoreBrowser
 rts
VariantReturn:
 lda $7308
 cmp #$80
 bne StagedVariant
 jmp NormalPlayback
StagedVariant:
 rts
ContextCell:
 pha
 txa
 and #15
 asl a
 asl a
 ora #$c1
 tay
 txa
 and #16
 beq ContextCellReady
 iny
ContextCellReady:
 pla
 rts
.segment "PROFILE"
PackedProfile:
 php
 txa
 lsr a
 tax
 lda $a70c,x
 bcc ProfileLow
 lsr a
 lsr a
 lsr a
 lsr a
ProfileLow:
 and #15
 tax
 plp
 rts
'''


class Custom(Remote.Custom):
    EXTRAS=EXTRAS
    PROFILE_PACKED=True
    def __init__(self,raw):
        super().__init__(raw)
        rows=Nav.Huff.Five.semantic(raw)[0];self.slots=[0]*44;seen={}
        for i,row in enumerate(rows):
            raw_id=row['raw_id'];slot=self.sources[str(i)]['slot']
            assert raw_id not in seen or seen[raw_id]==slot,(raw_id,seen.get(raw_id),slot)
            seen[raw_id]=slot;self.slots[raw_id]=slot
        self.route=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['BGM_mode8_picture_routes_1214']['rows']
    def make(self,raw,rows):
        result=super().make(raw,rows);r=next(r for r in result['records']if r['PC']==Prior.START);data=bytearray(r['after']);n=75
        for i in range(75):
            route=1 if i==65 else 2 if i==68 else 3 if self.route[str(i)]['pending_carry']else 0
            data[i]|=route<<6
        r['after']=bytes(data);assert len(result['context_addresses'])==32
        return result
    def data(self,put):
        super().data(put);put('NativeSlots',self.slots[8:])
        put('RouteLow',(0x98,0x51,0xd4,0xa7));put('RouteHigh',(0xbf,0xaa,0xaf,0xbf));put('RouteBank',(0xef,0xc2,0xdb,0xef))
    def program(self,source,slots,start,end):
        source,slots=super().program(source,slots,start,end)
        # Place the picture worker after the measured remote-name caller.
        remote=Prior.assemble('R0=3\nR1=4\nR2=5\nR3=6\nR4=7\nRemoteBanks=$a000\n'+source[source.index('.segment "REMOTE"'):],{'REMOTE':(start,end-start)})
        picture_start=start+len(remote['images']['REMOTE']);bases=self.packed['emitted_bases']
        decl=f'ContextLo=${bases["VariantLo"]:04x}\nContextHi=${bases["VariantHi"]:04x}\nEncodedHeroIds=${bases["SoundTestHeroIds"]:04x}\nNormalPlayback=${self.packed["emitted_symbols"]["NormalPlayback"]:04x}\nMiniPalette=$a48f\n'
        slots=dict(slots,REMOTE=(start,picture_start-start),PICTURE=(picture_start,end-18-picture_start),PROFILE=(end-18,18))
        # Diagnostic measurement uses a wide in-memory assembler envelope;
        # the actual composition still fails if the declared pool is too small.
        measured=Prior.assemble('R0=3\nR1=4\nNativeSlots=$a000\nRouteLow=$a000\nRouteHigh=$a000\nRouteBank=$a000\n'+decl+PIC,{'PICTURE':(picture_start,1024),'PROFILE':(end-18,18)})
        needed=len(measured['images']['PICTURE']);available=end-18-picture_start
        print('BGM_PICTURE_SIZE '+json.dumps(dict(code=needed,data=50,available=available,start=picture_start,end=end)),flush=True)
        assert needed<=available,('Picture source exceeds actual funded pool',needed,available)
        source=source.replace('.segment "BUILD"','.segment "BUILD"\n lda #$ff\n sta $02ff',1)
        source=source.replace(' lda #10\n sta R2',' lda #7\n sta R2')
        source=source.replace(' lda #$2b\n sta R4',' lda #$2c\n sta R4')
        start_status=source.index('.segment "STATUS_TEXT"');end_status=source.index('.segment "REMOTE"')
        data=b''.join(Names.glyphs(v)for v in('BGM OFF','BGM ON ','SFX OFF','SFX ON '))+b'\x24'*4+bytes((0x3f,0x11,3,0x27,0x16,0x18))
        source=source[:start_status]+'.segment "STATUS_TEXT"\n .byte '+','.join(map(str,data))+'\n'+source[end_status:]
        return decl+source+PIC,slots
    def patch(self,image):
        super().patch(image)
        at=off(99,self.symbols['StatusPtrs']);image[at:at+4]=bytes(0x6f+7*i for i in range(4))
        assert image[off(99,0xa416)]==24
        image[off(99,0xa416)]=18;image[off(99,0xa41e)]=0x87
        for pc,target,before in((0xa3a7,'PictureQueue',bytes.fromhex('aec973')),(0xa21b,'VariantReturn',bytes.fromhex('adca73'))):
            at=off(99,pc);assert image[at:at+3]==before,(hex(pc),image[at:at+3].hex())
            image[at:at+3]=b'\x4c'+self.symbols[target].to_bytes(2,'little')


def measure(raw):
    return Nav.build(raw,Custom(raw))


def build(raw):
    raw=bytes(raw)
    assert raw[off(111,Shared.ORIGIN):off(111,Shared.END)]==Shared.program()['image'],'Names and shared worker must precede BGM pictures'
    custom=Custom(raw);built=Nav.build(raw,custom);image=bytearray(built['image'])
    image=Atomic.compose(bytes(image));built.update(image=image,journal=Nav.journal(raw,image))
    _JOURNALS.append(built['journal'])
    all_labels=[c[2].rstrip(b'\x24')for r in Huff.Five.semantic(raw)[0]for c in r['common']+r['native']]+[x.rstrip(b'\x24')for x in Huff.Five.semantic(raw)[1][1]]
    assert max(map(len,all_labels))==18,'All authored cue labels fit the18-glyph field without truncation'
    used=built['metadata']['code_bytes']['REMOTE']+built['metadata']['code_bytes']['PICTURE'];start=custom.remote_origin+used
    built['metadata'].update(kind='Private organized BGM with staged canonical pictures; source qualification pending',
        remote_banks=custom.tags[1:],actual_Hero_changes_only=True,hero_PPU=0x20c8,hero_glyphs=16,
        dynamic_command_bytes=50,track_glyphs=18,track_PPU=0x2287,type_status_PPU=0x222c,portrait_Y_delta=-72,shared_music_names=Remote.SHARED,
        duplicate_Zelda_SFX_label='ZELDA II COMMON',picture_context_addresses=list(custom.packed['context_addresses']),
        funded_pool_free_start=start,funded_pool_free_end_exclusive=Huff.FINISH-18,funded_pool_free_bytes=Huff.FINISH-18-start,
        busy_CHR_guard=[127,Atomic.START,Atomic.END],remote_name_copy='A99 nativeLine with saved/restored C data mapping; no E helper dependency',
        picture_entry='Stopped domain only: withdraw4015/5015/4011 before selectingE127, then beginlogicalCHR/OAM mutation. Cachedactiveplayback keeps itsEview.',
        hidden_OAM_context='43 non-Y bytes in slots48..63; hardware-hiddenY remainF8, cache uses02FF. Original nested callback stack depth is retained.',
        normal_producer_scope='Initialized stopped title browser, real retained menu preferences saved/restored; no active gameplay/lives context is borrowed.')
    return built


def is_picture(raw):return Prior.word(raw,0xa203)==Prior.START+75*4+38 and raw[off(99,0xa21b)]==0x4c


def owned_journal(image):
    candidates=list(reversed(_JOURNALS))
    for path in(Path('docs/qa/bgm-ui-source-1214.json'),Path('build/shared-attribute-render-1214/receipt.json')):
        if path.exists():
            q=json.loads(path.read_bytes()).get('BGM_UI_pictures_1214',{});candidates.append(q.get('journal',[]))
    for records in candidates:
        if records and all(image[r['offset']:r['offset']+len(bytes.fromhex(r['after']))]==bytes.fromhex(r['after'])for r in records):return records
    raise AssertionError('Exact browser-owned byte journal required for this descendant')


def compose(raw):
    if is_picture(raw):owned_journal(raw);return bytes(raw)
    return build(raw)['image']


def inverse(image,records=None):
    records=owned_journal(image)if records is None else records;result=bytearray(image)
    for row in records:
        at=row['offset'];before,after=bytes.fromhex(row['before']),bytes.fromhex(row['after'])
        assert result[at:at+len(after)]==after,('Exact browser-owned inverse preimage',at)
        result[at:at+len(before)]=before
    assert Huff.Five.bank_hash(result)==Huff.Five.PARENT_BANK
    return bytes(result)
