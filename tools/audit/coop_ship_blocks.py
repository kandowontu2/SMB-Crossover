"""Shared partner cane and Parodius block transactions on RAM12."""
import coop_pn_fire as prev
from coop_pn_fire import QA,at,H,assemble,read,CHR,PAGES
from pathlib import Path
from hashlib import sha256

PARENT=prev.CHILD
CHILD='ff3e58659fdd4614ef2910d87c069703f722d4572eaeb92d0475d3442cb29c2a'

QUERY="""
lda $0c
ora $04
bne @empty
ldy $0b
lda $03
probe:
cmp #$d0
bcs @empty
adc #$20
sty $06
jsr $be2d
bcs @solid
tay
lda $ef36,y
and #$01
rts
solid:
lda #$01
rts
empty:
lda #$00
rts
hit:
sta $dec4,x
txa
pha
lda $dc70,x
ldy $dc38,x
jsr @probe
pla
tax
rts
.org b5bb
lda #$00
sta $5dba
clc
rts
"""

CLAIM="""
ldy $5dba
bne $be57
sta $5dba
stx $5dbb
; First ADC uses SEC, then the second ADC inherits its carry.
; Compare unsigned screen positions even for shots over 127 pixels away.
lda $06
clc
sbc $5d9d
bcs @store
sbc #$00
store:
sta $5da5
jsr $a821
bcs @check
jmp $b5bb
check:
lda $5dba
cmp #$53
bcs $be57
jmp $b92f
"""
BRICK="""
lda $5daa
bne @done
inc $5daa
jsr $bbe3
dec $5daa
done:
sec
rts
"""
BUMP="""
ldx #$aa
ldy #$bd
lda #$ee
jsr $b0d8
jmp $b5bb
"""

