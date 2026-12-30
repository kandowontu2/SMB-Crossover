"""Packed movement frames for both P2 Battletoads. Private MMC5 only."""
import json
import zipfile
from pathlib import Path
import coop_partner_skin as skin
from coop_partner_skin import runs, H, read, QA, CHR, PAGES, at
from coop_giant_crush import assemble
from coop_multibody import registry
from coop_multibody_sources import signed

FORMS=('RASH','ZITZ')
# The existing 63 layouts use IDs 0..62. Escape 63 carries an even byte
# count and interleaved tile/coordinate bytes. X occupies two bits, with
# bit 6 selecting the side so the existing facing bit mirrors it directly.
EXTRA="""
tax
ldy #$00
cmp #$3f
beq @packed
jmp $a0b4
packed:
ldy #$02
lda ($09),y
lsr a
sta $0b
iny
stx $05
jmp $a0c9
position:
ldy $07
lda $05
cmp #$3f
beq @point
tya
clc
jmp $a0fa
point:
iny
sty $07
lda ($09),y
eor $08
pha
and #$3f
sta $06
lda $5d9e
sec
sbc $06
sta $0200,x
pla
asl a
rol a
rol a
jmp $bbef
"""
TAIL="""
and #$03
tay
lda @axis,y
jmp $a121
axis:
.hex 0008f810
"""


def source(image):
    path=Path('docs/qa/checkpoints/2026-10-30/battletoads-source-core-loader-v2/original-core-source-and-controls.zip')
    with zipfile.ZipFile(path) as z:
        body=z.read('build/battletoads-small-core-assets-v1/art.chr')
        poses=z.read('build/battletoads-small-core-assets-v1/poses.json')
    assert H(poses)=='69b5e7fb6b0f7fd6d6df167ced5be7d3b6bc9543c8d4c9f318f85e9147e8b7fe'
    assert body==image[CHR+915*1024:CHR+919*1024]
    return {r['frame']:r for r in json.loads(poses)['frames']}


def pieces(row):
    data=row['descriptor']
    assert data[0]==len(data)-1
    parts=[(t,signed(y),signed(x)) for t,a,y,x in zip(data[1::4],data[2::4],data[3::4],data[4::4])]
    assert all(a in (0,1) for a in data[2::4])
    bottom=max(y for _,y,x in parts)
    center=min(x for _,y,x in parts)+8
    return [(t,bottom-y,x-center) for t,y,x in parts]


def pack(row):
    parts=pieces(row)
    data=bytearray(((915+row['page'])&255,255,len(parts)*2))
    for t,dy,x in parts:
        assert dy<64 and t<64 and not t&1
        data.extend([t,dy+64*(0,8,-8,16).index(x)])
    return data

