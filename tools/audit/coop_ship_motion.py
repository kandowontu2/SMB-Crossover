"""Compare matched ships on identical directional input in open air."""
import coop_ship_buttons as prev
from coop_ship_buttons import SHIPS,QA,read,H,assemble,at,CHR,PAGES

def observe(image,n,key):
    import coop_mini_walk as mini
    def track(t,h):
        start=t.index(' emu.setInput({right=(n>=50')
        stop=t.index('},1,1)',start)+len('},1,1)')
        inputs="""
 local pad={up=n>=54 and n<87,down=n>=116 and n<165,
     right=n>=70 and n<84,left=n>=130 and n<140,a=n>=40 and n<115 or n>=120 and n<160 and n%12<4}
 emu.setInput(pad,0,0)
 emu.setInput(pad,1,1)"""
        t=t[:start]+inputs+t[stop:]
        return t.replace('if update==30 then qm.origin=',"""
  qm.motion=qm.motion or {}
  qm.shipMotion=true
  if update>=35 and update<=112 then
   table.insert(qm.motion,{update,r(0xdc),r(0xdd),r(0x5d40),r(0x5d00),r(0x6d9d),r(0x6d9e),
    r(0x5dd8),r(0x5dd6),r(0x5dec),r(0x6da3),r(0x71f),r(0x6db6),r(0x6dac),r(0x6dad)})
  end
  if update==30 then qm.origin=""")
    name='shipmotion-'+key+str(n)
    mini.observe(image,SHIPS[n],name,transform=track)
    print(SHIPS[n],read(name)['checks']['motion'][::16],flush=True)


