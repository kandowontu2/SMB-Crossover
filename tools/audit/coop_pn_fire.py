"""Partner Parodius actor engine and direct DK atlas on private MMC5."""
import coop_ship_guard as prev
from coop_ship_guard import QA,H,at,packet,CHR,PAGES,assemble,read,call

PARENT=prev.CHILD
CHILD='1749b71a6e44505b7d4f265152517cfe246de308833f70e27133a9e40d765829'


def atlas(image):
    from coop_multibody_sources import extra_inputs, repack_seven, Atlas, flip_pair
    out=bytearray(image)
    old=packet(image)
    source=Atlas(image)
    records=repack_seven(image)['records']
    keep=('ROLL','TWINBEE')
    used=sorted({v&62 for name in keep for v in records[name][2::3]})
    assert len(used)==14
    remap={v:36+2*k for k,v in enumerate(used)}
    start=CHR+1018*1024
    out[start+288:start+1024]=bytes(288)+b''.join(source.tile(1018,k) for k in used)
    parts=extra_inputs(image)['DONKEY KONG']['pieces']
    for name,idx,off in (('DONKEY KONG',11,0x511),('ROLL',36,0x6e9),('TWINBEE',52,0x79e)):
        assert old[326+idx]+(old[381+idx]|128)*256==0xa000+off
        tiles=records[name][2::3]
        assert old[off]==250 and old[off+2:off+2+len(tiles)]==tiles
        addr=CHR+PAGES[1]*1024+off-1024
        if name=='DONKEY KONG':
            # These twelve pairs are already available on the single native page.
            out[addr]=821&255
            new=bytes(p['tile']|(p['attribute']&192) for p in parts)
        else:
            new=bytes(remap[v&62]|(v&192) for v in tiles)
        out[addr+2:addr+2+len(tiles)]=new
        for a,b in zip(tiles,new):
            for face in (0,64):
                assert flip_pair(source.tile(1018,a&62),(a&192)^face)==flip_pair(
                    Atlas(bytes(out)).tile(768+out[addr],b&62),(b&192)^face)
    return out


# Do not allocate legacy A/B shots. Match its saved B state every update.
PRE="""
lda $dd
and #$40
sta $5db6
lda #$00
sta $5db4
sta $5dac
sta $5dad
jmp $b4a1
.org b498
lda #$0d
sta $7da1
sta $5116
rts
"""

# Keep the actor's A-window code mapped only while its native tick runs.
# Its animation lookup reads C76. The local callbacks cannot use C78 then.
START="""
lda $5da6
bpl @out
ldy $076b
cpy #$35
bne @pn
out:
lda $5da6
rts
pn:
lda $071f
sta $5db7
ldx #$0d
save:
lda $00,x
pha
dex
bpl @save
lda $7da1
pha
jsr $b498
lda $d983
cmp #$b5
beq @ready
lda #$b5
sta $d983
lda #$0c
sta $d988
lda #$00
sta $dd80
ready:
inc $dd0f
lda $dde3
and #$40
beq @clear
inc $ddd6
lda $ddd6
cmp #$40
bcc @tick
ora $dde4
sta $dde4
clear:
lda #$00
sta $ddd6
tick:
lda #$cc
jsr $b49a
jmp @weapons
.org b585
; Preserve the native point query without touching the lead's projectile state.
lda $0c
ora $04
bne @empty
lda $03
cmp #$d0
bcs @empty
and #$f0
sta $07
lda $0b
adc $071f
ldy $071d
bcc @index
iny
index:
lsr a
lsr a
lsr a
lsr a
ora $07
tax
tya
lsr a
bcc @left
lda $03d0,x
bcs @cell
left:
lda $0300,x
cell:
tay
lda $ef36,y
and #$01
rts
empty:
lda #$00
rts
.org b5c2
rts
weapons:
"""+call(13,0xa8dc,False)+"""
jsr $b498
lda $ddea
beq @quiet
lda #$20
ora $0105
sta $0105
lda #$00
sta $ddea
quiet:
ldx #$1b
loop:
lda $dec4,x
bpl @next
lda $de1c,x
and #$c0
bne @next
lda $dc38,x
sec
sbc #$04
sta $5dae
lda $dc70,x
clc
adc #$1c
sta $5db0
txa
pha
lda #$80
sta $5dac
ldx #$00
"""+call(238,0xa90a,False)+"""
pla
tax
lda $5dac
bne @next
sta $dec4,x
next:
dex
bne @loop
stx $5dac
pla
jsr $b49a
restore:
pla
sta $00,x
inx
cpx #$0e
bne @restore
jmp @out
"""


