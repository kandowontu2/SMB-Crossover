"""Full two-controller selection in a proposed RAM12 A window.

The menu reads the real selector bytes, including the packed group flags.
P1's parked selection lives only until the partner commits. No ROM installer.
"""
import json
from hashlib import sha256

from coop_mario_kernel import assemble
from coop_menu_matrix import PARTNERS
from coop_pair_menu import STATUS

ENTRY=0xb000
BACKUP=0xb800
EXTENDED=0x23
MARIO_ORDER=(0,1,5,6,2,3,4,10,7,8,9)
# slot: address, bits, shift. Slot0 maps Madeline to selector 10.
FIELDS={
    0:(0x730a,255,0),1:(0x73dd,1,0),2:(0x5fee,1,0),3:(0x6c05,1,0),
    4:(0x73f8,1,0),5:(0x5fe7,7,0),6:(0x5fe0,1,0),7:(0x5fe5,1,0),
    8:(0x73df,1,0),9:(0x5feb,1,0),10:(0x5fe5,4,2),11:(0x5fe5,2,1),
    12:(0x5fe9,1,0),13:(0x5fe1,1,0),14:(0x5fe2,3,0),15:(0x730b,96,5),
    16:(0x5fe4,3,0),17:(0x5fea,3,0),18:(0x5fe6,3,0),19:(0x5fec,1,0),
    20:(0x5fed,1,0),21:(0x5fef,3,0),22:None,23:(0x5fe8,32,5),
    24:(0x5fe3,7,0),25:(0x5ffe,7,0),26:(0x5fe5,8,3),27:(0x6002,32,5),
    28:(0x5fe8,7,0),29:(0x5fe5,16,4),30:(0x5fe8,24,3),31:(0x5fe5,128,7),
}
# Includes derived SMB3/River City display state as well as the actual
# alternate bytes. Save the complete cheat preference, including level.
SINGLE=(0x6002,0x5ffe,0x6c05,0x73f8,0x5eaf,0x5c80,0x5cb3,0x5fa8,0x7ffc)
RUNS=((0x5fe0,16),(0x7309,3),(0x73dd,3))
SAVED=tuple(a+i for a,n in RUNS for i in range(n))+SINGLE
assert len(SAVED)==len(set(SAVED))==31


def copy_source(save):
    items=[]
    pos=BACKUP
    def copy(src,dst,idx=''):
        if not save:src,dst=dst,src
        items.extend((f'lda ${src:04x}{idx}',f'sta ${dst:04x}{idx}'))
    for n,(addr,size) in enumerate(RUNS):
        label=('save' if save else 'restore')+str(n)
        items.extend((f'ldx #${size-1:02x}',label+':'))
        copy(addr,pos,',x')
        items.extend(('dex','bpl @'+label))
        pos+=size
    for addr in SINGLE:
        copy(addr,pos)
        pos+=1
    assert pos==BACKUP+len(SAVED)
    return '\n'.join(items)+'\n'


def selector(rows,catalog):
    assert set(catalog).isdisjoint(PARTNERS) and set(catalog)<=rows.keys()
    assert len(set(catalog))==len(catalog)<=55 and EXTENDED not in PARTNERS.values()
    names=[]
    bases=[]
    steps=[]
    for slot,field in FIELDS.items():
        choices=sorted((r['cycle'],name) for name,r in rows.items() if r['slot']==slot)
        assert [n for n,_ in choices]==list(range(len(choices)))
        if slot==0:
            choices=sorted((MARIO_ORDER[n],name) for n,name in choices)
        names.extend(name for _,name in choices)
        bases.append(len(names)-len(choices))
        steps.append(f'cpx #${slot:02x}\nbne @slot{slot+1}')
        if field is None:
            steps.append('lda #$00')
        else:
            addr,mask,shr=field
            steps.append(f'lda ${addr:04x}')
            if slot==0:
                steps.append('cmp #$04\nbne @madDone\nbit $7ffc\nbpl @madDone\nlda #$0a\nmadDone:')
            if mask!=255:steps.append(f'and #${mask:02x}')
            steps.extend(['lsr a']*shr)
            # Bass and Ryu each have an extra alternate in a shared byte.
            if slot in (9,10):
                steps.append(f'pha\nlda $5fe5\nand #${32 if slot==9 else 64:02x}\nbeq @normal{slot}\npla\nlda #$02\nbne @end{slot}\nnormal{slot}:\npla\nend{slot}:')
        steps.append(f'jmp @index\nslot{slot+1}:')
    assert len(set(names))==len(names)==102
    ids=bytes(PARTNERS.get(n,EXTENDED if n in catalog else 255) for n in names)
    variants=bytes(catalog.index(n) if n in catalog else int(n=='GB PIT') for n in names)
    return 'resolve:\nldx $7309\n'+'\n'.join(steps)+f"""
invalid:
lda #$ff
rts
index:
clc
adc @bases,x
inx
cmp @bases,x
bcs @invalid
tay
lda @owners,y
rts
bases:
.hex {bytes(bases+[len(names)]).hex()}
owners:
.hex {ids.hex()}
variants:
.hex {variants.hex()}
"""


