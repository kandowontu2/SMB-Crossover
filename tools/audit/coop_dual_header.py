"""Stack both names and scores using the live canonical text writer."""
from hashlib import sha256
from pathlib import Path
import coop_hud_route as route
import coop_card_text as text
from coop_expansion import CHR,call
from coop_hud_route import H,QA,at,read,assemble

DATA=0xba97
BRIDGE=0xbbb9

def workers(parent):
    at3=at(3,DATA)
    rows=list(zip(*(parent[at3+n*256:at3+(n+1)*256] for n in range(4))))
    tiles=list(dict.fromkeys(rows))
    assert len(tiles)==71
    packed=bytes(tiles.index(row) for row in rows)+bytes(v for n in (0,1) for t in tiles for v in (t[n+2],t[n]))
    assert all(tuple(packed[256+(n%2)*142+2*packed[y]+int(n<2)] for n in range(4))==rows[y] for y in range(256))
    draw=assemble("""
lda $0722
lsr a
tya
pha
lda $ba97,y
rol a
tay
lda $bb97,y
sta $0507,x
lda $bc25,y
sta $0508,x
tya
lsr a
pla
tay
bcs $b9d5
""",0xb9af)
    capture=DATA+len(packed)
    bridge=call(131,capture)+"""
commit:
jsr $aca4
ldx #$0f
copy:
lda $04b2,x
sta $b800,x
dex
bpl @copy
rts
publish:
ldx #$0f
send:
lda $b800,x
sta $04db,x
dex
bpl @send
rts
"""
    def label(name):
        return int.from_bytes(assemble(bridge+'\njmp @'+name,BRIDGE)[-2:],'little')
    capture_text=text.capture_source()
    first=capture_text.split('ldx #$0f\nsaveName:')[0]
    last=capture_text[capture_text.index('ldx #$00\nrestorePacket:'):].split(text.COMMIT_TAIL)[0]
    # Selection is still in mode 2. No P2 actor exists until after commit.
    # Retire the temporary queue bytes before returning to the menu, keeping
    # the newly initialized power tier at 5DAA clear.
    first=first.replace('ldx #$14\nsavePacket:\nlda $04af,x\npha',
        'lda $04af\npha\nlda $04b0\npha\nlda $04b1\npha\nldx #$11\nsavePacket:\nlda $04b2,x\nsta $5dab,x')
    last=last.replace('ldx #$00\nrestorePacket:\npla\nsta $04af,x\ninx\ncpx #$15\nbne @restorePacket',
        'ldx #$11\nrestorePacket:\nlda $5dab,x\nsta $04b2,x\nlda #$00\nsta $5dab,x\ndex\nbpl @restorePacket\npla\nsta $04b1\npla\nsta $04b0\npla\nsta $04af')
    body=assemble(first+call(12,label('commit'),False)+last+'rts\n',capture)
    header=capture+len(body)
    emit=text.header_source().replace('lda $b800,x\nsta $04db,x','')
    emit=emit.replace('ldx #$05\nscores:',call(12,label('publish'),False)+'\nldx #$05\nscores:')
    start="""
sta $016a
"""+call(194,0xa32c,False)+"""
php
pha
cmp #$00
bne @skip
lda $0767
cmp #$c2
bne @skip
lda $04ae
cmp #$3c
beq @active
skip:
pla
plp
rts
active:
"""
    # Keep TIME aligned and share the icon packet with both coin digits.
    template=text.packet_template()
    compact=template.replace(bytes.fromhex('20520b20181b150d2424'),
                             bytes.fromhex('20530a20181b150d24'))
    compact=compact[:-6]+bytes.fromhex('2032042e29000000')
    assert len(compact)==85
    emit=emit.replace(template.hex(),compact.hex()).replace('#$53','#$54')
    for old,new in [('4c8','4c7'),('4ee','4ed'),('4f7','4f6')]:
        emit=emit.replace('$0'+old,'$0'+new)
    emit=emit.replace('lda #$54','lda $07bb\nsta $0501\nlda $07bc\nsta $0502\nlda #$54')
    bridge=bridge.replace('$04db','$04da')
    emit=assemble(start+emit.replace('php\npha\n','',1),header)
    code=packed+body+emit
    assert len(code)<=1024,len(code)
    return code,assemble(bridge,BRIDGE),draw,header

