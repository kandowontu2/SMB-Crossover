"""P2 Scrooge's forward swing. Reuse only the existing cane and selector envelopes."""
from unittest.mock import patch
import coop_partner_cane as prev
import coop_partner_skin as skin
from coop_partner_cane import CHR,PAGES,BASE,assemble,H,read,QA

# 98..CE encode the 55 extended indices. CF distinguishes GB Pit.
# Recomputing the shift from the mask costs at most seven iterations.
def menu(rows,names,start):
    s=skin.compact.source(rows,names)
    # Only the validated mode 2, phase 1/2 branch calls status.
    s=s[:s.index('status:\n')]+'status:\nldx $076a\n'+s[s.index('valid:\nlda $dc'):]
    s=s.replace('cmp #$12\nbne @ordinary\nlda #$00','eor #$12\nbne @ordinary')
    s=s.replace('sty $b81f\njsr @status','tya\npha\njsr @status\npla\ntay').replace('ldy $b81f\n','')
    owners,tail=s.split('owners:\n.hex ')
    ids,v=tail.split('\nvariants:\n.hex ')
    variants,fields=v.split('\nfieldLow:')
    data=bytearray()
    for a,b in zip(bytes.fromhex(ids),bytes.fromhex(variants)):
        assert a==35 and b<55 or not 152<=a<=207 and (not b or a==9 and b==1)
        data.append(152+b if a==35 else 207 if b else a)
    assert len(data)==102
    s=owners.replace('lda @variants,y','jsr @variant').replace('lda @owners,y\nrts','''lda @owners,y
cmp #$98
bcc @direct
cmp #$cf
beq @gb
bcs @direct
lda #$23
rts
gb:
lda #$09
direct:
ora #$00
rts
variant:
lda @owners,y
sec
sbc #$98
bcc @zero
cmp #$37
bcc @return
beq @one
zero:
lda #$00
rts
one:
lda #$01
return:
rts''')
    s=s[:s.index('ldy @fieldShift,x')]+'''sta $04
lda @fieldMask,x
shift:
lsr a
bcs @ready
lsr $04
bcc @shift
ready:
ldx $04
'''+s[s.index('pla\nsta $04\npla\nsta $03'):]
    s+='owners:\n.hex '+data.hex()+'\nfieldLow:'+fields.split('fieldShift:')[0]
    return bytes(assemble(s,start))

