"""Keep the partner head-contact offset until the deferred native block bump."""
from unittest.mock import patch
import coop_pose_tail as prev
from coop_pose_tail import H,at,assemble,QA,read

CHILD='b0e0c1e9b5e5959e15ac5da1f2cdb52e8d817751b1d75410c0740c7b8ac60d64'

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    def edit(pc,before,after):
        p=at(43,pc)
        assert len(before)==len(after) and out[p:p+len(before)]==before
        out[p:p+len(before)]=after
    # Move both self-contained leaves into the three retired bytes.
    body=parent[at(43,0xaa05):at(43,0xaa45)]
    helper=assemble('sta $5dba\nlda $05\nsta $5da5\nrts',0xaa42)
    edit(0xaa02,b'\xea'*3+body+b'\xea'*8,body+helper+b'\xea'*2)
    edit(0xa8fe,bytes.fromhex('4c05aa'),bytes.fromhex('4c02aa'))
    edit(0xa88f,bytes.fromhex('4c10aa'),bytes.fromhex('4c0daa'))
    # C7EA leaves the winning offset (2 or 11) in 05. Both are
    # nonzero, so STX/BNE still takes the stop path after the JSR.
    edit(0xa99b,bytes.fromhex('8dba5d'),bytes.fromhex('2042aa'))
    return bytes(out)

def build():
    return compose(prev.build())

def fixture(image):
    # Replace the opening Goomba with a lift further right, leaving the
    # real coin block, its contents and all collision routines untouched.
    seed=bytes.fromhex('1ec2006b068b8663b7')
    assert image.count(seed)==1
    return image.replace(seed,bytes.fromhex('39a8ff')+seed[3:])

def native(image,label,target=246):
    import coop_rygar_pair as pair
    old=pair.route
    def route(text):
        text=old(text).replace('>=186','>=300').replace('#audio.frames<=192','#audio.frames<=320')
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        src="""
 local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
 local lead=r(0x75)+256*r(0x5c)
 emu.setInput({right=n>=35 and lead<180},0,0)
 emu.setInput({right=n>=30 and x<TARGET,a=n>=245 and n<280},1,1)
 qm.test=qm.test or {}
 if n%12==0 or (n>=240 and n<=270) then
  table.insert(qm.test,{n,x,r(0x5d9e),r(0x5da5),r(0x5dbb),r(0x440),r(0x5be),r(0x5b6),r(0x5b7)})
 end
"""
        return text[:a]+src.replace('TARGET',str(target))+text[b:]+"""
emu.addMemoryCallback(guarded(function()
 if r(0x5dba)~=0 and qm.test then
  table.insert(qm.test,{-1,r(0x75)+256*r(0x5c),r(0x5dba),r(0x5da5),r(0x5dbb),r(9)+256*r(10),r(5)})
 end
end),emu.callbackType.exec,0x9ef5)
"""
    with patch.object(pair,'route',route):
        pair.native(lambda:fixture(image),'MARIO','ceiling-'+label)
    t=read('rygar-ceiling-'+label)['trace']
    print([r for r in t if r[0]==-1],t[-1],flush=True)

def columns(image):
    from itertools import product
    from coop_lead_checks import machine
    c=machine(image,43,206)
    m=c.memory
    def run(pc,end):
        c.pc=pc
        for _ in range(800):
            if c.pc==end:return
            c.step()
        raise AssertionError(hex(c.pc))
    saved=(0x75,0x5c,0xbd,0x8e,0x759,0x75b,0x717,0xd)
    count=0
    for page,scroll,x,offset,big,tier,stale,tile in product(
            (0,1),(0,144,207),(38,44,102,108),(2,11),(0,1),range(3),(0,2,11,255),(0x51,0xc0)):
        if (x+scroll+3)//16==(x+scroll+12)//16:continue
        world=page*256+scroll+x+offset+1
        ptr=0x300+208*((world>>8)&1)+(world//16)%16
        row=96-16*big
        m.map(1,171)
        m.map(2,206)
        m[0x7da1]=206
        m[0x71d],m[0x71f]=page,scroll
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9d],m[0x5d9e],m[0x5d9f]=x,144,253
        m[0x5dbc],m[0x5daa],m[0x5da5]=big,tier,stale
        m[5:8]=[77,33,88]
        m[0x300:0x4a0]=bytes(416)
        m[ptr+row]=tile
        c.sp,c.p=219,32
        c.stPushWord(0x7ffe)
        c.stPush(147)
        run(0xa8f2,0xa9be)
        assert m[5:8]==[77,33,88] and m[0x5da5]==offset
        assert m[0x5dba]==tile and m[0x5dbb]==row+ptr%16
        m.map(1,238)
        m[0x145],m[0x753],m[0x781]=238,1,0
        for n,k in enumerate(saved):m[k]=19+n
        sp=c.sp
        run(0xa880,0x9ef5)
        assert m[0x75]+256*m[0x5c]==world&~15
        assert m[9]+256*m[10]==ptr and m[5]==row
        assert m[0x75b]==tier and c.a==tile
        run(c.stPopWord()+1,0xa88d)
        assert c.sp==sp and not m[0x5dba]
        assert all(m[k]==19+n for n,k in enumerate(saved))
        m.reads.clear()
        m.writes.clear()
        count+=1
    return count

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and read('postail-gate')['candidate_SHA256']==H(parent)
    impacts={}
    for tag,x,offset,column,ptr in [('prior',246,0,240,768),('right',246,11,256,976),('left',267,2,256,976)]:
        result=read('rygar-ceiling-'+tag)
        assert result['passed'] and result['candidate_SHA256']==H(fixture(parent if tag=='prior' else image))
        t=result['trace']
        assert t[-1][1:3]==[x,192]
        impacts[tag]=[r for r in t if r[0]==-1]
        assert impacts[tag]==[[-1,column,192,offset,112,ptr,112]]
        assert t[-1][5]==(192 if tag=='prior' else 196)
    stage=read('ceiling-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    lag={}
    for pose in ('standing','duck'):
        result=read('rygar-ceiling-'+pose)
        assert result['passed'] and result['candidate_SHA256']==CHILD
        lag[pose]=result['rows']['LEONARDO']['receipt']['native_lag_NMI']
    cases=columns(image)
    assert cases==2304
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),
        mapper_SHA256=PIN,columns=cases,impacts=impacts,rygar_lag=lag,
        vertical=prev.prev.physics(parent,image),scripted=prev.prev.scripted(image),
        scope='CPU stubs native reward. Mesen first coin block with relocated enemy fixture, unmodified stage clears in both brother orders and Leonardo/Rygar throws. No hardware test.')
    (QA/'coop-ceiling-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
