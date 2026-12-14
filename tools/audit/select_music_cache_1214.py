"""Route private score fixtures from the 75-row menu and gameplay selectors."""
import json
import indexed_music_loader_1214 as I
import plan_music_rows_1214 as P
S=I.S
OUT=S.ROOT/'build/music-select-1214'
BROWSER="""
 cmp #66
 bcc EarlierRow
 sbc #60
 bne Prep
EarlierRow:
 lda $73ca
 bne ButtonDone
 lda $73c9
 cmp #18
 beq Roll
 cmp #41
 bne OlderMusic
 lda #16
 bne Prep
Roll:
 lda #15
 bne Prep
OlderMusic:
"""
GAME="""
 lda $6002
 cmp #5
 bne NotCV
 lda $5fe7
 beq Bypass
 cmp #4
 beq Getsu
 bcs Bypass
 adc #2
 bne Accepted
Getsu:
 lda #8
Accepted:
 jmp GameLoad
Bypass:
 jmp Confirm
NotCV:
 cmp #16
 bne NotMike
 lda $730b
 and #$60
 beq Confirm
 cmp #$60
 beq Confirm
 cmp #$40
 lda #10
 adc #0
 bne GameLoad
NotMike:
 cmp #43
 bne NotSonic
 lda $5ffe
 sec
 sbc #3
 cmp #2
 bcs Confirm
 adc #13
 bne GameLoad
NotSonic:
 cmp #6
 bne NotPit
 lda $5fe0
 cmp #1
 bne Confirm
 lda #16
 bne GameLoad
NotPit:
 cmp #9
 bne NotBass
 lda $5feb
 cmp #1
 bne Confirm
 lda #15
 bne GameLoad
NotBass:
 tax
 bne Plain
 lda $730a
 cmp #4
 bne Confirm
 lda #6
 bne GameLoad
Plain:
 ldx #6
Search:
 cmp Owner,x
 beq Hit
 dex
 bpl Search
 bmi Confirm
Owner: .byte 23,31,41,32,42,36,26
IndexByOwner: .byte 0,1,2,7,8,9,12
Hit:
 lda IndexByOwner,x
"""
def route(src,extra):
    assert len(extra)==9
    return typed_route(src,extra,BROWSER,GAME)
def typed_route(src,extra,browser,game):
    text=I.plan(src,extra)
    before,tail=text.split(' lda $73c9\n cmp #67')
    _,tail=tail.split(' lda $73c9\n cmp #10')
    text=before+' lda $73c9'+browser+' cmp #10'+tail
    before,tail=text.split('\nGame:\n pha')
    _,tail=tail.split('\nGameLoad:')
    text=before+'\nGame:\n pha\n txa\n pha'+game+'GameLoad:'+tail
    text=text.replace('Confirm:\n pla','Confirm:\n pla\n tax\n pla')
    text=text.replace(' lda $00\n pha\n lda $01\n pha\n lda $02\n pha\n lda $03\n pha',''' ldx #3
SaveZ:
 lda $00,x
 pha
 dex
 bpl SaveZ''').replace(' pla\n sta $03\n pla\n sta $02\n pla\n sta $01\n pla\n sta $00',''' ldx #0
PopZ:
 pla
 sta $00,x
 inx
 cpx #4
 bne PopZ''')
    head,tables=text.split('StreamStart:')
    descriptors,rest=tables.split('\nRoute:')
    return (head+'\nRoute:'+rest+'\nStreamStart:'+descriptors+'\n').replace(
        ' tax\n bne NotSunny\n jmp RestoreSunny\nNotSunny:', ' tax')
def assemble(extra):
    return S.assemble(extend=lambda src:route(src,extra))

def choices(obj):
    hook=obj['images']['HOOK']
    z=obj['symbols']
    def select(kind,values):
        data=[0]*65536
        data[S.START:S.START+len(hook)]=hook
        for addr,v in values.items():data[addr]=v
        c=S.D.NesMPU(memory=data,pc=z[kind])
        c.a=0xb6
        c.sp=0xc7
        for _ in range(100):
            if c.pc==z['LoadIfNeeded']:return c.a
            if c.pc==0x15a:
                assert data[0x16a]==0xb6 and c.sp==0xc7
                return None
            c.step()
        raise AssertionError(hex(c.pc))
    return select
def test(raw):
    assert S.H(raw)==I.PIN
    rows,new=P.proposed(raw)
    assert len(rows+new)==75
    fixture=[(1,[(128+4*i+j,0)for j in range(4)]) for i in range(9)]
    obj=assemble(fixture)
    select=choices(obj)
    browser={10:3,11:4,12:5,18:15,41:16,42:0,65:2}
    browser.update({i:1 for i in range(61,65)})
    browser.update({i:i-60 for i in range(66,75)})
    checked=0
    for i in range(75):
        for kind in (0,1):
            for action in (0,16,32,64,128,144):
                actual=select('Browser',{0x7308:action,0x73ca:kind,0x73c9:i})
                expected=browser.get(i) if action==128 and (not kind or i>=66) else None
                assert actual==expected,(i,kind,action,actual,expected)
                checked+=1
    direct={23:0,31:1,41:2,32:7,42:8,36:9,26:12}
    for rawid in range(44):
        assert select('Game',{0x6002:rawid})==direct.get(rawid),rawid
    for rawid,ptr,targets in [(0,0x730a,{4:6}),(5,0x5fe7,{1:3,2:4,3:5,4:8}),
                 (6,0x5fe0,{1:16}),(9,0x5feb,{1:15}),(16,0x730b,{32:10,64:11}),(43,0x5ffe,{3:13,4:14})]:
        for v in range(256):
            value=v&96 if rawid==16 else v
            actual=select('Game',{0x6002:rawid,ptr:v})
            assert actual==targets.get(value),(rawid,v,actual)
    for i in (18,41,*range(68,75)):
        r=(rows+new)[i]
        assert select('Game',{0x6002:r['raw_id'],r['variant_pointer']:r['variant_value']})==browser[i]
    return dict(parent=I.PIN,bytes={k:len(v)for k,v in obj['images'].items()},
                browser=checked,game=44+6*256,scope='CPU routing before cold load. Synthetic directory. No audio playback claim.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    print(result)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