SWING="""
pogo:
lda $5da4
lsr a
bcc @end
bit $dd
bvc @end
lda $5d9f
bne @end
lda $5d9e
and #$0f
bne @end
lda $5d9d
clc
adc #$08
sta $06
lda $5d9e
adc #$10
jsr PROBE
lda #$15
rts
forward:
lda $5dad
bne @end
lda $5dac
sec
sbc #$02
cmp #$06
bcs @end
lda $5d9d
bit $5da2
bvs @left
adc #$18
bcs @end
bcc @local
left:
sec
sbc #$08
bcc @end
beq @end
local:
sta $06
lda $5d9e
clc
adc #$08
bcs @end
jsr PROBE
bcs @hit
lda $5d9e
adc #$01
jsr PROBE
bcc @end
hit:
inc $5dad
end:
lda #$15
rts
"""
BODY="""
lda $0768
cmp #$15
bne @exit
lda $0706
ora $5dba
ora $0781
bne @done
lda $0753
beq @done
lda $04ae
cmp #$28
bcs @done
lda $dd
and #$04
beq @forward
jmp POGO
forward:
jmp SWING
done:
lda #$15
exit:
rts
probe:
sec
sbc #$20
cmp #$d0
bcs @miss
and #$f0
sta $05
lda $06
adc $071f
"""+prev.PROBE.split('adc $071f\n')[1].split('done:\n')[0]+"""
miss:
clc
rts
"""+prev.PROBE.split('exit:\nrts\n')[1].split('lda #$07')[0].replace('@done','@miss')+"""
lda $06
sec
sbc $5d9d
sec
sbc #$01
bpl @off
sec
sbc #$01
off:
sta $5da5
jsr $a821
bcs @ok
lda #$00
sta $5dba
clc
rts
brick:
jsr $bba4
ok:
sec
rts
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    _,_,_,rows,_,meta=skin.checks.assemble()
    start=meta['menu']
    with skin.extended():
        old=skin.code(rows,meta['names'],start)
        new=menu(rows,meta['names'],start)
    pos=CHR+PAGES[3]*1024+start-0xac00
    assert parent[pos:pos+len(old)]==old
    base=start+len(new)
    forward=assemble(SWING.replace('PROBE','$be00')+'\njmp @forward',base)[-2:]
    body=BODY.replace('SWING',f'${int.from_bytes(forward,"little"):04x}').replace('POGO',f'${base:04x}')
    code=assemble(body,0xbe00)
    probe=assemble(body+'\njmp @probe',0xbe00)[-2:]
    swing=assemble(SWING.replace('PROBE',f'${int.from_bytes(probe,"little"):04x}'),start+len(new))
    assert len(code)<=165 and len(new)+len(swing)<=len(old),(len(code),len(swing),len(old)-len(new))
    out=bytearray(parent)
    out[pos:pos+len(old)]=(new+swing).ljust(len(old),b'\xea')
    out[BASE+512:BASE+677]=code.ljust(165,b'\xea')
    return bytes(out)

def build():
    return compose(prev.build())

def play(image,left=False,lead='MARIO',delay=3):
    if left:delay+=62
    def route(text):
        return text.replace('dt>=18 and dt<82',f'dt>={delay} and dt<{delay+2}').replace(
            'down=pogo,b=pogo','left='+('dt>=62 and dt<65' if left else 'false')+',b=pogo').replace(
            'x<280','x<280 and dt<62').replace('dt>=0 and dt<12','(dt>=0 and dt<12) or (dt>=62 and dt<74)' if left else 'dt>=0 and dt<12').replace(
            'px<170','px<193').replace('r(0x27),r(0x28)','r(0x5dac),r(0x5dad)')
    prev.play(image,lead,218 if left else 237,280 if left else 237,'swing-'+('left' if left else 'right'),route)

CHILD='15aca8d211a86bfa2746925e99914ff969b09b5c9c9d218f51a7d1cea19b918a'

def qualify():
    import json
    from coop_edn8_pair import PIN
    image=build()
    assert H(image)==CHILD and read('cane-gate')['candidate_SHA256']==prev.CHILD
    with patch.object(skin,'code',menu):
        pairs=skin.matrix(image)
    assert pairs['pairs']==10404 and pairs['duplicates']==102 and pairs['gateway']['matches']==102
    strikes={}
    for side,dx in [('right',23),('left',246),('pogo',7)]:
        row=read('rygar-swing-'+side+'-mario')
        assert row['passed'] and row['candidate_SHA256']==CHILD
        trace=row['trace']
        assert trace[0][5]==192 and trace[-1][5]==196
        hit=next(r for r in trace if r[5]!=192)
        assert hit[14]==[192,256,112,976,dx,hit[3],0,1] and hit[10]==21
        if side=='pogo':
            assert hit[3:5]==[128,250] and hit[11]&68==68
        else:
            assert hit[6:8]==[7,1] and any(r[11]&64 for r in trace if r[0]<hit[0])
            assert 256<=hit[2]+(24 if side=='right' else -8)<272
        strikes[side]=dict(update=hit[0],partner_x=hit[2],partner_y=hit[3],block_x=256,block_y=144)
    for pose in ('standing','duck'):
        row=read('rygar-swing-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-cane-'+pose)['trace']
    stage=read('swing-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
        private_only=True,menu=pairs,strikes=strikes,forward=prev.block_checks(image,True),
        pogo=prev.block_checks(image),stomps=prev.prev.collisions(image),
        bootstrap=prev.prev.previous.prev.mount(image),
        scope='Both approaches to the first coin block and Down+B in Mesen. Other tiles, screen limits and active frames simulated. No hardware test.')
    (QA/'coop-swing-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prev.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
