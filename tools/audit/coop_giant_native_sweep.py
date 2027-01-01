"""Run the actual P1 Giant terrain routine for a second Giant."""
from pathlib import Path
from hashlib import sha256
from coop_expansion import CHR
import coop_camera_room as prev
from coop_camera_room import H,QA,at,read,assemble
import coop_giant_crush as crush

SAVE=(0x75,0x5c,0xbd,0xa4,0x46,0x717,0x75b,0x6002,0x730a,0x0d)

def worker():
    save=''.join(f'lda ${a:02x}\npha\n' for a in SAVE)
    restore=''.join(f'pla\nsta ${a:02x}\n' for a in reversed(SAVE))
    return """
lda $5dba
ora $0781
ora $0706
ora $0719
bne @quit
lda $0753
bne @enter
quit:
rts
enter:
"""+save+"""
lda $5d9d
clc
adc $071f
sta $75
lda $071d
adc #$00
sta $5c
lda $5d9e
sec
sbc #$10
sta $bd
lda #$01
sbc #$00
sta $a4
lda $5da2
asl a
sta $46
lda $5dbc
cmp #$04
lda #$00
sta $6002
rol a
sta $0717
lda #$09
sta $730a
lda $5daa
sta $075b
lda #$ca
sta $016c
lda #$b0
sta $016d
lda #$da
jsr $015a
"""+restore+'rts\n'

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    meta=CHR+212*1024
    old=assemble(crush.SWEEP.replace('probeOffset:\nora #$00','probeOffset:\ntax'),0)
    start=parent.index(old,meta,meta+1024)
    code=assemble(worker(),0xb800+start-meta)
    assert len(code)<=len(old),(len(code),len(old))
    out[start:start+len(old)]=code.ljust(len(old),b'\xea')
    # The Giant's compact portrait was using the crouched tiles on 18.
    # Use the same idle body page as Giant's own P1 lives portrait.
    assert parent[meta+1020:meta+1024]==bytes.fromhex('12010200')
    out[meta+1020]=14
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    body=parent[CHR+214*1024:CHR+215*1024]
    def signature(data):
        return sha256(data[meta:meta+1024]+body[:512]+bytes([255])*128+body[640:]+scene).digest()[:8]
    assert parent[tag:tag+8]==signature(parent)
    out[tag:tag+8]=signature(out)
    return bytes(out)

def build():
    return compose(prev.build())

def native(image,tag,lead='MARIO'):
    from coop_mini_walk import observe
    def track(text,marker):
        text=text.replace('>=186','>=610').replace('#audio.frames<=700','#audio.frames<=1550')
        begin=text.index(' emu.setInput({right=(n>=50')
        end=text.index(' if n%10==0 then',begin)
        text=text[:begin]+"""
 local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
 local lead=r(0x75)+256*r(0x5c)
 emu.setInput({right=n>=35 and lead<204 or n>=330 and lead<344},0,0)
 emu.setInput({right=n>=30 and x<532,a=n>=80 and n<93},1,1)
"""+text[end:]
        return text.replace(marker,marker+"""
   qm.motion=qm.motion or {}
   local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
   local cells={r(0x46c),r(0x46d),r(0x47c),r(0x47d)}
   local key=table.concat(cells,',')
   if update%30==0 or key~=qm.lastKey then
    table.insert(qm.motion,{update,x,r(0x5d9e),r(0x75)+256*r(0x5c),r(0x5daa),r(0x75b),r(0x766),r(0x75f),r(0x6002),r(0x730a),r(0x5dbc),cells})
    qm.lastKey=key
   end
""")
    key='sweep-'+tag
    observe(image,'MEGA GIANT MARIO',key,mirror=lead=='MEGA GIANT MARIO',
        lead=None if lead in ('MARIO','MEGA GIANT MARIO') else lead,transform=track,
        expected_pages=[14,18,170,174,178,182,190,202])
    print([r for r in read(key)['checks']['motion'] if r[0]>=340],flush=True)

