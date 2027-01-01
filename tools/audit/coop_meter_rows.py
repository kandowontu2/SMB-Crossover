"""Separate the paired names and scores from legacy HUD updates."""
import coop_dual_header as prev
from coop_dual_header import H,QA,at,read,assemble

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    def change(bank,pc,old,new):
        p=at(bank,pc)
        assert parent[p-1:p+1]==bytes(old),(bank,hex(pc),parent[p-1:p+1].hex())
        out[p]=new
    # Keep each address comparator in the Chip/Dale queue scanner in sync.
    change(79,0xa994,(169,75),43)
    for pc,value in [(0xa9d1,75),(0xaa72,79),(0xaa7a,76),(0xaa8a,75)]:
        change(79,pc,(201,value),value-32)
    for bank,pc,old,new in [
        (67,0xb054,0x49,0x29),                # Darkwing H/G/weapon
        (59,0xa86e,0x23,0x12),                # weapon and ammo
        (59,0xa8d2,0x37,0x1d),(59,0xa8e9,0x57,0x3d),
        (59,0xa937,0x4a,0x2a),                # seven meter tiles
        (90,0xa98e,0x2b,0x29),                # SMB3 run meter
        (81,0xafeb,0x23,0x2b),                # River City HP
        (85,0xb1c8,0x23,0x12),                # Dragon Power
        (24,0xbf88,0x23,0x12),                # Mr Gimmick
        (121,0xbd7d,0x23,0x12),               # Rogue Dawn
    ]:
        change(bank,pc,(169,old),new)
    for bank,pc in [(121,0xbc2b),(85,0xb2d1),(63,0xafcf),(118,0xbf4f)]:
        change(bank,pc,(32,35),18)
    # Keep the CV3 queue footprint at 22 bytes. HP and hearts share the
    # top row, followed by the six-letter weapon field on the row below.
    change(84,0xb082,(169,35),18)
    change(84,0xb087,(169,19),10)
    pos=at(84,0xb177)
    assert out[pos:pos+19]==bytes.fromhex('1119000024110e0a1b1d000024242424242424')
    out[pos:pos+13]=bytes.fromhex('111900002424111d0000202b06')
    for pc,old in [(0xb11b,0xbd),(0xb11f,0xbc)]:
        change(84,pc,(157,old),old-2)
    # Retain native HP/MP, spell and experience formatting. Removing four
    # padding tiles funds a third command within the old 34-byte queue cap.
    p=at(69,0xaa3f)
    original=bytes.fromhex('a9209daf04a9429db004a90e9db104e8e8e8ad34ab20b7aaad35ab20b7aaada27c20bcaaa92420b7aaad36ab20b7aaad37ab20b7aaada37c20bcaaa92420b7aa20b7aa20b7aa4c88aaa9209daf04a9629db004a90e9db104e8e8e820e1aaad3bab20b7aa20ffaaa92420b7aa4caeaa')
    assert parent[p:p+len(original)]==original
    def packet(target,size):
        return f"""
lda #$20
sta $04af,x
lda #${target:02x}
sta $04b0,x
lda #${size:02x}
sta $04b1,x
inx
inx
inx
"""
    src=''
    for index,target in enumerate((0x2b,0x6b)):
        src+=packet(target,5)+f"""
lda ${0xab34+2*index:04x}
jsr $aab7
lda ${0xab35+2*index:04x}
jsr $aab7
lda ${0x7ca2+index:04x}
jsr $aabc
"""
    src+=packet(0x12,13)+"""
jsr $aae1
lda $ab3b
jsr $aab7
jsr $aaff
jmp $aaae
"""
    worker=assemble(src,0xaa3f)
    assert len(worker)<=len(original)
    out[p:p+len(original)]=worker.ljust(len(original),b'\xea')
    return bytes(out)

def observe(image,lead,key):
    import coop_mini_walk
    def track(script,marker):
        hook='if update==30 then qm.origin='
        assert script.count(hook)==1
        return script.replace(hook,"""
   if update==30 or update==90 or update==180 then
    qm.camera=qm.camera or {}
    qm.camera[tostring(update)]=r(0x71f)+256*r(0x71d)
   end
   qm.motion=qm.motion or {}
   if update==40 or update==100 or update==160 then
    local snapshot={update}
    for y=0,3 do
     local line={}
     for x=0,31 do line[#line+1]=emu.read(0x2000+y*32+x,emu.memType.nesPpuDebug) end
     snapshot[#snapshot+1]=line
    end
    table.insert(qm.motion,snapshot)
   end
"""+hook)
    name='meterrows-'+key
    coop_mini_walk.observe(image,'MINI MARIO',name,mirror=False,lead=lead,
                           transform=track,expected_pages=[968])
    def decode(row):
        return ''.join(str(x) if x<10 else chr(55+x) if x<36 else ' ' if x==36 else '*' for x in row)
    print(lead,[decode(v) for v in read(name)['checks']['motion'][-1][1:]],flush=True)