def compose(parent):
    assert H(parent)==PARENT
    out=atlas(parent)
    base=CHR+PAGES[5]*1024
    def put(pc,end,src):
        code=assemble(src,pc)
        assert pc+len(code)<=end,(hex(pc),hex(pc+len(code)),hex(end))
        out[base+pc-0xb400:base+end-0xb400]=code.ljust(end-pc,b'\xea')
    put(0xb483,0xb4a1,PRE)
    put(0xb4b0,0xb4b3,'jsr $b520')
    put(0xb520,0xb640,START)
    return bytes(out)


def natural(image,index):
    import coop_ship_clone as clone
    import coop_mini_walk as mini
    from unittest.mock import patch
    observe=mini.observe
    key='pn-natural'+str(index)
    def route(rom,name,old,transform,**kw):
        def track(t,h):
            t=transform(t,h)
            helper="""
local function actor(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
local function pool()
 local n=0
 for k=1,27 do
  if actor(0x1ec4+k)>=128 then n=n+1 end
 end
 return n
end
"""
            t=t.replace('r(0x5dad)~=0 and r(0x5dac)~=0','pool()>0').replace('r(0x6dac)~=0 and r(0x6dad)~=0','pool()>0')
            t=t.replace('0x1c54),r(0xdd)}','0x1c54),r(0xdd),pool(),actor(0x1ea8),r(0x5dac),r(0x5dad)}')
            return helper+t.replace('r(0x5da7),mark','ship(0x1dd8),mark')
        return observe(rom,name,key,transform=track,**kw)
    with patch.object(mini,'observe',route),patch.object(clone,'check_natural',lambda *a:None):
        clone.natural_test(image,image,index)
    print(read(key)['checks']['motion'][:5],flush=True)
    return clone.check_natural(image,key)


def pair(image,index,gear=0):
    from unittest.mock import patch
    import coop_mini_walk as mini
    import coop_ship_fraction as flight
    native=mini.observe
    key=f'pn-weapons-{index}-{gear}'
    def redirect(rom,name,old,transform,**kw):
        def track(text,h):
            t=transform(text,h)
            t=t.replace('n>=116 and n<165', 'n>=116 and n<165 and r(0x6d9e)<192').replace(
                'r(0x6da6),r(0x6da7)','actor(0x1c54),actor(0x1c8c)')
            t=t.replace('r(0x6dac)~=0 and r(0x6dad)~=0','mask(true)>0')
            t=t.replace('r(0x6dac),r(0x6dad)','mask(false),mask(true),actor(0x1dd6),actor(0x1ddb),actor(0x1ea8),r(0x5ddb),actor(0x1dda),r(0x13c),drawn()')
            if gear:
                t=t.replace(' emu.setInput(pad,0,0)',' pad.b=n>=36 and n<39\n emu.setInput(pad,0,0)')
            return """
local function actor(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
local function r(addr) return emu.read(addr,emu.memType.nesDebug) end
local function mask(second)
 local n=0
 for k=1,27 do
  local a=second and actor(0x1ec4+k) or r(0x5ec4+k)
  if a>=128 then n=n|(1<<k) end
 end
 return n
end
local function drawn()
 local n=0
 for k=1,27 do
  if actor(0x1ec4+k)>=128 then
   for slot=0x210,0x2fc,4 do
    if r(slot)==actor(0x1c70+k)+28 and r(slot+3)==actor(0x1c38+k)-4 then n=n+1;break end
   end
  end
 end
 return n
end
""" + t
        return native(rom,name,key,transform=track,**kw)
    if gear:
        image=seed(image,gear)
    with patch.object(mini,'observe',redirect),patch.object(flight.prev,'read',lambda _:read(key)):
        flight.observe(image,index)
    rows=read(key)['checks']['motion']
    print('counts',sum(bool(r[15]) for r in rows),sum(r[14]!=r[15] for r in rows),sum(r[22] for r in rows),rows[-1],flush=True)


def seed(image,gear):
    result=bytearray(image)
    pos=image.index(bytes.fromhex('a9148de2dd'),at(75,0xb5ad),at(75,0xb7bd))
    result[pos:pos+5]=bytes([0xa9,gear,0x8d,0xda,0xdd])
    return bytes(result)


def build():
    result=compose(prev.build())
    assert H(result)==CHILD
    return result


