"""Bounded title-browser publications in the existing A99 source envelope.

A changed hero publishes its palette, picture and name together.  The next
idle input publishes cue/status without a CHR reload.  Input actions on an
unchanged hero publish cue/status directly.  No imported E image is edited.
The one pending flag uses an already hardware-hidden OAM X cell, not WRAM.
This is a private source candidate until its coupled and interrupt gates pass.
"""
from pathlib import Path
from unittest.mock import patch
import inspect,json
import component_bgm_pictures_1214 as Base

H,off=Base.H,Base.off
PENDING=0x02fb
_JOURNALS=[]

GROUP='''
.segment "GROUP"
PictureQueue:
 lda $73c9
 asl a
 ora $73ca
 cmp $02ff
 beq DetailsQueue
 sta $02ff
 jsr Picture
 ; RestoreBrowser ends with DEX from zero, so X=$ff here.
 stx $02fb
 ldx $73c9
 jmp $a3aa
DetailsQueue:
 lsr $02fb
 bpl $a3e3
'''

SHARED_NAME='''GroupHero:
 lda $73ca
 bne PlainHero
 txa
 beq SharedHero
 cmp #27
 bne PlainHero
SharedHero:
 and #9
 clc
 adc #<Group0
 sta R0
 lda #11
 sta R1
PlainHero:
'''

CONTEXT='''ContextCell:
 pha
 txa
 asl a
 cmp #32
 and #30
 rol a
 ora #$c0
 tay
 iny
 pla
 rts
'''


class Custom(Base.Custom):
    def program(self,source,slots,start,end):
        source,slots=super().program(source,slots,start,end)
        a=source.index('.segment "GROUP"');b=source.index('.segment "STATUS"',a)
        source=source[:a]+GROUP+source[b:]
        # Shared names occupy adjacent encoded strings, nine bytes apart.
        # This checked layout is the reason AND9 yields the second offset.
        source=source.replace('RemoteHeroLine:\n',SHARED_NAME+'RemoteHeroLine:\n',1)
        a=source.index('PictureQueue:\n',source.index('.segment "PICTURE"'))
        b=source.index('Picture:\n',a)
        source=source[:a]+source[b:]
        a=source.index('ContextCell:\n');b=source.index('.segment "PROFILE"',a)
        source=source[:a]+CONTEXT+source[b:]
        source+='''
.segment "DELTA_IDLE"
DeltaIdle:
 lda $02fb
 bpl IdleDone
 jmp $a3a7
IdleDone:
 rts
DeltaRawId:
 lda EncodedHeroIds,x
 and #63
 rts
'''
        slots=dict(slots,DELTA_IDLE=(0xa299,16))
        origin,capacity=slots['REMOTE'];p=Base.Prior.assemble('R0=3\nR1=4\nGroup0=$ab2c\n'+'.segment "MEASURE"\n'+SHARED_NAME,{'MEASURE':(origin,128)})
        size=len(p['images']['MEASURE']);assert size==23,size
        slots['REMOTE']=(origin,capacity+size)
        origin,capacity=slots['PICTURE'];slots['PICTURE']=(origin+size,capacity-size)
        return source,slots

    def patch(self,image):
        super().patch(image)
        assert self.symbols['PictureQueue']==0xa3c3
        assert self.symbols['DeltaRawId']==0xa2a2
        assert self.symbols['Group27']-self.symbols['Group0']==9
        assert (self.symbols['Group0']>>8)&31==11
        # The name-high getter's sole presentation caller is a same-sized
        # direct indexed load.  Its retired bytes fund the idle continuation.
        at=off(99,0xa3af);assert image[at:at+3]==bytes.fromhex('209da2')
        image[at:at+3]=b'\xbd'+(Base.Prior.START+75*3).to_bytes(2,'little')
        # Name publication is the whole first phase.  Its tail return belongs
        # directly to the original Queue caller; no local JSR frame remains.
        at=off(99,0xa3c0);assert image[at]==0x20;image[at]=0x4c
        # Actual private Count and raw-ID callers emitted by the source packer.
        # The exact two raw-ID heads are retained in the build metadata.
        begin=off(99,0xa000);bank=bytes(image[begin:begin+8192]);calls=[]
        for old,target,want in((bytes.fromhex('209aa2'),0xb500,1),(bytes.fromhex('20a1a2'),self.symbols['DeltaRawId'],2)):
            hits=[i for i in range(len(bank)-2)if bank[i:i+3]==old]
            assert len(hits)==want,('Exact current authored caller count',old.hex(),hits)
            for i in hits:
                image[begin+i:begin+i+3]=b'\x20'+target.to_bytes(2,'little');calls.append(dict(PC=0xa000+i,old=old.hex(),new_target=target))
        self.delta_calls=calls


def build(raw):
    # Base navigation's historical fixed GroupHero assertion is its only
    # altered compiler statement.  All actual placement is still assembled
    # against the same owned slots and checked byte capacities.
    source=inspect.getsource(Base.Nav.build)
    before="    assert program['symbols']['GroupHero']==0xa3c6"
    assert source.count(before)==1
    compiler_source=source.replace(before,"    assert program['symbols']['GroupHero']<program['symbols']['RemoteHeroLine']")
    env=dict(vars(Base.Nav));exec(compile(compiler_source,__file__+'::checked-navigation-compiler','exec'),env)
    with patch.object(Base,'Custom',Custom),patch.object(Base.Nav,'build',env['build']):
        built=Base.build(raw)
    assert built['metadata']['funded_pool_free_bytes']==1,built['metadata']
    built['metadata'].update(kind='Private delta-publication browser; qualification pending',
        delta_pending_hidden_OAM=PENDING,delta_pending_mask=128,hero_cache_key='2*stableHero+Kind; FF is outside0..149',
        hero_change_commands='Palette plus16-glyph hero name; picture/CHR/OAM atomic with that name',
        next_idle_commands='18-glyph cue plus7-glyph type/status; no picture/CHR rebuild',
        cached_action_commands='Cue/status only',hero_change_maximum_queue_bytes=31,cached_queue_bytes=31,
        dynamic_command_bytes=None,compiler_derivation_SHA256=H(compiler_source.encode()),
        source_SHA256=H(Path(__file__).read_bytes()))
    _JOURNALS.append(built['journal'])
    return built


def is_delta(raw):return bytes(raw[off(99,0xa299):off(99,0xa299)+3])==bytes.fromhex('adfb02')


def owned_journal(image):
    candidates=list(reversed(_JOURNALS))
    for path in(Path('docs/qa/bgm-ui-source-1214.json'),Path('build/shared-attribute-render-1214/receipt.json')):
        if path.exists():
            outer=json.loads(path.read_bytes())
            for key in('BGM_UI_delta_1214','BGM_UI_delta_layout_1214'):candidates.append(outer.get(key,{}).get('journal',[]))
    for rows in candidates:
        if rows and all(image[r['offset']:r['offset']+len(bytes.fromhex(r['after']))]==bytes.fromhex(r['after'])for r in rows):return rows
    raise AssertionError('Exact delta-browser journal is required for this descendant')


def compose(raw):
    if is_delta(raw):owned_journal(raw);return bytes(raw)
    return build(raw)['image']


def inverse(image,records=None):return Base.inverse(image,owned_journal(image)if records is None else records)