def compare_link(parent,image):
    from coop_mario_kernel import MPU
    cpus=[]
    for data in (parent,image):
        pos=at(69,0xa000)
        memory=bytearray(65536)
        memory[0xa000:0xc000]=data[pos:pos+8192]
        cpus.append(MPU(memory=memory))
    count=0
    for value in range(256):
        for exp in (0,9999,65535):
            packets=[]
            for c in cpus:
                m=c.memory
                m[0x7ca2:0x7ca6]=bytes([value,255-value,exp&255,exp>>8])
                m[0x7cad]=value%8
                m[0x4ae:0x505]=bytes([0xcc])*87
                c.pc,c.x,c.sp,c.p=0xaa3f,0,0xef,0x20
                c.stPushWord(0x7ffe)
                for _ in range(6000):
                    if c.pc==0x7fff:break
                    c.step()
                assert c.pc==0x7fff and c.sp==0xef and m[0x4ae]<=34
                end=0x4af+m[0x4ae]
                assert m[end]==0 and m[end+1]==0xcc
                commands={}
                p=0x4af
                while p<end:
                    size=m[p+2]
                    commands[int.from_bytes(m[p:p+2],'big')]=m[p+3:p+3+size]
                    p+=3+size
                assert p==end
                packets.append(commands)
            a,b=packets
            assert b=={0x202b:a[0x2042][:5],0x206b:a[0x2042][6:11],0x2012:a[0x2062][:13]}
            count+=1
    return count

CHILD='8cf73ed751fb82b6a75ead2e5c6fc5630995f91aea1129042a76184fd82f3694'

def build():
    return compose(prev.build())

def verify(parent,image):
    import json
    from coop_edn8_pair import PIN
    assert H(image)==CHILD and H(parent)==prev.CHILD
    def get(key):
        row=read('meterrows-'+key)
        assert row['candidate_SHA256']==(prev.CHILD if key.startswith('before') else CHILD)
        return row['checks']['motion']
    def label(row):
        return ''.join(str(v) if v<10 else chr(v+55) if v<36 else ' ' if v==36 else '*' for v in row)
    cases={'link':'ZELDA II LINK','sypha':'SYPHA','chip':'CHIP','dale':'DALE','dw':'DARKWING DUCK',
           'bass':'BASS','mega':'MEGA MAN','ryan':'RYAN','peach':'SMB2 PEACH','goku':'GOKU',
           'smb3':'SMB3 MARIO','gimmick':'MR GIMMICK','rogue':'ROGUE DAWN','fighter':'FF FIGHTER'}
    required={'link':['SHIELD E00000','HP127','MP127'],'sypha':['HP16','HT10','STAFF'],
              'chip':['HP3'],'dale':['HP3'],'dw':['H4 G00 N'],'bass':['BUSTER'],
              'ryan':['HP48'],'peach':['HP2 MAX2 V0'],'goku':['HP098 P0 W00'],'gimmick':['HP2 OF2 S0']}
    for key,lead in cases.items():
        rows=get(key)
        assert [r[0] for r in rows]==[40,100,160]
        for _,a,b,c,d in rows:
            assert label(a[:18]).strip()==lead and label(c[:18]).strip()=='MINI MARIO',key
            assert label(c[19:29])=='WORLD TIME' and d[19:22]==[1,40,1],key
            assert b[2:8]==d[2:8]==[36,0,0,0,0,0] and b[18:22]==[46,41,0,0],key
        hud='|'.join(map(label,(a,b,c,d)))
        for value in required.get(key,[]):assert value in hud,(key,value,hud)
        if key=='smb3':assert label(b[9:17])=='********'
    assert label(get('beforechip')[-1][3][:18]).strip()!='MINI MARIO'
    assert label(get('beforelink')[-1][4][2:8])=='SHIELD'
    assert label(get('beforebass')[-1][2][3:9])=='BUSTER'
    assert get('beforerogue')[-1][1:4]==get('rogue')[-1][1:4]
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
               leads=cases,partner='MINI MARIO',zelda_packets=compare_link(parent,image),
               scope='Mesen nametables at updates 40, 100, 160. Shared HUD protected. Private build uses these positions in solo too. No hardware or campaign qualification.',
               remaining=['Rogue Dawn energy absent both before and after; Mega Man opening weapon not displayed',
                          'Ship bars need separate layout','P2-specific ability meters and upgrade parity'])
    (QA/'coop-meterrows-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof

def qualify():
    parent=prev.build()
    image=compose(parent)
    verify(parent,image)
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