def compose(parent):
    assert H(parent)==PARENT
    out=bytearray(parent)
    meta=CHR+212*1024
    def put(pc,end,src):
        page=(*PAGES,212,934)[(pc-0xa000)//1024]
        pos=CHR+page*1024+pc%1024
        code=assemble(src,pc)
        assert len(code)<=end-pc,(hex(pc),len(code),end-pc)
        out[pos:pos+end-pc]=code.ljust(end-pc,b'\xea')
    hit=assemble(QUERY+'jmp @hit',0xb585)[-2:]
    put(0xb585,0xb5c2,QUERY)
    put(0xb626,0xb629,'.hex 20'+hit.hex())
    put(0xbe60,0xbe62,'beq $be7a')
    put(0xbe68,0xbe6a,'beq $be7a')
    put(0xbe7a,0xbea5,CLAIM)
    assert parent[meta+0x12f:meta+0x140]==b'\xff'*17
    assert parent[meta+0x3e3:meta+0x3ef]==b'\xea'*12
    put(0xb92f,0xb940,BRICK)
    put(0xbbe3,0xbbef,BUMP)
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    b=parent[CHR+214*1024:CHR+215*1024]
    def signature(data):
        return sha256(data[meta:meta+1024]+b[:512]+bytes([255])*128+b[640:]+scene).digest()[:8]
    assert parent[tag:tag+8]==signature(parent)
    out[tag:tag+8]=signature(out)
    return bytes(out)

def route(image,index,prefix='pn-block'):
    from unittest.mock import patch
    import coop_ship_clone as clone
    import coop_mini_walk as mini
    observe=mini.observe
    key=prefix+str(index)+('-before' if H(image)==PARENT else '')
    def run(rom,name,old,transform,**kw):
        def track(t,h):
            t=transform(t,h).replace('#qm.stage_Main_costs>=560','#qm.stage_Main_costs>=665')
            helper="""
local function pool()
 for k=1,27 do
  if emu.read(13*8192+0x1ec4+k,emu.memType.nesWorkRam)>=128 then return true end
 end
 return false
end
"""
            for base in ('5','6'):
                t=t.replace(f'r(0x{base}dad)~=0 and r(0x{base}dac)~=0','pool()')
            a=t.index('  emu.setInput({right=px<306')
            b=t.index('end),emu.eventType.inputPolled)',a)
            return helper+t[:a]+"""
  emu.setInput({right=px<185 or (n>=330 and px<242)},0,0)
  local target=n>=310 and x<280 and 102 or 144
  emu.setInput({right=x<163 or (n>=365 and x<282),up=y>target,down=y<target-4,a=(n<310 or (x>=280 and y>=140)) and n%10<4},1,1)
 end
 qm.motion=qm.motion or {}
 local sig=table.concat({r(0x440),r(0x444),r(0x445),r(0x5dba),r(0x27),r(0x28)},',')
 if sig~=qm.sig or n%40==0 then
  table.insert(qm.motion,{n,px,cam,x,y,r(0x440),r(0x444),r(0x445),r(0x27),r(0x28),r(0x5daa),r(0x75b),r(0x5dba),r(0x1c),r(0x24),r(0xc3)})
  qm.sig=sig
 end
"""+t[b:]
        return observe(rom,name,key,transform=track,**kw)
    with patch.object(mini,'observe',run),patch.object(clone,'check_natural',lambda *a:None):
        clone.natural_test(image,image,index)
    print(read(key)['checks']['motion'][-14:],flush=True)

def build():
    image=compose(prev.build())
    assert H(image)==CHILD
    return image


def shot_checks(image):
    from itertools import product
    from coop_partner_charge import Bus
    from coop_mario_kernel import MPU
    m=Bus(image)
    m.map(1,12)
    m[0x145]=12
    cpu=m.cpu=MPU(memory=m)
    count=0
    fields=(0x75,0x5c,0xbd,0x8e,0x759,0x75b,0x717,0x0d)
    for anchor,x,scroll,page,tile in product((8,128,240),(8,16,127,144,224,240),
                                             (0,1,15,16,128,240,255),(0,1),(0x51,0xc0,0xc1,0x54)):
        m[0x300:0x4a0]=[0]*416
        m[0x5d9c:0x5dbd]=[0]*33
        m[0x768],m[0x76b],m[0x5d9d]=35,29,anchor
        m[0x753],m[0x71d],m[0x71f],m[0x781],m[0x4ae]=1,page,scroll,0,0
        m[0x27]=m[0x28]=m[0x5be]=m[0x5bc]=m[0x5bd]=0
        world=page*256+x+scroll
        ptr=0x300+208*((world>>8)&1)+(world//16)%16
        m[ptr+112]=tile
        m[0xb],m[0xc],m[3],m[4]=x,0,120,0
        for k,v in zip(fields,(101,2,176,251,1,0,0,77)):m[k]=v
        before=[m[k] for k in fields]
        m[0x5c00:0x5d9c]=sentinel=bytes((a*29+17)&255 for a in range(412))
        hits=[]
        for pc in (0xb585,0x15a):
            if pc==0x15a:
                if not m[0x5dba]:break
                # Exercise the same deferred A110 bump entry with a pending cell.
                m[0x16c],m[0x16d]=0xbd,0xaa
                # The dispatch enters through the public FarCall trampoline.
            cpu.pc,cpu.sp,cpu.p,cpu.a=pc,244,32,0xee
            cpu.stPushWord(0x7ffe)
            for _ in range(1000):
                if cpu.pc==0x7fff:break
                if cpu.pc==0x9ef5:
                    hits.append((cpu.a,m[0x75]+256*m[0x5c],m[5],m[9]+256*m[10],m[0x75b]))
                    cpu.pc=cpu.stPopWord()+1
                else:cpu.step()
            assert cpu.pc==0x7fff and cpu.sp==244 and m.maps[1]==12,hex(cpu.pc)
        assert [m[k] for k in fields]==before and m[0x5daa]==0
        assert bytes(m[0x5c00:0x5d9c])==sentinel
        expected=[] if tile==0x54 else [(tile,world&0xfff0,112,ptr,int(tile==0x51))]
        assert hits==expected,(anchor,x,scroll,page,tile,hits,expected)
        m.reads.clear()
        m.writes.clear()
        count+=1
    return count

def qualify(parent):
    import coop_partner_cane as cane
    from coop_ship_fraction import SHIPS
    from coop_edn8_pair import PIN
    image=compose(parent)
    assert H(image)==CHILD
    result=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PARENT,mapper_SHA256=PIN,
        fields='update, lead X, camera, partner X, partner Y, coin tile, brick tile, item tile, bump slots 0 and 1, partner tier, lead tier, pending, item id/state/Y',
        scope='P1 Mario and P2 Parodius in 1-1 using controller input. CPU tests intercept native bump at 9EF5 and check lead state and the 5C00..5D9B sentinel up to that boundary.',
        remaining=['Independent capsule drops and visible bar','Big Bell','Shot and option artwork','Hardware and full levels'],
        cane_forward=cane.block_checks(image,True),cane_pogo=cane.block_checks(image),
        point_checks=shot_checks(image),ships={})
    original=read('pn-block1-before')
    assert original['candidate_SHA256']==PARENT
    assert all(r[5:8]==[192,81,193] for r in original['checks']['motion'] if r[0]>=240)
    for idx in (1,2,3):
        run=read('pn-block'+str(idx))
        assert run['candidate_SHA256']==CHILD and run['name']==SHIPS[idx]
        rows=run['checks']['motion']
        assert all(r[10:13]==[0,0,0] for r in rows)
        assert rows[-1][5:8]==[196,0,196]
        assert rows[-1][13]==46 and rows[-1][15]<136
        updates=[next(r[0] for r in rows if r[k]==35) for k in (5,6,7)]
        assert updates[0]<updates[1]<updates[2]
        result['ships'][run['name']]=updates
    cane_run=read('rygar-pn-brick-mario')
    assert cane_run['passed'] and cane_run['candidate_SHA256']==CHILD
    last=cane_run['trace'][-1]
    assert last[5]==0 and last[14][:4]==[81,320,112,980]
    result['cane_strike']=last[14]
    return image,result


def install():
    from coop_expanded_gate import TARGET
    import json
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-ship-blocks-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),report['ships'])