def compose(parent):
    assert H(parent)==skin.CHILD
    out=bytearray(parent)
    meta=CHR+212*1024
    head=CHR+PAGES[0]*1024
    assert 63 not in parent[head+499:head+562]
    table=CHR+PAGES[1]*1024+0x2d8
    crush=skin.prior.previous
    src=crush.base.SOURCE.replace('bcc @stock\nlda $075f','bcc @stock\njsr @sweep\nlda $075f')+crush.SWEEP
    old=assemble(src,0xb940)
    assert parent[meta+320:meta+1020]==old.ljust(700,b'\xff')
    assert parent[meta+160:meta+290]==parent[meta+16:meta+146]
    # Retain only the first two pose records displaced by the selection.
    # All other Giant offsets address the original data in-place.
    src=src.replace('$b8a0,y','$b810,y').replace('$b8a1,y','$b811,y').replace('$b8a2,y','$b812,y')
    src=src.replace('idle:\nlda #$00','idle:\nlda #$82').replace('fall:\nlda #$0a','fall:\nlda #$8c')
    src=src.replace('.hex 0a141e0a','.hex 8c141e8c')
    # Y is parked in $04 until the mask loop, X is dead before TAX in sweep.
    src=src.replace('right:\n; BIT takes N from the facing byte, so restore the signed offset flags.\nora #$00','right:\ntay')
    src=src.replace('probeOffset:\nora #$00','probeOffset:\ntax')
    src=src.replace('beq @end\nbne @draw\nstock:\njmp $a009\nend:\nrts','bne @draw\nend:\nrts\nstock:\njmp $a009')
    code=assemble(src,0xb940)
    tail=assemble(TAIL,0xbbef)
    assert len(code)<=687 and len(tail)==13,(len(code),len(tail))
    out[meta+320:meta+1020]=code.ljust(687,b'\xff')+tail
    out[meta+146:meta+166]=parent[meta+16:meta+36]
    extra=assemble(EXTRA,0xb8a6)
    pos=assemble(EXTRA+'\njmp @position',0xb8a6)[-2:]
    assert parent[head+0xb1:head+0xb4]==bytes.fromhex('aaa000')
    assert parent[head+0xf6:head+0xfa]==bytes.fromhex('a4079818')
    out[head+0xb1:head+0xb4]=bytes.fromhex('4ca6b8')
    out[head+0xf6:head+0xfa]=b'\x4c'+pos+b'\xea'
    idle=parent[table:table+10]
    assert idle==bytes.fromhex('93f50206040e00080a0c')
    frames=source(parent)
    data=bytearray(idle)
    offsets={1:0}
    for k in (4,5,6):
        offsets[k]=len(data)
        data.extend(pack(frames[k]))
    start=0xb8a6+len(extra)
    assert len(extra)+len(data)<=138,(len(extra),len(data))
    out[meta+166:meta+304]=(extra+data).ljust(138,b'\xff')
    for n in FORMS:
        k=registry(True).index(n)
        assert (out[head+326+k],out[head+381+k])==(0xd8,0x26)
        out[head+381+k]=0xa6
    out[table:table+10]=bytes([129,start&255,start>>8]+[offsets[k] for k in (1,4,5,6,5,5,1)])
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    body=parent[CHR+214*1024:CHR+215*1024]
    def signature(image):
        return skin.sha256(image[meta:meta+1024]+body[:512]+bytes([255])*128+body[640:]+scene).digest()[:8]
    assert parent[tag:tag+8]==signature(parent)
    out[tag:tag+8]=signature(out)
    return bytes(out)

CHILD='6bd2bc3943a708f91fd77a0652fb2be523e76b130ed7862b48cee9fb0f476d6d'


def render(parent,image):
    frames=source(image)
    def check(name,left,x,slots,pad,speed,phase,old,new):
        if name not in FORMS or not speed and not pad&3:
            assert old==new,(name,left,x,slots,pad,speed,phase)
            return
        frame=5 if speed else (4,5,6,5)[(phase>>2)&3]
        row=frames[frame]
        assert new[:2]==((915+row['page'])&255,131)
        expected=bytearray(bytes((48,2,3,8))*64)
        for j in range(slots):expected[16+j*4]=248
        for k,(t,dy,dx) in zip(range(16,16+slots*4,4),pieces(row)):
            sx=x+(8-dx if left else dx)
            sy=192-dy
            if not 0<=sx<256:sx=sy=248
            expected[k:k+4]=bytes((sy,t|193,1+left,sx))
        assert new[2]==expected,(name,left,x,slots,pad,speed,phase,new[2][16:56].hex(),expected[16:56].hex())
    return skin.prior.render_checks(parent,image,changed=check)


def track(text,marker):
    return text.replace(marker,marker+"""
   local o={}
   for j=0x210,0x2fc,4 do
    if r(j)<224 and r(j+1)&193==193 then
     o[#o+1]=table.concat({r(j+1)&62,r(0x5d9e)-r(j),r(j+3)-r(0x5d9d),r(j+2)},'/')
    end
   end
   qm.motion=qm.motion or {}
   local key=table.concat(o,',')
   if key~=qm.lastKey then
    table.insert(qm.motion,{update,r(0xdd),r(0x5d9f),r(0x5da3),r(0x5da2)&64,r(0x14e)+256*(r(0x73e7)&3),key,r(0x5d9d)})
    qm.lastKey=key
   end
""")