def source(rows,catalog):
    status=STATUS[STATUS.index('status:'):STATUS.index('second:')]+"""
lda $016a
cmp #$ff
bne @available
"""+STATUS[STATUS.index('locked:'):]
    status=status.replace('$a980','@message').replace('$a988','@header1').replace('$a98c','@header2')
    return """
lda $7307
beq @title
cmp #$02
bne @normal
ldx $076a
dex
cpx #$02
bcs @normal
jsr @resolve
sta $016a
sty $b81f
jsr @status
ldx $076a
dex
lda $dc,x
jmp @edges
title:
sta $076a
sta $0767
sta $0766
lda $dd
and #$10
beq @normal
inc $076a
normal:
lda $dc
ora $dd
edges:
tax
ora $6003
eor $6003
sta $7308
stx $6003
and #$90
beq @ret
lda $7307
cmp #$02
bne @ret
ldx $076a
dex
beq @first
dex
bne @ret
lda $016a
cmp #$ff
beq @consume
sta $0768
ldy $b81f
lda @variants,y
sta $076b
jmp @second
first:
jsr @save
lda $6002
sta $0767
lda $dd
sta $6003
inc $076a
consume:
lda #$00
sta $7308
ret:
rts
second:
"""+copy_source(False)+"""
lda $6002
cmp #$12
bne @ordinary
lda #$00
sta $6d9c
sta $6daa
ordinary:
lda #$00
sta $5daa
lda #$02
sta $0766
lda #$c2
sta $0767
inc $076a
rts
save:
"""+copy_source(True)+"""
rts
message:
.hex 24241418140c1815
header1:
.hex 23240219
header2:
.hex 233904
"""+status+selector(rows,catalog)


def code(rows,catalog,base=ENTRY):
    result=bytes(assemble(source(rows,catalog),base))
    assert base+len(result)<=BACKUP
    return result


def snapshots(raw,rows):
    """Read the real menu producer. Several names share a raw ID."""
    from roster_madeline_1226 import R
    from inventory_playable_menu_1101_v3 import menu_name
    bundle=dict(R.Authority.scoped_load(R.Authority.AUTHORITY),raw=raw)
    ui=R.Census.I.UI
    result={}
    for slot in range(32):
        machine=ui.seed(bundle,slot)
        for step in range(16):
            name=menu_name(machine)[0]
            if name in result:break
            assert (slot,step)==(rows[name]['slot'],rows[name]['cycle'])
            result[name]=bytes(machine[a] for a in SAVED)
            ui.key(machine,32)
    assert result.keys()==rows.keys()
    return result