CHILD='cf5514cf159b72dacca6ae9602d6051ecc88cf9ceeef4ec83f35b4eef9b266bd'

def matrix(image):
    from coop_giant_mixed import MixedBus
    from coop_mario_kernel import MPU
    from itertools import product
    meta=CHR+212*1024
    start=0xb800+image.index(assemble(worker(),0),meta,meta+1024)-meta
    def trial(bus,p2,tile,left,crouch,scroll):
        bus.map(1,12 if p2 else 0xda)
        bus[0x145]=bus.maps[1]
        bus[0:0x145]=bytes(0x145)
        bus[0x200:0x800]=bytes(0x600)
        bus[0x768],bus[0x76b],bus[0x5dbc]=35,23,4 if crouch else 3
        bus[0x771],bus[15],bus[0x753]=1,8,1
        bus[0x5daa],bus[0x5d9d],bus[0x5d9e],bus[0x5da2]=1,128,192,64*left
        bus[0x71f]=scroll
        world=scroll+128
        ptr=world+(-16 if left else 31)
        cell=0x300+208*((ptr>>8)&1)+(ptr//16)%16+160
        bus[cell]=tile
        state=(31,5,176,1,240,1,2,41,8,17)
        for a,v in zip(SAVE,state if p2 else (world&255,world>>8,176,1,128*left,crouch,1,0,9,0)):
            bus[a]=v
        cpu=bus.cpu=MPU(memory=bus,pc=start if p2 else 0xb0ca)
        cpu.sp=244
        cpu.stPushWord(0x7ffe)
        hits=[]
        for _ in range(8000):
            if cpu.pc==0x7fff:break
            if cpu.pc==0x9ef5:
                hits.append((cpu.a,bus[0x75]+256*bus[0x5c],bus[5],bus[9]+256*bus[10],bus[0x75b]))
                bus[cell]=0x23
                cpu.pc=cpu.stPopWord()+1
            else:cpu.step()
        assert cpu.pc==0x7fff and cpu.sp==244,hex(cpu.pc)
        if p2:
            assert bus.maps[1]==bus[0x145]==12
            assert tuple(bus[a] for a in SAVE)==state
        return hits
    a,b=MixedBus(image),MixedBus(image)
    count=hits=0
    for case in product(range(256),range(2),range(2),(0,120)):
        first=trial(a,False,*case)
        second=trial(b,True,*case)
        assert first==second,(case,first,second)
        count+=1
        hits+=bool(first)
    assert 0<hits<count,hits
    return dict(compared=count,destructive=hits)

def qualify():
    import json
    from coop_edn8_pair import PIN
    image=build()
    assert H(image)==CHILD and read('room-gate')['candidate_SHA256']==prev.CHILD
    runs={}
    for tag in ('pipe','mini','double'):
        evidence=read('sweep-'+tag)
        assert evidence['candidate_SHA256']==CHILD
        rows=evidence['checks']['motion']
        clear=next(r for r in rows if r[-1]==[18,19,20,21] and r[1]>390)
        end=next(r for r in rows if r[1]>=480 and not any(r[-1]))
        segment=rows[rows.index(clear):rows.index(end)+1]
        assert all(r[2]==192 and r[1]-r[3]>90 and r[6:8]==[2,2] for r in segment)
        runs[tag]=[clear,end]
    for suffix in ('','-twin'):
        for label,digest,page in [('old',prev.CHILD,18),('new',CHILD,14)]:
            rec=read('identity-'+label+suffix)
            assert rec['candidate_SHA256']==digest
            card=rec['checks']['motion'][0]
            assert card['chr']['20775']==page
            assert sorted(t for y,t,a,x in card['oam'] if x>=160)==[193,195]
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
                cpu=matrix(image),first_pipe=runs,portrait_page=14,
                scope='P2 Giant sweep compared to native P1 through block dispatch. Mesen first pipe and Mini/Giant or twin Giant lives cards only.')
    (QA/'coop-sweep-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
