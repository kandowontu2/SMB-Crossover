"""Directional control for a flying P2. Uses the existing RAM12 packet gap."""
from coop_mario_kernel import assemble
from coop_expanded_gate import PIN
from coop_expansion import CHR,H,PAGES,at,call
from coop_full_selector import EXTENDED
from coop_kirby_flight import motion
from coop_land_compact import compact
from coop_multibody import registry

SHIPS=('VIC VIPER','OCTOPUS','TWINBEE','PENTAROU')
ENTRY=0xb400
OFFSET=CHR+1018*1024
LAND=0xc4b9


def entry():
    result=assemble("""
lda $0768
cmp #$21
beq @dispatch
cmp #$23
beq @dispatch
jmp $c4b9
dispatch:
"""+call(12,ENTRY),0xca05)
    assert len(result)<=len(motion())
    return result.ljust(len(motion()),b'\xea')


def code(names):
    # Derive the entry points from the current LAND machine code. These
    # routines see the same C bank throughout the RAM12 A-window call.
    def address(label):
        data=assemble(compact()+'\njmp @'+label,LAND)
        return '$%04x'%int.from_bytes(data[-2:],'little')
    tests=''.join(f'cpx #${names.index(n):02x}\nbeq @ship\n' for n in SHIPS)
    return assemble(f"""
lda $0768
cmp #$21
bne @extended
; The original Kirby motion worker uses only relative branches and the
; absolute jump to C4B9. Keep every byte and the jump destination.
.hex {motion().hex()}
extended:
ldx $076b
{tests}
jmp $c4b9
ship:
; A ship hovers when the vertical pad is released. Each axis tests every
; pixel in C78, including the half-hidden top of the screen. The lift
; height is invalid outside the ordinary ground movement kernel.
inc $5da3
lda $dd
sta $5da0
lda #$ff
sta $5dab
lda #$00
sta $5d9f
lda $5da3
and #$07
bne @steer
sta $5db6
steer:
jsr {address('classicGuest')}
jsr {address('classicGuest')}
lda $dd
and #$0c
cmp #$08
beq @up
cmp #$04
bne @done
lda #$02
sta $09
down:
lda $5d9e
cmp #$d0
bcs @done
jsr {address('feet')}
bne @done
inc $5d9e
inc $5d9f
dec $09
bne @down
beq @done
up:
lda #$02
sta $09
rise:
lda $5d9e
beq @done
jsr {address('head')}
sec
sbc #$01
jsr {address('pair')}
bne @done
dec $5d9e
dec $5d9f
dec $09
bne @rise
done:
sec
rts
""",ENTRY)


def apply(parent,meta):
    assert H(parent)==PIN and meta['candidate_SHA256']==PIN
    assert tuple(meta['names'])==registry(True) and meta['mounted']<=ENTRY-0xa000
    assert PAGES[5]==1018 and EXTENDED==35
    p=at(78,0xca05)
    assert parent[p:p+36]==motion()
    land=assemble(compact(),LAND)
    assert parent[at(78,LAND):at(78,LAND)+len(land)]==land
    body=code(meta['names'])
    assert len(body)<=288
    image=bytearray(parent)
    image[p:p+36]=entry()
    image[OFFSET:OFFSET+len(body)]=body
    assert len(image)==len(parent)
    return bytes(image),dict(meta,parent=PIN,candidate_SHA256=H(image),flight_bytes=len(body),
        entry=ENTRY,ships=list(SHIPS))


def native_route(text,stage):
    if stage:
        # Follow P1 with the ship in open air above the pipe caps. The
        # leader's controls are unchanged, including jump and wait logic.
        a=text.index(' emu.setInput({right=true,b=n%24')
        b=text.index('},1,1)',a)+len('},1,1)')
        return text[:a]+""" emu.setInput({up=v>48,down=v<45,right=u<x+25,left=u>x+60,b=true},1,1)"""+text[b:]
    a=text.index(' emu.setInput({right=n>=70')
    b=text.index('},1,1)',a)+len('},1,1)')
    text=text[:a]+""" emu.setInput({right=n>=70 and n<84,up=n>=54 and n<87,down=n>=116 and n<165,
                    left=n>=130 and n<140,b=n>=40 and n<155,a=false},1,1)"""+text[b:]
    return text.replace('if update==90 then qm.jump=',"""
  if update==110 then qm.hover={r(0x5d9d),r(0x5d9e)} end
  if update>45 and r(0x5dad)~=0 and r(0x5dac)~=0 then qm.autofire=(qm.autofire or 0)+1 end
  if update==90 then qm.jump=""")


def openings():
    from coop_private_probe import run
    import json
    from pathlib import Path
    path=Path('docs/qa/coop-fleet-openings.json')
    results=dict(passed=False,rows={})
    for mirror in (False,True):
        for ship in SHIPS:
            key=(ship if mirror else 'MARIO')+' + '+ship
            try:
                qm=run(expansion=ship,fleet=True,mirror=mirror)
                assert qm['candidate']==results.setdefault('candidate_SHA256',qm['candidate'])
                results['rows'][key]={k:qm[k] for k in ('origin','jump','hover','landing',
                    'cookie','readback','emulator','script','turns','bodyChecks','pages','autofire')}
                if mirror:
                    results['rows'][key].update(exchanges=qm['exchanges'],jointFire=qm['jointFire'])
            except Exception as err:
                print('FAIL',key,str(err)[:400],flush=True)
    results['passed']=len(results['rows'])==8
    path.write_text(json.dumps(results,indent=1)+'\n')
    assert results['passed']


def verify_exchange(text):
    return text.replace('a=n==55 or','a=(n>=32 and n<120 and n%12<4) or n==55 or')+"""
local originalShip
emu.addMemoryCallback(guarded(function(a)
 if not qm.stage_Main_costs or emu.convertAddress(a).address//8192~=120 then return end
 if not originalShip then
  originalShip={}
  for i=0,32 do originalShip[i]=r(0x5d9c+i) end
 end
end),emu.callbackType.exec,0xa965)
emu.addMemoryCallback(guarded(function(a)
 if not originalShip or emu.convertAddress(a).address//8192~=126 then return end
 for i=0,32 do assert(originalShip[i]==r(0x5d9c+i),'P1 ship byte changed '..i) end
 originalShip=nil
 qm.exchanges=(qm.exchanges or 0)+1
 local base,limit=0x5d83,9
 if r(0x5fea)~=0 then base,limit=0x5ec5,27 end
 if r(0x6dac)~=0 and r(0x6dad)~=0 then
  for i=0,limit-1 do
   if r(base+i)~=0 then qm.jointFire=(qm.jointFire or 0)+1; break end
  end
 end
end),emu.callbackType.exec,0x8447)
"""