def matrix(rows,profiles,catalog,entry=ENTRY):
    from py65.devices.mpu6502 import MPU
    blob=code(rows,catalog,entry)
    m=bytearray(65536)
    m[entry:entry+len(blob)]=blob
    cpu=MPU(memory=m)
    def apply(values):
        for a,v in zip(SAVED,values):m[a]=v
    def tick(one,two):
        m[0xdc],m[0xdd]=one,two
        cpu.pc,cpu.sp=entry,255
        cpu.stPushWord(0x7fff)
        for n in range(480):
            if cpu.pc==0x8000:
                assert cpu.sp==255
                return
            cpu.step()
        raise AssertionError(hex(cpu.pc))

    accepted=locked=dupes=0
    for lead,original in profiles.items():
        m[0x7307],m[0x773],m[0x4ae]=0,0,0
        tick(0,16)
        assert m[0x76a]==1
        m[0x7307]=2
        apply(original)
        tick(0,0)
        tick(0,0x90)
        assert m[0x76a]==1 and m[0x7308]==0
        tick(0x80,16)
        assert m[0x76a]==2 and m[0x7308]==0
        tick(0,16)
        assert m[0x76a]==2 and m[0x7308]==0
        assert m[BACKUP:BACKUP+len(SAVED)]==original
        for second,values in profiles.items():
            apply(values)
            slot=rows[second]['slot']
            # On an actual menu, alternate groups belonging to a different
            # slot may retain old values while controller 2 browses.
            for addr in (0x5fe5,0x5fe8):
                field=FIELDS[slot]
                mask=field[1] if field and field[0]==addr else 0
                if addr==0x5fe5:mask|={9:32,10:64}.get(slot,0)
                m[addr]|=original[SAVED.index(addr)]&~mask
            m[0x4ae],m[0x76a],m[0x766],m[0x6003]=0,2,1,0
            current=bytes(m[a] for a in SAVED)
            tick(0,0)
            playable=second in PARTNERS or second in catalog
            assert m[0x766]==(2 if playable else 130) and m[0x4ae]==12,(lead,second,m[0x766])
            assert m[0x4b3]==2 and m[0x4b7:0x4bb]==bytes.fromhex('18142424' if playable else '15180c14')
            tick(0x90,0)
            assert m[0x76a]==2 and m[0x7308]==0
            tick(0,32)
            assert m[0x7308]==32
            tick(0,0)
            for key in (16,128):
                apply(current)
                m[0x76a],m[0x6003]=2,0
                m[0x4ae],m[0x766]=(12,130) if key==16 else (0,1)
                tick(0,key)
                if not playable:
                    assert m[0x76a]==2 and m[0x7308]==0
                    continue
                ident=PARTNERS.get(second,EXTENDED)
                index=catalog.index(second) if second in catalog else int(second=='GB PIT')
                assert (m[0x768],m[0x76b])==(ident,index),(lead,second,m[0x768],m[0x76b],ident,index)
                assert m[0x7308]==key and m[0x76a]==3 and m[0x767]==194 and m[0x766]==2
                assert bytes(m[a] for a in SAVED)==original,(lead,second)
                assert m[0x5daa]==0
            accepted+=int(playable)
            locked+=int(not playable)
            dupes+=int(playable and lead==second)
    assert accepted==len(rows)*(len(PARTNERS)+len(catalog))==dupes*102
    assert m[entry:entry+len(blob)]==blob
    return dict(pairs=accepted,blocked=locked,duplicates=dupes,selection_inputs=['A','Start'],
                menu_bytes=len(blob),code_SHA256=sha256(blob).hexdigest(),saved_bytes=len(SAVED))


def check():
    import coop_alias_checks as audit
    from roster_madeline_1226 import roster
    from coop_partner_pose import compile_poses
    from coop_kirby_flight import install
    base=audit.N.Lives.T.B.ROM.read_bytes()
    image=bytearray(audit.M.compose(audit.K.probe(base)))
    install(image)
    raw=audit.C.source_parent(base)
    rows=roster(raw)
    profiles=snapshots(raw,rows)
    single,split=compile_poses(bytes(image))
    return dict(parent_SHA256=sha256(image).hexdigest(),
                single_page=matrix(rows,profiles,sorted(single)),
                unresolved_bodies=sorted(split),
                selector_capacity=matrix(rows,profiles,sorted(set(single)|set(split))),
                scope='Assembled menu only, inherited solo identity samples and controller edges. No renderer, mapper, gameplay or ROM installation.')


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
