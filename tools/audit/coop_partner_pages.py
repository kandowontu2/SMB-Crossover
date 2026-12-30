"""Compare physical sprite bank writes for both players in matching pairs."""
import coop_pose_runs as runs
import coop_giant_crush as previous
from coop_pose_runs import CHR, PAGES, H, read, QA


def banks(text,marker):
    return text.replace(marker,marker+"""
   if qm.pagesLive and qm.pagesLive[0] and qm.pagesLive[7] then
    local key=table.concat({qm.pagesLive[0],qm.pagesLive[7],r(0x73e0),r(0x147),r(0x73e7),r(0x14e)},',')
    qm.motion=qm.motion or {}
    if key~=qm.lastKey then
     table.insert(qm.motion,{update,key})
     qm.lastKey=key
    end
   end
""")+"""
local upper=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then upper=(v&3)*256
 elseif a>=0x5120 and a<=0x5127 then
  qm.pagesLive=qm.pagesLive or {}
  qm.pagesLive[a-0x5120]=upper+v
 end
end),emu.callbackType.write,0x5120,0x5130)
"""


FORMS={'SONIC':224,'SUPER SONIC':226}


def native(image,after=False):
    for name,page in FORMS.items():
        tag='banks-'+('after-' if after else 'before-')+runs.slug(name)
        runs.mini.observe(image,name,tag,transform=banks,expected_pages=[page] if after else None)
        print(read(tag)['checks']['motion'][:5])


