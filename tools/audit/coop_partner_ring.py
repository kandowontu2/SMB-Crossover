"""Private co-op body extension. The last WRAM quarter-page stays untouched."""
import inspect
from unittest.mock import patch
import coop_partner_pit_aim as prev
import coop_partner_toads as bodies
import coop_giant_mixed as giant
from coop_partner_pit_aim import at,H,read,QA
from coop_partner_toads import CHR

BASE=CHR+934*1024


def extend(parent,data):
    assert H(parent)==prev.CHILD and len(data)<=768
    assert parent[BASE:BASE+1024]==b'\xff'*992+bytes(16)+b'\xff'*16
    assert parent[CHR+925*1024:CHR+926*1024]==b'\xff'*1024
    out=bytearray(parent)
    # Both final Bowser rows read the protected FF carrier. The only
    # difference before header publication is 16 invalid cookie bytes.
    branch=at(36,0xb596)
    assert parent[branch-2:branch+5]==bytes.fromhex('c9a5d002a99d8d')
    out[branch]=0x90
    # Copy three blocks on the eighth page, stopping at DF00 on both
    # passes, before the alias probe, publication cookie and top scratch.
    p=at(125,0xaa9a)
    old=giant.loader()
    assert parent[p:p+104]==old+b'\xea'
    import coop_ram_mount as mount
    src=mount.body_source('C')
    src=src.replace(' sta $05',' tax').replace(' lda #3\n sta $5130\n ldx $05',
        ' txa\n eor #6\n beq High\n lda #3\nHigh:\n sta $5130')
    src=src.replace(' lda #0\n sta $2006\n lda $2007\n ldy #0',
                    ' ldy #0\n sty $2006\n lda $2007')
    src=src.replace(' ldx $06\n bne Compare',' bit $06\n bmi Compare')
    src=src.replace(' and #3',' cmp #$df\n beq EndPass\n and #3')
    src=src.replace(' inc $05\n lda $05\n cmp #6\n bcc Page',' inx\n bne Page\nEndPass:')
    src=src.replace('Verified:\n lda #0','Verified:\n tya')
    src=src.replace(' inc $06',' dec $06').rstrip()+',212,166\n'
    code=mount.assemble(src,{'BODY':(0xaa9a,256)})['images']['BODY']
    assert len(code)==104
    out[p:p+104]=code
    out[BASE:BASE+len(data)]=data
    return bytes(out)