def compose(parent):
    assert H(parent)==route.CHILD
    out=bytearray(parent)
    code,bridge,draw,header=workers(parent)
    def put(p,old,new):
        assert parent[p:p+len(old)]==old and len(new)<=len(old),(p,len(new))
        out[p:p+len(old)]=new.ljust(len(old),b'\xea')
    offset=at(3,DATA)
    put(offset,parent[offset:offset+1024],code)
    put(at(3,0xb9af),bytes.fromhex('ad22074a900eb997ba9d0705b997bb9d0805b012b997bc9d0705b997bd9d0805'),
        draw)
    put(at(3,0xb148),bytes.fromhex('8d6a01a92c8d6c01a9a38d6d01a9c24c5a01'),
        assemble(f'jmp ${header:04x}',0xb148))
    put(CHR+1016*1024+0x8a,bytes.fromhex('4ca4ac'),assemble('jmp $bbb9',0xac8a))
    meta=CHR+212*1024
    put(meta+0x3b9,bytes([234])*54,bridge)
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    b=parent[CHR+214*1024:CHR+215*1024]
    def signature(data):
        return sha256(data[meta:meta+1024]+b[:512]+bytes([255])*128+b[640:]+scene).digest()[:8]
    put(tag,signature(parent),signature(out))
    return bytes(out)

def native(image):
    from unittest.mock import patch
    import coop_mini_walk as walk
    original=walk.observe
    def capture(*args,**kw):
        transform=kw['transform']
        def dual(script,marker):
            script=transform(script,marker)
            for field in ('qm.lives.top_name_row','qm.stage_top_name_row'):
                lines=[line for line in script.splitlines() if field in line and '0x2040+i' in line]
                assert len(lines)==1,field
                script=script.replace(lines[0],lines[0].replace('0x2040+i','0x2000+i'))
            return script.replace('qm.lives_captured=true',"""
   qm.motion=qm.motion or {}
   local card={0}
   for _,p in ipairs({0x2000,0x2020,0x2040,0x2060,0x23c0}) do
     local row={}
     for k=0,(p==0x23c0 and 7 or 31) do row[#row+1]=emu.read(p+k,emu.memType.nesPpuDebug) end
     table.insert(card,row)
   end
   table.insert(qm.motion,card)
   qm.lives_captured=true
""")
        return original(*args,**dict(kw,transform=dual))
    with patch.object(walk,'observe',capture):
        route.native(image,'dualhud')

def compare_columns(parent,image):
    from coop_mario_kernel import MPU
    from itertools import product
    cpus=[]
    for data in (parent,image):
        mem=bytearray(65536)
        for bank,addr in [(3,0xa000),(127,0xe000)]:
            pos=at(bank,addr)
            mem[addr:addr+8192]=data[pos:pos+8192]
        cpus.append(MPU(memory=mem))
    count=extra=0
    for tile,side,parity in product(range(256),range(2),range(2)):
        results=[]
        for c in cpus:
            m=c.memory
            m[0:0x800]=bytes(2048)
            m[0x4a1:0x4ae]=bytes((tile+17*i)&255 for i in range(13))
            m[0x722:0x725]=bytes([side,32,159 if parity else 144])
            m[0x729]=parity
            m[0x503]=31*side
            m[0x5c8:0x5cf]=bytes([0x11]*7)
            c.pc,c.sp,c.p,c.processorCycles=0xb989,0xef,0x61,0
            c.stPushWord(0x7ffe)
            for _ in range(2000):
                if c.pc==0x7fff:break
                c.step()
            assert c.pc==0x7fff
            results.append((c.a,c.x,c.y,c.sp,c.p,m[:256],m[512:2048]))
        assert results[0]==results[1],(tile,side,parity)
        count+=1
        extra=max(extra,cpus[1].processorCycles-cpus[0].processorCycles)
    return dict(columns=count,max_added_cycles=extra)

