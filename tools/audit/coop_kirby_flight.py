"""Independent P2 Up-flight in the private partner movement container.

Only the active-player jump into LAND is intercepted. Resume and death
paths never see a stale pose. Odd IDs use guest movement and do not use
the SMB horizontal fraction $5DB8. The actor reset clears this field.
"""
from hashlib import sha256

from coop_mario_kernel import assemble
import coop_kirby_partner as K


def motion():
    return assemble("""
lda $0768
cmp #$21
bne @ordinary
lda $0706
bne @ordinary
lda $dd
and #$08
beq @pose
ldx #$fe
stx $5d9f
; The successful ID comparison left carry set.
lda $5da3
and #$02
adc #$51
pose:
sta $5db8
ordinary:
jmp $c4b9
""",0xca05)


def workers():
    front,body=K.sources()
    facing='bit $5da2\nbvc @ready\ninx\nready:\n'
    assert front.count(facing)==1
    front=front.replace(facing,'').replace('ldx #$00','ldx $5db8\nbne @facing')
    body=facing+body
    chunks=[]
    for ((bank,addr),old,limit),source in zip(K.layout(),(front,body)):
        new=assemble(source,addr)
        assert len(new)<=limit
        chunks.append((bank,addr,old.ljust(limit,b'\xea'),new.ljust(limit,b'\xea')))
    return chunks


def install(image):
    from coop_rejoin import worker
    code=worker()
    target=bytes.fromhex('4cb9c4')
    assert len(motion())==36 and code.count(target)==2
    # A first entry and a protected rejoin both start with cleared state.
    edits=[(78,0xca05,bytes([234])*36,motion()),
           (78,0xca29,code,code.replace(target,bytes.fromhex('4c05ca'),1)),*workers()]
    journal=[]
    for bank,addr,before,after in edits:
        pos=16+bank*8192+(addr&8191)
        assert len(before)==len(after) and image[pos:pos+len(before)]==before,(bank,addr)
        journal.append(dict(offset=pos,before=before.hex(),after=after.hex()))
    old_hash=sha256(image).hexdigest()
    for item in journal:
        pos=item['offset']
        payload=bytes.fromhex(item['after'])
        image[pos:pos+len(payload)]=payload
    return dict(parent_SHA256=old_hash,candidate_SHA256=sha256(image).hexdigest(),
                journal=journal,additional_movement_bytes=36,additional_RAM_bytes=0)


def check(image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    from coop_menu_matrix import PARTNERS
    cpu=MPU(memory=bytearray(65536))
    mem=cpu.memory
    mem[0xc000:0xe000]=image[16+78*8192:16+79*8192]
    count=0
    for ident,wet,pad,clock in product(sorted(set(PARTNERS.values())),(0,1),(0,1,8,9,136,255),range(4)):
        mem[0x768],mem[0x706],mem[0xdd],mem[0x5da3]=ident,wet,pad,clock
        mem[0x5d9f],mem[0x5db8]=3,(0 if ident==33 else 131)
        mem[0xdc]=pad^255
        cpu.pc=0xca05
        for _ in range(40):
            if cpu.pc==0xc4b9:break
            cpu.step()
        assert cpu.pc==0xc4b9 and mem[0xdc]==pad^255
        active=ident==33 and not wet and pad&8
        assert mem[0x5d9f]==(254 if active else 3)
        assert mem[0x5db8]==(82+(clock&2) if active else 0 if ident==33 else 131)
        count+=1
    # Execute the mounted native LAND and relative tile probes from $A880.
    from coop_pose_checks import Bus
    bus=Bus(image,43,206)
    cpu=MPU(memory=bus)
    bus.cpu=cpu
    bus[15],bus[0x768]=8,33
    bus[0x5d9c:0x5da0]=[194,120,192,0]
    def tick(pad):
        bus[0xdd]=pad
        cpu.pc,cpu.sp=0xa880,255
        for _ in range(1600):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and cpu.a==247
        return bus[0x5d9e]
    heights=[tick(8) for _ in range(135)]
    assert heights[-1]==0 and max(heights)<192 and heights==sorted(heights,reverse=True)
    assert tick(8)==0
    for _ in range(32):tick(0)
    assert bus[0x5d9e]>32 and bus[0x5db8]==0
    # A ceiling in tile row seven must stop the same input at Y=$A0.
    bus[0x5d9e]=192
    bus[0x370:0x380]=[0x54]*16
    for _ in range(32):tick(8)
    assert bus[0x5d9e]==160,bus[0x5d9e]
    records=K.pose_records(image,K.POSES+(82,84))
    assert all(records[i]['page']==348 for i in range(82,86))
    return dict(renderer=check_render(image,records),motion_cases=count,flight_to_top=heights.index(0)+1,ceiling_y=bus[0x5d9e],
                inflated_records=4,scope='P2 entry to draw handoff in empty air and below a solid row. No inhale or copy logic.')


def check_render(image,records):
    """Enter the actual P2 dispatch, with real FarCall frames and mapper writes."""
    from py65.devices.mpu6502 import MPU
    from itertools import product
    from coop_pose_checks import Bus
    cases=0
    low=255
    for pose,left,x,y,slots in product((0,18,20,22,34,42,82,84),(0,1),(0,120,240),(0,192),(0,1,6,60)):
        m=Bus(image,62,147)
        cpu=MPU(memory=m)
        m.cpu=cpu
        m[0x768],m[0x5d9d],m[0x5d9e],m[0x5da2]=33,x,y,64*left
        m[0x5db8]=pose if pose>=82 else 0
        m[0x5d9f]=254 if pose==34 or pose>=82 else 2 if pose==42 else 0
        m[0xdd]=8 if pose>=82 else int(pose in (18,20,22))
        m[0x5da3]={18:0,20:4,22:8}.get(pose,0)
        m[0x200:0x300]=bytes([42])*256
        for j in range(slots):m[0x210+4*j]=248
        expected=bytearray(m[0x200:0x300])
        record=records[pose+left]
        data=record['data']
        for index,pos in enumerate(range(1,min(len(data),4*slots+1),4)):
            tile,attr,dy,dx=data[pos:pos+4]
            sx=x+(dx+128)%256-128
            sy=(y+dy-16)&255
            if not 0<=sx<=255:sx=sy=248
            start=16+4*index
            expected[start:start+4]=bytes((sy,tile|193,attr|1,sx))
        m[0x16c],m[0x16d]=0x80,0xa8
        cpu.pc,cpu.sp,cpu.a=0x15a,255,247
        cpu.stPushWord(0x7fff)
        for _ in range(6500):
            if cpu.pc==0x8000:break
            low=min(low,cpu.sp)
            cpu.step()
        assert cpu.pc==0x8000 and cpu.sp==255
        assert m.maps==[254,190,147,255] and m[0x7da1]==147
        assert m[0x14e]+256*(m[0x73e7]&3)==record['page']
        assert bytes(m[0x200:0x300])==expected,(pose,left,x,y,slots)
        cases+=1
    return dict(cases=cases,minimum_SP=low,real_FarCall=True)