def loader_checks(image):
    import coop_expanded_checks as e
    real=e.mounted_bus
    def bus(*args):
        m=real(*args)
        for page,size in ((212,1024),(934,768)):
            start=CHR+page*1024
            m.pages[page]=image[start:start+1024]
            m.payload+=m.pages[page][:size]
        if len(m.ram)==16:
            m.ram[12][6144:7936]=bytes(v^90 for v in m.payload[6144:])
        return m
    with patch.object(e,'mounted_bus',bus):
        result=e.check_mount(image)
        for k in (6144,7167,7168,7424,7935):
            e.mount_case(image,16,0,True,dict(ignore_write=(12,k)))
            e.mount_case(image,16,0,True,dict(ppu_read=k+2+k//1024))
            e.mount_case(image,16,0,True,dict(ppu_read=k+2+k//1024+7944))
            result['fault_refusals']+=3
    return result

def bowser(parent,image):
    import compose_bowser_warm_header_1214 as b
    w,_,watch=b.M.source_classes()
    bundle=w.Symbols.bundle()
    results={}
    for form in (0,8):
        states=[]
        for raw in (parent,image):
            m=watch(dict(bundle,raw=raw))
            b.fields(m,form)
            m.ram[3][:]=bytes([157])*8192
            m.header_watch=True
            b.M.clear(m)
            c=b.M.invoke(m,0xbf20,68)
            assert c.p&1 and m.ppu_reads==16400 and not m.violations and not m.blocked
            assert bytes(m.ram[3][0x1fe0:0x1ff0])==b.HEADER
            assert all(p!=934 for p in m.chr_latches) or raw is parent
            writes=list(m.ram_writes)
            state=tuple(map(bytes,m.ram))
            b.construct(m)
            assert not m.violations and m.ram[3][0x1e29]==(5 if form else 34)
            states.append((state,tuple(map(bytes,m.ram)),writes))
        left,right=states
        assert left[:2]==right[:2] and len(left[2])==len(right[2])
        diff=[(p,q) for p,q in zip(left[2],right[2]) if p!=q]
        assert diff==[((3,k,0),(3,k,255)) for k in range(0x1fe0,0x1ff0)]
        results[form]=dict(ppu_reads=16400,temporary_invalid_header_differences=len(diff),
                           final_bank_match=True,constructor_match=True)
    return results


HEROES=('HULK HOGAN','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','TED DIBIASE','ANDRE THE GIANT')


def poses(name):
    row=read('runs-ring-'+bodies.runs.slug(name))
    assert row['candidate_SHA256']==prev.CHILD and row['name']==name
    unique={}
    for n,pad,_,_,_,key in row['checks']['motion']:
        parts=[tuple(map(int,v.split('/'))) for v in key.split('|')[0].split(',')]
        top=max(p[3] for p in parts)
        left=min(p[4] for p in parts)
        frame=tuple(sorted((page,t,a,top-y,x-left) for page,t,a,y,x in parts))
        unique.setdefault(frame,[]).append((n,pad))
    return unique

# Packed layout 63 has an even length for Battletoads. An odd tag
# encodes an ascending tile run. Y counts pieces from index four.
EXTRA="""
tax
ldy #$00
cmp #$3f
beq @setup
jmp $a0b4
setup:
ldy #$02
lda ($09),y
lsr a
bcs @run
sta $0b
iny
stx $05
jmp $a0c9
run:
iny
lda ($09),y
sta $0b
lda #$ff
sta $05
iny
jmp $a0c9
position:
ldy $07
lda $05
cmp #$ff
beq @ring
cmp #$3f
beq @toad
tya
clc
jmp $a0fa
toad:
jmp $b8ca
ring:
coords:
lda $07
asl a
sec
sbc #$04
tay
lda ($09),y
; Bits 6 and 7 skip one or nine tile pairs in sparse runs.
cmp #$40
bcc @dy
pha
asl a
lda #$02
bcc @skip
lda #$12
skip:
clc
adc $0201,x
sta $0201,x
pla
and #$3f
dy:
sta $06
lda $5d9e
sec
sbc $06
sta $0200,x
iny
lda ($09),y
ldy $08
beq @right
eor #$ff
clc
adc #$09
right:
ora #$00
jmp $a121
"""


def frames(name):
    selected=list(poses(name))[:3]
    result=[]
    for j,f in enumerate(selected):
        width=max(t[4] for t in f)
        tiles=[t[1] for t in f]
        assert len({t[0] for t in f})==1 and all(t[2]&192==64 for t in f)
        assert all(t%2==0 and t<64 for t in tiles)
        result.append((f[0][0],[(t|64,dy,x-width//2+4) for _,t,a,dy,x in f]))
    return result

def compose(parent):
    asm=bodies.assemble
    code=asm(EXTRA,0xbc00)
    pos=asm(EXTRA+'\njmp @position',0xbc00)[-2:]
    data=bytearray(code)
    pointers={}
    for name in HEROES:
        pointers[name]=0xbc00+len(data)
        buf=bytearray()
        offsets=[]
        for page,parts in frames(name):
            offsets.append(len(buf))
            buf.extend((page&255,(page>>8)*64+63,parts[0][0]-7,len(parts)))
            for k,(t,y,x) in enumerate(parts):
                assert 0<=y<64
                skip={0:0,2:64,18:128}[t-parts[0][0]-2*k]
                buf.extend((y|skip,x&255))
        data.extend([129,*((pointers[name]+10).to_bytes(2,'little'))])
        data.extend(offsets[k] for k in (0,1,2,1,2,2,0))
        data.extend(buf)
    out=bytearray(extend(parent,data))
    head=CHR+990*1024
    for n,addr in pointers.items():
        k=bodies.registry(True).index(n)
        assert out[head+381+k]<128
        out[head+326+k],out[head+381+k]=addr&255,addr>>8
    assert out[head+0xf6:head+0xf9]==bytes.fromhex('4cbdb8')
    out[head+0xf7:head+0xf9]=pos
    # Leave the signed Giant page unmodified. Route layout 63 through
    # the new entry before entering the same scan loop.
    assert out[head+0xb1:head+0xb4]==bytes.fromhex('4ca6b8')
    out[head+0xb2:head+0xb4]=bytes.fromhex('00bc')
    return bytes(out)

def render(parent,image):
    profiles={n:frames(n) for n in HEROES}
    def check(name,left,x,slots,pad,speed,phase,old,new):
        if name not in HEROES:
            assert old==new,name
            return
        page,parts=profiles[name][pose(pad,speed,phase)]
        assert new[:2]==(page&255,128+(page>>8)),(name,new[:2],page)
        expected=bytearray(bytes((48,2,3,8))*64)
        for j in range(slots):expected[16+j*4]=248
        for k,(t,dy,dx) in zip(range(16,16+slots*4,4),parts):
            sx=x+(8-dx if left else dx)
            sy=192-dy
            if not 0<=sx<256:sx=sy=248
            expected[k:k+4]=bytes((sy,t|193,1+(left^64),sx))
        assert new[2]==expected,(name,left,x,slots,pad,speed,phase,new[2][16:76].hex(),expected[16:76].hex())
    return bodies.skin.prior.render_checks(parent,image,changed=check,body_page=934)


def pose(pad,speed,phase):
    return 2 if speed else (1,2,1,2)[(phase>>2)&3] if pad&3 else 0

def native(image,names=HEROES,same=False):
    def track(text,marker):
        if same:
            assert 'qm.readback=6144' in text
            text=text.replace('qm.readback=6144',"""
 for j=0,767 do
  assert(r(0xbc00+j)==emu.read(934*1024+j,emu.memType.nesChrRom),'Ring byte '..j)
 end
 qm.readback=6144""")
        return bodies.track(text,marker)
    for name in names:
        tag='ring-'+bodies.runs.slug(name)+('-double' if same else '')
        bodies.runs.mini.observe(image,name,tag,mirror=same,transform=track,
                                 expected_pages=sorted({page for page,_ in frames(name)}))

def exclusions(image):
    import coop_cold_capacity as cap
    import audit_chr933_actor_readers_1214 as actor
    raw=cap.ROM.read_bytes()
    assert H(raw)==cap.PIN
    ice=cap.ice_repacking(image,raw)
    assert 934 not in ice['physical_pages']
    # Rebind the repacked ice table separately as in image_review.
    func=actor.A.Keepers.current_writers
    original=inspect.getsource
    source=original(func)
    source=source.replace("if sha256(raw[row['offset']:", "if row['name']=='IcPosePage' or sha256(raw[row['offset']:")
    source=source.replace('(6,body+2 if pool<4 else 21),(7,367 if pool<4 else 21)',
                          '(4,body+2 if pool<4 else 21),(5,367 if pool<4 else 21)')
    proof=original(actor.review).split('    tail=')[0]
    proof=proof.replace('933','934').replace('925,934','925,925')
    proof=proof.replace('assert raw[B.off(B.START)', 'expected[0xb596-B.START]=0x90\n    assert raw[B.off(B.START)')
    scope=dict(vars(actor))
    exec(proof+'    return list(before)',scope)
    with patch.object(inspect,'getsource',lambda f:source if f is func else original(f)):
        former=scope['review'](image)
    with patch.object(cap,'TARGET',{934,990,993,1015,1016,1017}):
        cold=cap.cold_readers(image)
        music=cap.music_readers(image)
    return dict(former=former,ice=ice['physical_pages'],cold=cold['observed_source_pages'],
                music_routes=len(music['routes']))

CHILD='687034d5531add056a637928ddf4e4c047ef7b84addba288cf3605bda6f0b684'


def build():
    return compose(prev.build())


def verify_hero(name,same):
    tag='ring-'+bodies.runs.slug(name)+('-double' if same else '')
    row=read(tag)
    assert row['candidate_SHA256']==CHILD and row['name']==name
    q=row['checks']
    assert q['bodyChecks']>=70 and q['cookie']==165 and q['readback']==6144
    assert q['origin'][1]==q['landing'][1]>q['jump'][1]
    seen=set()
    plans=frames(name)
    for tick,pad,speed,phase,face,page,record,xpos in q['motion']:
        k=pose(pad,speed,phase)
        seen.add((k,face))
        src,parts=plans[k]
        assert page==src
        actual=[tuple(map(int,v.split('/'))) for v in record.split(',')]
        expected=[(t&62,y,8-x if face else x,1+(face^64)) for t,y,x in parts]
        expected=[p for p in expected if 0<=xpos+p[2]<256]
        assert actual==expected,(tag,tick,k,actual,expected)
    assert {k for k,_ in seen}=={0,1,2} and {f for _,f in seen}=={0,64},(name,seen)
    return dict(redraws=q['bodyChecks'],motion_changes=len(q['motion'])-1,
                pose_facing_combinations=sorted(seen))


def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('arrows-gate')['candidate_SHA256']
    motions={name:[verify_hero(name,same) for same in (False,True)] for name in HEROES}
    for pose_name in ('standing','duck'):
        row=read('rygar-ring-'+pose_name)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-arrows-'+pose_name)['trace']
    stage=read('ring-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,render_checks=render(parent,image),wrestlers=motions,
        bootstrap=loader_checks(image),bowser=bowser(parent,image),readers=exclusions(image),
        scope='P2 wrestlers with Mario leading then matching partners, openings only. Idle and two movement poses, second stride reused in air. Shared palette and collision. No hardware test.')
    (QA/'coop-ring-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