def names(image):
    from check_coop_lives_pair import Bus,MPU
    from coop_partner_skin import extended,selector,checks
    solo=checks.audit.N.Lives.T.B.ROM.read_bytes()
    source=checks.audit.C.source_parent(solo)
    rows=checks.roster(source)
    with extended():
        snapshots=selector.snapshots(source,rows)
        fields=selector.SAVED
    assert len(snapshots)==102 and len(fields)==32
    class NamesBus(Bus):
        def map(self,index,tag):
            if tag & 128 or tag==12:return super().map(index,tag)
            assert index==2,(index,tag)
            self.maps[index]=tag
            list.__setitem__(self,0x5114+index,tag)
        def __getitem__(self,addr):
            if isinstance(addr,int) and 0xc000<=addr<0xe000:
                if self.maps[2]==2 and 0xdfe0<=addr<=0xdfe3:
                    return 0  # Unmounted Contra Force cache at initial selection.
                assert self.maps[2]&128,(n,self.maps,hex(addr),hex(self.cpu.pc))
            return super().__getitem__(addr)
    m=NamesBus(image)
    c=m.cpu=MPU(memory=m)
    low=255
    def run(tag,pc,a=0,y=0):
        nonlocal low
        m.map(1,tag)
        m[0x145]=tag
        m[0x16a]=a
        c.pc,c.sp,c.a,c.x,c.y,c.p=pc,0xef,a,0,y,0x21
        c.stPushWord(0x7ffe)
        for _ in range(14000):
            if c.pc==0x7fff:break
            low=min(low,c.sp)
            assert c.sp>=0x80 and m[c.pc],(n,hex(c.pc),c.sp,m.maps,bytes(m[c.sp+257:496]).hex())
            c.step()
        assert c.pc==0x7fff and c.sp==0xef and m.maps[1]==tag,(hex(c.pc),m.maps)
    def apply(snap):
        for addr,v in zip(fields,snap):m[addr]=v
    def name():
        run(194,0xa32c)
        return bytes(m[0x4b2:0x4c2])
    labels={}
    for n,snap in snapshots.items():
        apply(snap)
        labels[n]=name()
        assert any(v!=36 for v in labels[n]),n
    count=0
    for j,n in enumerate(snapshots):
        for p1 in (n,list(snapshots)[(j+13)%102]):
            m.packet[0x1800:0x1820]=snapshots[p1]
            apply(snapshots[n])
            m[0x7307],m[0x76a],m[0x6003],m[0x4ae]=2,2,0,12
            m[0xdc],m[0xdd]=0,128
            m[0x4af:0x4c4]=bytes(range(21))
            run(12,0xac1c)
            assert m[0x76a]==3 and m[0x767]==194,(n,m[0x76a])
            assert bytes(m[a] for a in fields)==snapshots[p1],(n,p1)
            assert bytes(m[0xb800:0xb810])==labels[n],(n,labels[n],m[0xb800:0xb810])
            assert m[0x4ae]==12 and bytes(m[0x4af:0x4c4])==bytes(range(21))
            assert not any(m[0x5daa:0x5dbd])
            m[0x7307]=0
            m[0x7af:0x7bd]=bytes([1,2,3,4,5,6,7,8,9,0,1,2,3,4])
            run(131,0xb148,y=40)
            assert m[0x4ae]==84 and m[0x503]==0,(n,m[0x4ae])
            assert bytes(m[0x4c7:0x4d7])==labels[p1] and bytes(m[0x4da:0x4ea])==labels[n],(n,p1)
            assert m[0x4ed:0x4f3]==[1,2,3,4,5,6] and m[0x4f6:0x4fc]==[7,8,9,0,1,2]
            assert m[0x501:0x503]==[3,4]
            count+=1
    return dict(canonical=len(labels),pairs=count,min_SP=low)

CHILD='8aac4cd0b739ed6d36f40d2199f5779f998f43411f7d5f208438652afcdbebfd'
prev=route.score.prev

def build():
    return compose(route.compose(route.score.build()))

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    scored=route.score.compose(parent)
    routed=route.compose(scored)
    image=compose(routed)
    assert H(image)==CHILD
    assert read('scorefit-gate')['candidate_SHA256']==H(scored)
    native=read('dualhud')
    assert native['candidate_SHA256']==CHILD
    rows=native['checks']['motion']
    assert [r[0] for r in rows]==[0,100,510,600,700]
    for n,a,b,c,d,attr,*state in rows:
        assert a[1:17]==[36]*5+[22,10,27,18,24]+[36]*6
        assert c[1:17]==[36]*3+[22,18,23,18,36,22,10,27,18,24]+[36]*3
        assert attr==[170]*4+[174]+[170]*3
        assert b[2:8]==[36,0,0,0,2*int(n>=510),0]
        assert d[2:8]==[36,0,int(n>=600),0,0,0]
        assert b[18:22]==[46,41,0,int(n>=510)]
        assert d[19:22]==[1,40,1]
        if n:assert state==[2*int(n>=510),int(n>=600),int(n>=510),0]
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),
        score_SHA256=H(scored),route_SHA256=H(routed),mapper_SHA256=PIN,
        columns=compare_columns(routed,image),hud=route.check(scored,routed),
        awards=route.score.cpu_checks(parent,image),selection=names(image),
        scope='Mesen Mario/Mini lives and 1-1, P1 coin and P2 mushroom. CPU comparisons cover 102 names in 204 pairs, full column writes and shared queue behavior. No hardware, full campaign or roster-specific HUD override guarantee.',
        remaining=['Check character-specific meters over both names','Delayed shell chains and end-of-stage awards','Interrupt margins on deepest callers'])
    (QA/'coop-dualhud-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return image

def install():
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