SOURCE="""
cmp #$09
beq @pit
cmp #$21
beq @kirby
cmp #$23
beq @extra
jmp $bf00
kirby:
.hex ad0607d015a5dd2908f00ca2fe8e9f5dada35d290269518db85d4cb9c4
pit:
jsr $c4b9
lda $0706
bne @stop
lda $5d9f
bne @air
jsr $c7dc
beq @air
lda #$3c
sta $5db8
bne @stop
air:
lda $5daa
cmp #$02
bne @stop
lda $dd
and #$84
cmp #$80
bne @stop
lda $5db8
beq @stop
lda $5d9f
bpl @lift
cmp #$fe
bcc @stop
lift:
dec $5db8
lda $5da3
and #$03
eor #$01
cmp #$01
lda #$ff
adc #$00
ora #$fe
sta $5d9f
stop:
clc
rts
extra:
ldx $076b
txa
tay
sec
sbc #$1d
cmp #$02
bcc @ship
sbc #$17
cmp #$02
bcc @ship
jmp $a7ad
ship:
ldx #$ff
stx $5dab
inx
stx $5d9f
lda $dd
and #$c0
bpl @reset
dec $5da3
bpl @wait
ldx #$13
cpy #$35
beq @reset
; Parodius raises the first repeat on held update 64, then every 64.
ldx #$3f
bit $5da0
bmi @reset
dex
reset:
stx $5da3
.hex 2c
wait:
and #$40
sta $5db6
; When both are ships P1 scrolls one pixel per update. Keep the
; partner in screen coordinates. Walking leads still use world space.
lda $6002
cmp #$12
bne @horizontal
lda $071f
cmp $5db7
beq @horizontal
inc $5d9d
horizontal:
jsr $c4db
lda #$00
sta $5da2
lda $dd
sta $5da0
and #$0c
cmp #$08
beq @rise
cmp #$04
bne @done
lda $5d9e
cmp #$d0
bcs @done
jsr $c7dc
bne @done
inc $5d9e
inc $5d9f
bne @done
rise:
lda $5d9e
beq @done
jsr $c7b2
sec
sbc #$01
jsr $c7ea
bne @done
dec $5d9e
dec $5d9f
done:
sec
rts
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    p=CHR+PAGES[5]*1024
    q=CHR+PAGES[4]*1024+0xf8
    assert parent[q:q+3]==bytes.fromhex('4cabb4')
    out[q:q+3]=assemble('jmp $b400',0xb0f8)
    body=assemble(SOURCE,0xb400)
    assert parent[p+14:p+43] in body
    assert len(body)<=271,len(body)
    out[p:p+271]=body.ljust(271,b'\xea')
    return bytes(out)


def compare(parent,image):
    from coop_guest_marios import NAMES,g
    from coop_full_selector import PARTNERS
    from itertools import product
    from coop_giant_mixed import MixedBus
    class Bus(MixedBus):
        def __init__(self,data):
            self.last=data[CHR+934*1024:CHR+935*1024]
            super().__init__(data)
        def map(self,index,tag):
            super().map(index,tag)
            if tag==12:list.__setitem__(self,slice(0xbc00,0xc000),self.last)
    old,new=Bus(parent),Bus(image)
    other=0
    for name in (*NAMES,*PARTNERS):
        if name in SHIPS:continue
        phases=range(4) if name in ('PIT','GB PIT','KIRBY') else [0]
        for pad,phase,vy in product((0,1,2,4,8,64,128,136,192),phases,(-1,1)):
            states=[]
            for m in (old,new):
                m[:256]=bytes(256)
                m[0x200:0x800]=bytes(1536)
                m[0x145]=171
                m[0x768]=PARTNERS.get(name,35)
                m[0x76b]=NAMES.index(name) if name in NAMES else int(name=='GB PIT')
                m[0x5d9c:0x5dbd]=bytes(33)
                m[0x5d9d],m[0x5d9e],m[0x5d9f]=96,144,vy&255
                m[0xdd],m[0x5da3],m[0x5db8],m[0x5daa]=pad,phase,53,2
                try:carry,_=g.tick(m)
                except AssertionError as e:raise AssertionError((name,pad,vy,m.maps,m.cpu.sp)) from e
                states.append((m[0x5d9c:0x5dbd],carry))
            assert states[0]==states[1],(name,phase,vy,pad,states)
            other+=1
    ticks=0
    for name in SHIPS:
        new[0x768],new[0x76b]=35,NAMES.index(name)
        new[0x5d9c:0x5dbd]=bytes(33)
        for pad in (64,128,192,0,192):
            for k in range(140):
                new[0xdd]=pad
                new[0x5d9d],new[0x5d9e]=96,144
                g.tick(new)
                assert new[0x5da0]==new[0xdd]==pad
                assert new[0x5db6]&64==pad&64
                pressed=ticks%700
                held=pressed-140 if pressed<420 else pressed-560
                fire=held%20==0 if name==SHIPS[0] else held==0 or held%64==63
                assert bool(new[0x5db6]&128)==bool(pad&128 and fire),(name,k,pad,held)
                ticks+=1
    return dict(other_inputs=other,trigger_updates=ticks)


def mixed(image,n):
    import coop_mini_walk as mini
    def track(t,h):
        t=t.replace('b=n>=40 and n<155,a=false','b=false,a=n>=40 and n<155')
        return t.replace('if update==30 then qm.origin=',"""
  qm.shipMotion=true
  qm.motion=qm.motion or {}
  if update>=35 and update<=112 then
   table.insert(qm.motion,{update,r(0xdc),r(0xdd),r(0x75),r(0xbd),r(0x5d9d),r(0x5d9e),
    r(0x75b),r(0x768),r(0x5da2),r(0x5da3),r(0x71f),r(0x5db6),r(0x5dac),r(0x5dad)})
  end
  if update==30 then qm.origin=""")
    mini.observe(image,SHIPS[n],'shipmotion-mixed'+str(n),mirror=False,transform=track)


CHILD='be9e86bb63b32acf1e21850cd82b5a3d942beb87d0bf40f630d6827f051f4360'

def build():
    return compose(prev.build())

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD
    proof=dict(private_only=True,mapper_SHA256=PIN,candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,
               cpu=compare(parent,image),ships={},remaining=[
               'Parodius diagonal speed needs fractional motion',
               'P2 weapon behavior, capsules, meter and B upgrades',
               'Stage clears with new speed and hardware tests'])
    for n,ship in enumerate(SHIPS):
        def load(tag):
            row=read('shipmotion-'+tag+str(n))
            assert row['candidate_SHA256']==(prev.CHILD if tag=='before' else CHILD)
            assert row['name']==ship
            return row['checks']['motion']
        before=load('before')
        assert before[-1][6]==126 and before[-1][5]<before[0][5]
        after=load('after')
        for rows in (after,load('mixed')):
            assert [r[0] for r in rows]==list(range(35,113))
            assert [r[0] for r in rows if r[12]&128]==([41,61,81,101] if n==0 else [41,104])
            assert any(r[13] or r[14] for r in rows)
            for a,b in zip(rows,rows[1:]):
                assert b[5]-a[5]==int(bool(b[2]&1)),(ship,a,b)
                assert a[6]-b[6]==int(bool(b[2]&8)),(ship,a,b)
        assert all(r[1]==r[2] for r in after)
        assert all((r[5]-r[3],r[6]-r[4])==(16,40) for r in after if not n or r[0]<71)
        assert after[-1][11]-after[0][11]==77
        end=after[-1]
        proof['ships'][ship]=dict(matched_updates=len(after),mixed_updates=len(after),
            extra_diagonal_pixels=[end[5]-end[3]-16,end[4]+40-end[6]],
            fire_requests=[r[0] for r in after if r[12]&128])
    (QA/'coop-shipmotion-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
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