def qualify(parent):
    from coop_edn8_pair import PIN
    from coop_ship_fraction import SHIPS
    image=compose(parent)
    assert H(image)==CHILD
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PARENT,mapper_SHA256=PIN,
        shared_contact_cases=prev.cpu_checks(image),sprite_pair_comparisons=52,
        scope='Native P2 Parodius weapons, generic co-op collision and projectile tile. Speed from the normal mushroom. Shield tests start on the last selectable cell, not a complete pickup chain.',
        remaining=['Shot artwork and option layers','Block impact effects','Capsule drops and independent meter','Big Bell','Full level and hardware'],
        fields='tick, pad1, pad2, leadX, leadY, partnerX, partnerY, speed, autofire, clock, xfrac1, yfrac1, xfrac2, yfrac2, active1, active2, repeat2, gear2, shield2, gear1, cursor2, busy, OAM shots',
        ships={}, openings={})
    for idx in (1,2,3):
        name=SHIPS[idx]
        natural_run=read('pn-natural'+str(idx))
        assert natural_run['candidate_SHA256']==CHILD and natural_run['name']==name
        assert natural_run['events']['distance']==21
        route=natural_run['checks']['motion']
        assert any(r[14] for r in route)
        assert any(o[0]==6 and o[1]&32 and o[2]-max(r[4],r[1])>48 for r in route for o in r[9])
        item=proof['ships'][name]=dict(speed=natural_run['events'])
        for gear in (0,64):
            result=read(f'pn-weapons-{idx}-{gear}')
            expected=seed(image,gear) if gear else image
            assert result['candidate_SHA256']==H(expected) and result['name']==name
            rows=result['checks']['motion']
            assert len(rows)==78
            assert all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in rows)
            assert all(r[8]==r[16] and r[10:12]==r[12:14] and r[19]==0 for r in rows)
            assert all(r[22] for r in rows if r[15] and not r[21])
            assert any(r[22] and r[14] for r in rows)
            assert rows[0][20]==gear and rows[-1][20]==0
            assert rows[-1][17:19]==([32,15] if gear else [0,0])
            item[str(gear)]=dict(hash=H(expected),paired=len(rows),simultaneous=sum(bool(r[14] and r[15]) for r in rows),
                                 occupancy_differences=sum(r[14]!=r[15] for r in rows),
                                 drawn=sum(r[22] for r in rows),busy_with_shot=sum(bool(r[21] and r[15]) for r in rows))
    for key,name,page in [('dk','DONKEY KONG',821),('roll','ROLL',1018)]:
        rec=read('pn-'+key)
        assert rec['candidate_SHA256']==CHILD and rec['name']==name
        assert rec['checks']['bodyChecks']>15 and str(page) in rec['checks']['pages']
        proof['openings'][name]=rec['checks']['pages']
    return image,proof


def install():
    from coop_expanded_gate import TARGET
    from pathlib import Path
    import json
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-pn-fire-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),report['openings'])


def purchases(image):
    """Condense four additional controlled purchase runs per ship."""
    import json
    from coop_ship_fraction import SHIPS
    assert H(image)==CHILD
    result={'private_SHA256':CHILD,'scope':'P2 starts with a meter cursor only. Both controllers press B, then hold A. Tests count occupied slots and matching on-screen coordinates on non-busy updates. No pickup-chain or sprite art proof.','ships':{}}
    for n in (1,2,3):
        name=SHIPS[n]
        entries=result['ships'][name]={}
        for cursor,gun in ((2,8),(4,64),(8,128),(16,1)):
            item=read(f'pn-weapons-{n}-{cursor}')
            assert item['candidate_SHA256']==H(seed(image,cursor)) and item['name']==name
            c=item['checks']
            rows=c['motion']
            assert len(rows)==78 and rows[0][20]==cursor and not rows[0][17]
            assert all(r[1]==r[2] and r[8]==r[16] and r[19]==0 for r in rows)
            assert rows[-1][17]==gun and rows[-1][20]==0
            assert any(r[1]&64 for r in rows) and any(r[15] and r[14] for r in rows)
            assert all(r[15].bit_count()==r[22] for r in rows if not r[21])
            masks=sorted({r[15] for r in rows})
            assert any(mask&~65536 for mask in masks)
            entries[str(cursor)]=dict(gear=gun,masks=masks,updates=len(rows),
                rendered=sum(r[22] for r in rows if not r[21]),busy=sum(r[21] for r in rows),
                script=c['script'],emulator=c['emulator'],fixture=item['candidate_SHA256'])
    (QA/'coop-pn-purchases.json').write_text(json.dumps(result,indent=2)+'\n')
    return len(entries)*len(result['ships'])
