"""Alphabetical stable-ID BGM navigation and an organized text/image layout.

This component supplies navigation/layout only; the source-stage record must
not be presented as a completed portrait or interrupt qualification.
Playback IDs/cues/variants stay literal. Music hides aliases1/28/47; SFX keeps
all75 profiles. Its exact local undo journal is retained in the one receipt.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import component_bgm_ui_huffman_1214 as Huff
import compose_roster_canonical_names_1214 as Names

Prior=Huff.Prior
H=lambda b:sha256(b).hexdigest()
off=Prior.off
ALIAS={'SAMUS':'SAMUS ARAN','BILL':'BILL RIZER','LANCE':'LANCE BEAN','SIMON':'SIMON BELMONT','SCROOGE':'SCROOGE MCDUCK','RYU':'RYU HAYABUSA','SOPHIA':'SOPHIA III'}
MUSIC_ALIAS={1:0,28:27,47:8}
SHARED={0:'MARIO AND LUIGI',27:'SMB3 MARIO AND LUIGI'}
_JOURNALS={}


def text(glyphs):return Names.words(glyphs).rstrip()
def is_navigation(raw):return Prior.Old.chunk(raw,0xa3c0,3)==bytes.fromhex('20c6a3')


def semantic(raw):
    if not is_navigation(raw):return Huff.semantic(raw)
    def layout(image):
        count=75;lo=Prior.word(image,0xa203);hi=Prior.word(image,0xa401);values=Prior.word(image,0xad7d);desc=Prior.word(image,0xb511)
        assert lo==Prior.START+4*count and hi-lo==21 and desc-values==16
        return count,lo,hi,values,desc
    with patch.object(Prior,'layout',layout),patch.object(Prior,'label',Huff.label):return tuple(Prior.read_rows(raw)),Prior.music(raw)


def read_rows(raw):return list(semantic(raw)[0])
def music(raw):return semantic(raw)[1]
def label(raw,pc,width):return Huff.label(raw,pc,width)


def visible_rows(raw,kind=0):
    rows=read_rows(raw)
    order=sorted(range(len(rows)),key=lambda i:(text(rows[i]['name']),i))
    return [dict(old_id=i,name=SHARED.get(i,text(rows[i]['name']))if not kind else text(rows[i]['name']))
            for i in order if kind or i not in MUSIC_ALIAS]


def journal(old,new):
    result=[];at=0
    while at<len(old):
        if old[at]==new[at]:at+=1;continue
        start=at
        while at<len(old)and old[at]!=new[at]:at+=1
        result.append(dict(offset=start,before=old[start:at].hex(),after=new[start:at].hex()))
    return result


def undo(image,records):
    result=bytearray(image);start=off(99,0xa000)
    for record in records:
        at=record['offset'];before=bytes.fromhex(record['before']);after=bytes.fromhex(record['after'])
        assert len(before)==len(after)and start<=at and at+len(after)<=start+8192
        assert result[at:at+len(after)]==after,('Exact navigation-owned descendant bytes',at)
        result[at:at+len(before)]=before
    assert Huff.Five.bank_hash(result)==Huff.Five.PARENT_BANK
    return bytes(result)


def inverse(image,records=None):
    if records is None:records=_JOURNALS.get(Huff.Five.bank_hash(image))
    if records is None:
        for path in(Path('docs/qa/bgm-ui-source-1214.json'),Path('build/shared-attribute-render-1214/receipt.json')):
            if not path.exists():continue
            root=json.loads(path.read_bytes());q=root.get('BGM_UI_navigation_layout_1214',root)
            if q.get('candidate_PRG99_SHA256')==Huff.Five.bank_hash(image):records=q['journal'];break
    assert records is not None,'Exact bounded source-stage journal is required for fresh-process inverse'
    return undo(image,records)


def build(raw,custom=None):
    raw=bytes(raw);base=Huff.classic(raw);original,music_data=Huff.Five.semantic(base)
    assert len(original)==75
    rows=[]
    for i,model in enumerate(original):
        name=ALIAS.get(text(model['name']),text(model['name']))
        if i==47:name='ZELDA II LINK COMMON'
        rows.append(dict(model,name=Names.glyphs(name).ljust(22,b'\x24')))
    if custom is not None:rows=custom.names(rows)
    assert all({k:v for k,v in a.items()if k!='name'}=={k:v for k,v in b.items()if k!='name'}for a,b in zip(original,rows))
    tree,codes=Huff.tree_for(original,music_data)
    packer=Prior.make if custom is None else custom.make
    shared=SHARED if custom is None else custom.SHARED
    with patch.object(Prior,'encode',lambda value:Huff.encode(value,codes)),patch.object(Prior,'TEXT',Huff.text_source()),patch.object(Prior,'music',lambda _:music_data):packed=packer(base,rows)
    data=next(record for record in packed['records']if record['PC']==Prior.START)
    blob=bytearray(data['after']);blob[Huff.FINISH-Prior.START:Huff.FINISH-Prior.START+9]=Huff.FINISH_BYTES;blob[Huff.TREE-Prior.START:Huff.TREE-Prior.START+54]=tree
    cursor=packed['metadata']['data_end'];addresses={}
    def put(name,value):
        nonlocal cursor
        addresses[name]=cursor;value=bytes(value);assert cursor+len(value)<=Huff.FINISH
        blob[cursor-Prior.START:cursor-Prior.START+len(value)]=value;cursor+=len(value)
    for i,name in shared.items():put('Group'+str(i),Huff.encode(Names.glyphs(name),codes))
    assert addresses['Group0']>>8==addresses['Group27']>>8
    directory=bytes(sorted(range(75),key=lambda i:(text(rows[i]['name']),i)))
    put('Directory',directory);put('Aliases',bytes(MUSIC_ALIAS));put('Canonical',bytes(MUSIC_ALIAS.values()));put('StatusPtrs',bytes(0x6f+10*i for i in range(4)))
    if custom is not None:custom.data(put)
    data['after']=bytes(blob);image=bytearray(Prior.apply(base,packed['records']))
    static=bytearray()
    for address,value in((0x204c,'BGM TEST'),(0x22e8,'UD HERO LR TRACK'),(0x232a,'SELECT TYPE'),(0x2364,'A PLAY START STOP B BACK')):
        glyphs=Names.glyphs(value);static.extend((address>>8,address&255,len(glyphs)));static.extend(glyphs)
    static.append(0)
    declarations='\n'.join(f'{k}=${v:04x}'for k,v in(dict(R0=3,R1=4,R2=5,R3=6,R4=7,R5=8,Hero=0x73c9,Kind=0x73ca,Index=0x73cb,Playing=0x73cc,Pressed=0x7308)|addresses).items())+'\n'
    source=f'''
.segment "BUILD"
 lda $2002
 lda #$20
 sta $2006
 lda #0
 sta $2006
 tay
 lda #$24
 ldx #4
Blank:
 sta $2007
 iny
 bne Blank
 dex
 bne Blank
 lda #$23
 sta $2006
 lda #$c0
 sta $2006
 lda #$aa
 ldx #64
Attributes:
 sta $2007
 dex
 bne Attributes
 ldy #0
StaticNext:
 lda StaticText,y
 beq BuildDone
 sta $2006
 iny
 lda StaticText,y
 sta $2006
 iny
 lda StaticText,y
 tax
 iny
StaticBytes:
 lda StaticText,y
 sta $2007
 iny
 dex
 bne StaticBytes
 jmp StaticNext
BuildDone:
 rts
StaticText:
 .byte {','.join(map(str,static))}
SortedHero:
 lda Hero
 ldx #74
FindHero:
 cmp Directory,x
 beq StepHero
 dex
 bpl FindHero
StepHero:
 lda Pressed
 and #8
 beq NextHero
 dex
 bpl CheckHero
 ldx #74
 bne CheckHero
NextHero:
 inx
 cpx #75
 bcc CheckHero
 ldx #0
CheckHero:
 ldy Directory,x
 lda Kind
 bne HeroReady
 cpy #1
 beq StepHero
 cpy #28
 beq StepHero
 cpy #47
 beq StepHero
HeroReady:
 sty Hero
 lda #0
 sta Index
 jmp $a286
.segment "NAV"
 jmp SortedHero
NormalizeMusic:
 lda Kind
 bne NormalizeDone
 ldx #2
FindAlias:
 lda Aliases,x
 cmp Hero
 beq AliasHit
 dex
 bpl FindAlias
 bmi NormalizeDone
AliasHit:
 lda Canonical,x
 sta Hero
NormalizeDone:
 jmp $a3a7
.segment "CHANGED"
 jmp NormalizeMusic
.segment "HERO_CALL"
 jsr GroupHero
.segment "GROUP"
 jmp $a3e3
GroupHero:
 lda Kind
 bne PlainHero
 txa
 beq MarioGroup
 cmp #27
 bne PlainHero
 lda #<{addresses['Group27']}
 bne SetGroup
MarioGroup:
 lda #<{addresses['Group0']}
SetGroup:
 sta R0
 lda #>{addresses['Group0']}
 sta R1
PlainHero:
 jmp $b690
.segment "STATUS"
 lda Kind
 asl
 ora Playing
 tax
 lda StatusPtrs,x
 sta R0
 lda #$a4
 sta R1
 lda #10
 sta R2
 lda #$22
 sta R3
 lda #$2b
 sta R4
 jmp $a444
.segment "STATUS_TEXT"
 .byte {','.join(map(str,b''.join(Names.glyphs(value)for value in('BGM STOP  ','BGM PLAY  ','SFX STOP  ','SFX PLAY  '))))}
'''
    slots=dict(BUILD=(0xa2c5,226),NAV=(0xa16b,32),CHANGED=(0xa296,3),HERO_CALL=(0xa3c0,3),GROUP=(0xa3c3,32),STATUS=(0xa424,32),STATUS_TEXT=(0xa46f,40))
    if custom is not None:source,slots=custom.program(source,slots,cursor,Huff.FINISH)
    program=Prior.assemble(declarations+source,slots)
    assert program['symbols']['GroupHero']==0xa3c6
    for name,(pc,capacity)in slots.items():
        code=program['images'][name];assert len(code)<=capacity
        at=off(99,pc);image[at:at+capacity]=code.ljust(capacity,b'\xea')
    for pc,value in((0xa3b9,0x20),(0xa3bd,0xc5),(0xa41a,0x22),(0xa41e,0x84)):
        image[off(99,pc)]=value
    if custom is not None:custom.symbols=program['symbols'];custom.patch(image)
    image=bytes(image)
    reader=semantic if custom is None else custom.semantic
    assert reader(image)==(tuple(rows),music_data)
    records=journal(raw,image);assert undo(image,records)==raw
    _JOURNALS[Huff.Five.bank_hash(image)]=records
    return dict(image=image,journal=records,source=declarations+source,symbols=program['symbols'],metadata=dict(
        kind='Navigation/layout component; portraits pending',backend_rows=75,music_visible_rows=72,SFX_visible_rows=75,
        stable_old_row_ids=True,Music_aliases=MUSIC_ALIAS,canonical_aliases=ALIAS,
        duplicate_Zelda_SFX_label='ZELDA II LINK COMMON',shared_music_names=SHARED,
        code_bytes={name:len(value)for name,value in program['images'].items()},
        funded_pool_free_start=cursor,funded_pool_free_end_exclusive=Huff.FINISH,funded_pool_free_bytes=Huff.FINISH-cursor,
        dynamic_command_bytes=65,dynamic_with_maximum_known_palette17=82,queue_capacity_including_terminator=85,
        image_region=dict(top=72,bottom_inclusive=135),hero_PPU=0x20c5,type_status_PPU=0x222b,track_PPU=0x2284))


def compose(raw):
    if is_navigation(raw):inverse(raw);return bytes(raw)
    return build(raw)['image']
