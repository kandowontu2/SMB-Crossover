"""Make room for the World 1-2 ceiling route in the co-op image."""

def mount(image):
    from coop_mario_kernel import assemble
    spans=[]
    def replace(bank,off,original,source):
        pos=16+bank*8192+off
        old=bytes.fromhex(original)
        assert image[pos:pos+len(old)]==old,(bank,hex(off))
        data=assemble(source,0xa000+off)
        assert len(data)<=len(old)
        image[pos:pos+len(old)]=data.ljust(len(old),b'\xea')
        spans.append((bank,off,len(old)))
    # Kirby's high-page guard still catches negative Y. Let the low byte
    # reach zero, putting his feet exactly on the first row at Y=32.
    for bank,off,old in ((72,0x63c,'c91090034c56a6a910'),
                         (96,0x49c,'c91090034cb3a4a910'),
                         (62,0x61c,'c910b013a910'),
                         (81,0x666,'c910b013a910')):
        # The same lower limit is present in Mike's engine, Ice Climbers
        # and River City. Retain both original jumps and the overflow path.
        replace(bank,off,old,'.hex c900'+old[4:-2]+'00')
    # Ship anchor wraps through $ff. Export adds 24 and collision adds 32.
    # Keep native subpixel movement, including across local Y=0.
    replace(75,0x65,'ad005dc9c090034c82a0201da1c9c0b0034c7ba0a9c0',"""
jsr $a11d
cmp #$e8
bcs $a07b
cmp #$c0
bcc $a07b
lda #$c0
""")
    replace(75,0x8f,'c910b0034caaa02031a1c91090034ca2a0a910',"""
jsr $a131
cmp #$e8
bcs $a0a2
cmp #$c1
bcc $a0a2
lda #$e8
""")
    # All three Parodius variants share the same motion tail.
    replace(75,0x69e,'a890034cb1a6ade05c10034c23a730034cbea6ade05c30034c23a710034cbea6c010b0034cd3a6c0c9b0034cd5a6a0c8f0034cd5a6a010',"""
tay
cpy #$e8
bcs $a6d5
cpy #$c9
bcc $a6d5
ldy #$c8
cmp #$dc
bcc $a6d5
ldy #$e8
jmp $a6d5
""")
    return spans


def check_partners(image):
    """Walk both ways on row zero and jump against its underside."""
    from py65.devices.mpu6502 import MPU
    from coop_menu_matrix import PARTNERS
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    for bank,addr in ((43,0xa000),(78,0xc000)):
        at=16+8192*bank
        m[addr:addr+8192]=image[at:at+8192]
    def tick():
        cpu.pc,cpu.sp=0xa880,255
        for _ in range(1600):
            if cpu.pc==0x15a:return
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    count=0
    for partner in sorted(set(PARTNERS.values())):
        for form in range(3):
            for pad in (1,2):
                m[:0x800]=bytes(0x800)
                m[0x300:0x310]=bytes([0x51])*16
                m[0x5d9c:0x5dbd]=bytes([194,96,16])+bytes(30)
                m[15],m[0x768],m[0xdd],m[0x5daa]=8,partner,pad,form
                for _ in range(24):
                    tick()
                    assert m[0x5d9e]==16 and not m[0x5dba],(partner,form,pad)
                assert (m[0x5d9d]-96)*(1 if pad==1 else -1)>8
                y=48+16*bool(form)
                m[0x5d9e],m[0x5d9f],m[0xdd]=y,252,0
                tick()
                assert m[0x5d9e]==y and m[0x5dba]==0x51,(partner,form,y,m[0x5dba])
                count+=1
    return count


def warp(text):
    text=text.replace("r(0x754)==5","r(0x754)==0 and r(0x753)==2").replace("Ordinary 1-1","1-2 underground fixture")
    text=text.replace("for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                      "assert(r(0x753)==2 and r(0x754)==0,'Wrong underground room')")
    text=text.replace('frame<=2000','frame<=9600').replace('#audio.frames<=640','#audio.frames<=9600')
    text=text.replace('#qm.stage_Main_costs>=260','(qm.warped or #qm.stage_Main_costs>=4750)')
    text=text.replace('if n>=20 and n~=qm.lastSample','if n>=20 and n<50 and n~=qm.lastSample')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 local x=r(0x75)+256*r(0x5c)
 local y=r(0xbd)
 local cam=r(0x71d)*256+r(0x71f)
 local base=r(0x6002)==18 and 0x6d9d or 0x5d9d
 local u=cam+r(base)
 local v=r(base+1)
 if x>2200 and y<10 then qm.crossed=n end
 if r(0x764)>0 then qm.warped={n,r(0x764)} end
 local ship=r(0x6002)==18
 if x>=(ship and 2996 or 3004) then qm.drop=n end
 local descend=qm.drop~=nil
 emu.setInput({up=not descend,right=y<10 and not descend,left=descend and ((ship and x>2984) or (not ship and y>=52 and x>2988)),down=descend,b=descend},0,0)
 local jump=(n%50)<36
 if u>=2300 and u<2590 then
  if not qm.launch and u>=2410 and r(base+2)==0 then qm.launch=n end
  jump=qm.launch and n<qm.launch+35 or false
 end
 if u>=2250 and u<2600 and n%5==0 then
  qm.lifts=qm.lifts or {}
  for i=0,5 do
   local id=r(23+i)
   if r(16+i)==1 and id>=36 and id<=44 then
    table.insert(qm.lifts,{n,x,u,v,id,r(0x76+i)+256*r(0x5d+i),r(0xbe+i),r(0xa5+i),r(0x646+i)})
   end
  end
 end
 local lift=u>=2464 and u<2524
 if not qm.push and lift and v>=31 and v<=(ship and (r(0x5fea)==0 and 70 or 80) or 55) and r(base+2)==0 and n>(qm.launch or -40)+36 then qm.push=n end
 local push=qm.push and n-qm.push<50
 local wait=lift and not push and u>=2486
 emu.setInput({right=not wait and (push or u<x+45),left=wait and u>2493,a=(push and u>=2520) or jump,b=push},1,1)
 if (u>=2330 and u<2590 and n%5==0) or (x>=2900 and n%10==0) or n%80==0 or qm.warped or n<5 then
  qm.route=qm.route or {}
  table.insert(qm.route,{n,x,y,cam,u,v,r(15),r(0x764),r(0x300+((x>>8)&1)*208+((x>>4)&15))})
 end
"""+text[b:]