def compose(parent):
    assert H(parent)==previous.CHILD
    out=bytearray(parent)
    packet=b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES[:2])
    for name,page in FORMS.items():
        # The NMI transforms mode $85 from 16/17 to 224/226 for P1 only.
        # P2 slot 7 must select the physical page directly. The existing
        # geometry draws right before left, bottom before top.
        low=16+int(name=='SUPER SONIC')
        old=bytes([low,0x55])+bytes.fromhex('60624042')
        assert packet.count(old)==1
        offset=packet.index(old)
        pos=CHR+1024*PAGES[offset//1024]+offset%1024
        assert offset%1024<=1018
        out[pos:pos+6]=bytes([page,0x15,34,32,2,0])
    return bytes(out)

CHILD='e4dd6340300f1a5534f114a3f3f324b4d967644ef425b3b99c662e05c95f0b51'


def mixed(image):
    def track(text,marker):
        return banks(text,marker).replace(marker,marker+"""
   local face=r(0x5da2)&64
   local slots=0
   for j=0x210,0x2fc,4 do
    local t=r(j+1)
    if r(j)<224 and t&193==193 then
     local col=(t>>1)&1
     local row=(t>>5)&1
     assert((t&62)==2*col+32*row)
     assert(r(j+2)==1+face)
     assert(r(j+3)==r(0x5d9d)+8*(col~(face>>6)))
     assert(r(j)==r(0x5d9e)-16*(1-row))
     slots=slots|(1<<(2*row+col))
    end
   end
   assert(slots==15,'missing partner pieces '..slots)
""").replace("r(0x73e7),r(0x14e)","r(0x73e7),r(0x14e),face")
    for name,page in FORMS.items():
        tag='banks-mario-'+runs.slug(name)
        runs.mini.observe(image,name,tag,mirror=False,transform=track,expected_pages=[page])
        print(read(tag)['checks']['motion'][:5])


def build():
    return compose(previous.build())


def render_checks(parent,image,*,skin=False,changed=None,body_page=None):
    from coop_mario_kernel import MPU
    from itertools import product
    from coop_multibody import registry
    names=registry(True)
    def mounted(data):
        ram=bytearray(65536)
        ram[0xa000:0xbc00]=b''.join(data[CHR+p*1024:CHR+(p+1)*1024] for p in (*PAGES,212))
        if body_page is not None:
            start=CHR+body_page*1024
            ram[0xbc00:0xbf00]=data[start:start+768]
        return MPU(memory=ram)
    old,new=mounted(parent),mounted(image)
    count=0
    for (idx,name),left,x,slots,(pad,speed,phase) in product(enumerate(names),(0,64),
            (0,120,252),(0,2,60),((0,0,0),(1,0,4),(2,0,8),(65,0,0),(128,253,0),(0,3,0))):
        results=[]
        for cpu in (old,new):
            m=cpu.memory
            m[:0x8000]=bytes(0x8000)
            m[0x76b],m[0x768],m[0x6002]=idx,35,19
            m[0xdd],m[0x5d9f],m[0x5da3],m[0x5da2]=pad,speed,phase,left
            m[0x5d9d],m[0x5d9e]=x,192
            m[0x200:0x300]=bytes((48,2,3,8))*64
            for j in range(slots):
                m[0x210+j*4]=248
            cpu.pc,cpu.sp,cpu.p=0xa000,244,32
            cpu.stPushWord(0x7fff)
            for _ in range(6000):
                if cpu.pc==0x8000:break
                cpu.step()
            assert cpu.pc==0x8000 and cpu.sp==244
            results.append((m[0x14e],m[0x73e7],m[0x200:0x300]))
        if changed is not None:
            changed(name,left,x,slots,pad,speed,phase,*results)
        elif skin and name=='KAMIKAZE MARIO':
            assert results[0][:2]==(18,128) and results[1][:2]==(186,130)
            assert results[0][2]==results[1][2]
        elif skin or name not in FORMS:
            assert results[0]==results[1],name
        else:
            page=FORMS[name]
            assert results[0][:2]==(16+(page==226),129)
            assert results[1][:2]==(page,128)
            expected=bytearray(bytes((48,2,3,8))*64)
            for j in range(slots):
                k=16+4*j
                if j>=4:
                    expected[k]=248
                    continue
                col=(j&1)^1
                row=1-j//2
                sx=x+8*(col^(left>>6))
                sy=176+16*row
                if sx>=256:sx=sy=248
                expected[k:k+4]=bytes((sy,193+32*row+2*col,1+left,sx))
            assert results[1][2]==expected,(name,x,left,slots,results[1][2][16:32],expected[16:32])
        count+=1
    return count


def qualify():
    import json
    from coop_edn8_pair import PIN
    from coop_expanded_checks import check_mount
    parent=previous.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('giantcrush-gate')['candidate_SHA256']
    assert sum(a!=b for a,b in zip(parent,image))==12 and len(parent)==len(image)
    checks=render_checks(parent,image)
    assert checks==5940
    result=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,draw_cases=checks,mount=check_mount(image,extra_page=212),
        scope='P2 Sonic and Super Sonic standing poses, both directions. No new walk frames or palette changes. Mesen only.',
        forms={})
    for name,page in FORMS.items():
        samples={}
        for kind in ('before','after','mario'):
            row=read('banks-'+kind+'-'+runs.slug(name))
            assert row['name']==name and row['candidate_SHA256']==(previous.CHILD if kind=='before' else CHILD)
            q=row['checks']
            assert q['cookie']==165 and q['readback']==6144 and q['bodyChecks']>=70
            motion=[list(map(int,r[1].split(','))) for r in q['motion']]
            assert motion
            if kind=='mario':
                assert {r[-1] for r in motion}=={0,64}
            else:
                assert all(r[0]==page and r[2]==133 for r in motion)
            assert all(r[1]==(272+(page==226) if kind=='before' else page) for r in motion)
            samples[kind]=dict(redraws=q['bodyChecks'],p2_page=motion[0][1])
        result['forms'][name]=samples
    for pose in ('standing','duck'):
        q=read('rygar-banks-'+pose)
        assert q['passed'] and q['candidate_SHA256']==CHILD
        assert q['trace']==read('rygar-giantcrush-'+pose)['trace']
    stage=read('banks-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    (QA/'coop-banks-gate.json').write_text(json.dumps(result,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (previous.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
