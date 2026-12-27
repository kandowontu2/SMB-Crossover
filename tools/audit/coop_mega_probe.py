"""Controller-only proof for P2 Mega Man, independent of P1 identity."""
from pathlib import Path
import json

def route(text,row,mode):
    text=text.replace('if a==0x5120 then qm.bank0=v','if a==0x5130 then qm.upper=v&3 elseif a==0x5121 then qm.shared=(qm.upper or 0)*256+v elseif a==0x5120 then qm.bank0=v').replace('write,0x5120,0x5127)','write,0x5120,0x5130)')
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==1 and r(0x6002)==1,'P2 Mega Man')
"""+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,right=p==1')
    if mode in ('samus','bill','lance'):
        text=text.replace(' qm.pair_selection=',""" pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==2 and r(0x6002)==2,'P2 Samus')
 qm.pair_selection=""")
    if mode in ('bill','lance'):
        text=text.replace(' qm.pair_selection=',""" pairPad=1
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x7309)==3 and r(0x6002)==3,'P2 Contra')
 for n=1,SWITCHES do
  pairPad=32
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
  assert(r(0x6c05)==n%2,'Contra alternate')
 end
 qm.pair_selection=""".replace('SWITCHES','1' if mode=='lance' else '2'))
    if mode=='contra':
        text=text.replace('#audio.frames<=192','#audio.frames<=400')
        a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 assert(r(0x7309)==3,'P1 input during P2 selection')
 qm.leadVariant=r(0x6c05)
 pairPad=32
 for j=1,4 do coroutine.yield() end
 pairPad=0
 for j=1,15 do coroutine.yield() end
 assert(r(0x6c05)==1-qm.leadVariant,'Alternate did not change')
"""+text[b:]
        text=text.replace("  qm.phaseNow=", """  if n>=30 then
   assert(r(0x6c05)==qm.leadVariant and r(0x72da)==3,'P1 identity or music changed')
  end
  qm.phaseNow=""")
    if mode=='proto':
        text=text.replace(' qm.pair_selection=',""" pairPad=32
 for n=1,4 do coroutine.yield() end
 pairPad=0
 for n=1,15 do coroutine.yield() end
 assert(r(0x73dd)==1,'P2 Proto Man')
 qm.pair_selection=""")
        text+="""
local upper=0
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then upper=v&3 end
 if a==0x5127 and qm.stage_Main_costs and #qm.stage_Main_costs>20 then
  local page=upper*256+v
  assert(page>=256 and page<=265,'Proto Man CHR '..page)
  qm.pages=qm.pages or {}
  qm.pages[tostring(page)]=true
 end
end),emu.callbackType.write,0x5127,0x5130)
"""
    elif mode not in ('samus','bill','lance','contra'):
        text+="""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.stage_Main_costs or emu.convertAddress(a).address//8192~=119 then return end
 if r(9)+r(10)*256~=a then return end
 qm.poseHeaders=qm.poseHeaders or {}
 local key=tostring((a-0xa980)//32)
 qm.poseHeaders[key]={v,r(a+1)}
end),emu.callbackType.read,0xa980,0xab3f)
"""
    text=text.replace('right=n>=70','b=n==35 or n==43 or (n>=92 and n<97),right=n>=70')
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    return text[:a]+"""
  if n>=30 and n<=150 then
   local count=0
   local pellets=0
   for i=0x210,0x2fc,4 do
    if r(i)<240 and r(i+1)&0xc1==193 then count=count+1 end
    if r(i)==r(0x5db0) and r(i+1)==0x58 and r(i+2)==3 and (r(i+3)==r(0x5dae) or r(i+3)==r(0x5daf)) then pellets=pellets+1 end
   end
   if n==50 then assert(pellets==2,'missing Buster graphics') end
   if pellets>0 then
    local data=''
    for j=0x180,0x19f do data=data..string.format('%02x',emu.read(qm.shared*1024+j,emu.memType.nesChrRom)) end
    assert(data=='0000000000000000000000000000182400000000000000002418000000000000','Unexpected shot pixels '..data)
    qm.ringChecks=(qm.ringChecks or 0)+1
   end
   qm.poses=qm.poses or {}
   qm.poses[tostring(n)]={r(0x14e),qm.bank7,count,r(0x5dac),r(0x5dad),r(0x5db0),r(0x5db1),r(0x5d9e),r(0x6002),r(0x768)}
  end
"""+text[b:]

def check(result,requested,receipt):
    mode=requested
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        if requested=='contra':
            assert q['leadVariant']==int(name=='LANCE BEAN')
            mode='bill' if q['leadVariant'] else 'lance'
        poses=q['poses']
        print(name,poses['30'],poses['50'],poses['90'],poses['130'])
        for row in poses.values():
            assert row[8:]==[3 if requested=='contra' else 0 if name=='MARIO' else 8,{'proto':129,'samus':3,'bill':131,'lance':133}.get(mode,1)],row
            assert row[2]>0,row
        if mode in ('bill','lance'):
            stand,jump=(([34,27,10],[37,30,5]) if mode=='bill' else ([117,81,12],[124,86,6]))
            assert poses['30'][:3]==stand and poses['90'][:3]==jump
        elif mode=='samus':
            assert poses['30'][:3]==[154,101,11] and poses['90'][:3]==[159,106,10]
        elif mode=='proto':
            assert {'256','260','264','265'}<=set(q['pages']),q['pages']
            assert poses['30'][2]==9 and poses['90'][2]==8
        else:
            from coop_second_guest import records
            data=records()
            base=7 if mode=='helmet' else 0
            for pose in (0,4,5,6):
                index=base+pose
                assert q['poseHeaders'][str(index)]==list(data[index*32:index*32+2]),q['poseHeaders']
            for frame,pose in [('30',0),('90',4)]:
                offset=(base+pose)*32
                assert poses[frame][::2][:2]==list(data[offset:offset+2])
        assert poses['50'][3:5]==[4,4]
        assert poses['50'][5:7]==poses['60'][5:7]
        assert poses['90'][7]<poses['30'][7]
    result['scope']='Private opening only. Controller two chooses Mega Man, runs, jumps, fires two level shots, P1 Mario/Luigi retained. No palette or full moveset certification.'
    result['mega_checks_passed']=True
    if mode=='proto':result['scope']=result['scope'].replace('Mega Man','Proto Man')
    if mode=='samus':result['scope']=result['scope'].replace('Mega Man','Samus')
    if mode in ('bill','lance'):result['scope']=result['scope'].replace('Mega Man',mode.title())
    if mode=='helmet':result['scope']+=' Helmet form seeded at spawn.'
    if requested=='contra':result['scope']='Bill and Lance in both orders, P1 identity and music owner, P2 jump and two shots. Opening only.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(mega=True)
