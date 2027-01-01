"""Check P1 Giant and P2 Mini from the two actual selection screens."""
from coop_guest_bounce import H,read,at,assemble,QA
import coop_guest_bounce as prev

def compose(parent):
    assert H(parent)==prev.CHILD
    p=at(90,0xb15c)
    old=bytes.fromhex('9848a50b38e92ca200c9039008e903e8e8e8e8d0f44c6bb8')
    assert parent[p:p+len(old)]==old,parent[p:p+len(old)].hex()
    # Bank 4's lives-compatible tail clear now leaves the raw OAM byte
    # offset in $0B. The retired jump table used $2C+3*(offset/4).
    # Preserve Y on the stack for B87A and pass the real X to Giant.
    new=assemble('tya\npha\nldx $0b\njmp $b86b',0xb15c)
    return parent[:p]+new.ljust(len(old),b'\xea')+parent[p+len(old):]

def build():
    return compose(prev.build())

CHILD='f53d2324f0d7ad844f41050a320e5922705c0041a8fa222c21b9c5e435271eeb'

def cursors(parent,image):
    from coop_lead_checks import machine
    from itertools import product
    cpus=[machine(data,4,147) for data in (parent,image)]
    cases=broken=0
    for pos,x,p in product(range(0,256,4),(0,37,255),(0x20,0x61,0xe7)):
        for c in cpus:
            m=c.memory
            m.map(1,132)
            m.map(2,147)
            m[0x145],m[0x7da1],m[0x730a],m[0x6002]=132,147,9,0
            m[0x200:0x300]=bytes([99])*256
            c.pc,c.sp,c.p,c.x,c.y=0xa24b,219,p,x,0
            c.stPushWord(0x7ffe)
            c.stPush(pos)
            for _ in range(1300):
                if c.pc==0xb86b:break
                c.step()
            assert c.pc==0xb86b and m.maps[1:3]==[218,196]
            assert c.sp==216 and m[0x1d9]==147 and m[11]==pos
            assert m[0x200:0x300]==[248 if n>=pos and n%4==0 else 99 for n in range(256)]
            if c is cpus[0]:broken+=int(c.x!=pos)
            else:assert c.x==pos
            m.writes.clear()
        cases+=1
    assert broken>0
    return dict(cases=cases,wrong_before=broken,wrong_after=0)

def native(image,tag):
    from coop_mini_walk import observe
    def route(text,marker):
        return text.replace(marker,marker+"""
   local top,bottom,partner=0,0,0
   for i=0x210,0x2fc,4 do
    if r(i)<240 then
     local b=r(i+1)&193
     if b==1 then top=top+1 elseif b==65 then bottom=bottom+1 elseif b==193 then partner=partner+1 end
    end
   end
   qm.motion=qm.motion or {}
   if update%10==0 then table.insert(qm.motion,{update,r(0x730a),r(0x73e0),r(0x14b),r(0x14c),top,bottom,partner,r(0x76b),r(0x771),r(15),qm.draws or 0,qm.maps or 0,qm.entry,qm.reject,qm.accept}) end
""")+"""
emu.addMemoryCallback(guarded(function()
 if r(0x145)==3 then
  qm.draws=(qm.draws or 0)+1
  local state=emu.getState()
  qm.entry={state['cpu.x'],state['cpu.a'],r(0x7da1),r(0x6c0b),r(0x6e1),r(0xd000),r(0xa197)}
 end
end),emu.callbackType.exec,0xa000)
emu.addMemoryCallback(guarded(function()
 if r(0x145)==3 then
  local s=emu.getState()
  qm.reject={s['cpu.x'],s['cpu.a'],r(0xa380),r(0xa381)}
 end
end),emu.callbackType.exec,0xa047)
emu.addMemoryCallback(guarded(function()
 if r(0x145)==3 then qm.accept=(qm.accept or 0)+1 end
end),emu.callbackType.exec,0xa049)
emu.addMemoryCallback(guarded(function(a,v)
 if v==3 then qm.maps=(qm.maps or 0)+1 end
end),emu.callbackType.write,0x5116)
"""
    observe(image,'MINI MARIO','giantlead-'+tag,mirror=False,lead='MEGA GIANT MARIO',transform=route,expected_pages=[968])
    print(read('giantlead-'+tag)['checks']['motion'][::4])

def qualify():
    from coop_edn8_pair import PIN
    import json
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('bounce-gate')['candidate_SHA256']
    results={}
    for tag in ('before','after','double','p2','reverse'):
        result=read('giantlead-'+tag)
        assert result['candidate_SHA256']==(H(parent) if tag=='before' else CHILD)
        q=result['checks']
        assert q['cookie']==165 and q['readback']==6144
        rows=q['motion']
        assert len(rows)>=12
        if tag in ('before','after'):
            assert result['name']=='MINI MARIO' and q['pages']=={'968':True}
            assert all(r[1]==9 and r[7:11]==[1,27,1,8] for r in rows)
            if tag=='before':
                assert all(r[5:7]==[0,0] and r[13][0]==0 for r in rows)
            else:
                assert all(r[13][0]>=16 and min(r[5:7])>12 for r in rows)
                assert {(168,170),(188,190)}<={tuple(r[3:5]) for r in rows}
        else:
            assert result['name']=='MEGA GIANT MARIO'
            assert all(min(r[2:4])>0 and r[6] in (3,4) for r in rows)
            if tag=='double':assert all(r[1]>0 for r in rows)
        results[tag]=len(rows)
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),
        mapper_SHA256=PIN,tail=cursors(parent,image),samples=results,
        scope='Mesen opening OAM and CHR checks for Giant/Mini before and after, Mini/Giant, Giant/Giant and Mario/Giant after. CPU tail dispatch through B86B for every aligned offset. No hardware test.')
    (QA/'coop-giantlead-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