def openings(image):
    assert H(image)==CHILD
    for name in FORMS:
        for same in (True,False):
            tag='toads-'+name.lower()+('-double' if same else '-mario')
            runs.mini.observe(image,name,tag,mirror=same,transform=track,expected_pages=[915,916])


def native(image):
    openings(image)
    crush=skin.prior.previous
    for n in ('MARIO','MEGA GIANT MARIO'):
        crush.base.observe(image,n,'toads-giant-'+runs.slug(n))
    crush.encounter(image,'toads-contact')
    runs.mini.aim.rapid.base.rygar(image,'toads')
    w=runs.walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='toads')


def validate_motion(image):
    frames=source(image)
    summary={}
    for name in FORMS:
        for lead in ('double','mario'):
            tag='toads-'+name.lower()+'-'+lead
            row=read(tag)
            assert row['candidate_SHA256']==CHILD and row['name']==name
            q=row['checks']
            assert q['bodyChecks']>=100 and q['cookie']==165 and q['readback']==6144
            seen=set()
            for tick,pad,speed,phase,face,page,record,xpos in q['motion']:
                pose=5 if speed else (4,5,6,5)[(phase>>2)&3] if pad&3 else 1
                seen.add((pose,face))
                assert page==915+frames[pose]['page']
                actual=[tuple(map(int,v.split('/'))) for v in record.split(',')]
                if pose==1:
                    parts=[(t,y,x+4) for t,y,x in reversed(pieces(frames[1]))]
                else:
                    parts=pieces(frames[pose])
                expected=[(t,y,8-x if face else x,1+face) for t,y,x in parts]
                expected=[p for p in expected if 0<=xpos+p[2]<256]
                assert actual==expected,(tag,tick,pose,actual,expected)
            assert {p for p,f in seen}=={1,4,5,6} and {f for p,f in seen}=={0,64}
            summary[tag]=dict(redraws=q['bodyChecks'],pose_changes=len(q['motion'])-1)
    return summary


def build():
    return compose(skin.build())


def qualify():
    from coop_edn8_pair import PIN
    parent=skin.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('skin-gate')['candidate_SHA256']
    results=validate_motion(image)
    assert render(parent,image)==5940
    mount=skin.checks.check_mount(image,extra_page=212)
    crush=skin.prior.previous
    assert crush.sweep_cases(image)==478
    count,peak=crush.base.check_draw(image)
    assert count==1920 and crush.base.movement(parent,image,mixed_parent=True)==9792
    for slug in ('mario','mega-giant-mario'):
        row=read('toads-giant-'+slug)
        assert row['candidate_SHA256']==CHILD
        q=row['checks']
        assert q['bodyChecks']==len(q['motion'])>=70
        assert all(r[2] and r[3] and r[6]>=3 for r in q['motion'])
    row=read('toads-contact')
    assert row['candidate_SHA256']==CHILD
    motion=row['checks']['motion']
    assert [r[12] for r in motion if r[12]>=0]==[256,320,336,352,352,368,384]
    assert motion[-1][4:]==[1,0,196,0,196,0,196,0,-1,7]
    for pose in ('standing','duck'):
        row=read('rygar-toads-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-skin-'+pose)['trace']
    stage=read('toads-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,forms=results,draw_cases=5940,giant_draw=count,
        giant_draw_peak_cycles=peak,giant_block_cases=478,movement=9792,mount=mount,
        scope='Rash and Zitz use original poses 1,4,5,6 on the shared partner timer. Pose 5 in air. Mesen checks changed OAM layouts, not scanline visibility. Shared colors and attacks. No hardware test.')
    (QA/'coop-toads-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (skin.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
