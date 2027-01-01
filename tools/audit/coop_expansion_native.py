"""Real controller opening and RAM12 readback on the expanded private image."""
from coop_expansion import PAGES


def route(text,lead,partner,meta,stage=False):
    same=lead['name']==partner['name']
    quick=meta.get('quick') and lead['name']=='QUICK MAN'
    raw=42 if lead['name']=='GETSU FUMA' else lead['raw']
    owner=255 if lead['slot']==0 or lead['name']=='SMB1 BOWSER' else raw
    owner={'ROGUE DAWN':130,'MINI MARIO':41}.get(lead['name'],owner)
    text=text.replace("r(0x7309)==0,'P1 input",f"r(0x7309)=={lead['slot']},'P1 input")
    slot=partner['slot']
    keys=[] if same else [4]*(slot//8)+[1]*(slot%8)+[32]*partner['cycle']
    if not same and lead['name']!='MARIO':
        dy=slot//8-lead['slot']//8
        dx=slot%8-lead['slot']%8
        if not (dx or dy):
            assert slot==0
            from coop_full_selector import MARIO_ORDER
            keys=[32]*((partner['cycle']-lead['cycle'])%len(MARIO_ORDER))
        else:
            keys=[4 if dy>0 else 8]*abs(dy)+[1 if dx>0 else 2]*abs(dx)+[32]*partner['cycle']
    index=meta['names'].index(partner['name'])
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 for _,key in ipairs({KEYS}) do
  pairPad=key
  for n=1,4 do coroutine.yield() end
  pairPad=0
  for n=1,16 do coroutine.yield() end
 end
 assert(r(0x7309)==SLOT and r(0x6002)==RAW and r(0x766)==2,
  'Wrong P2 cursor '..r(0x7309)..'/'..r(0x6002)..'/'..r(0x766))
""".replace('KEYS',','.join(map(str,keys))).replace('SLOT',str(slot)).replace('RAW',str(partner['raw']))+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,right=p==1,down=p==4')
    if 2 in keys or 8 in keys:
        text=text.replace('right=p==1,down=p==4','right=p==1,down=p==4,left=p==2,up=p==8')
    text=text.replace('frame<=2000','frame<=4000').replace('#audio.frames<=192','#audio.frames<=700')
    a=text.index('  if n>=30 then assert(qm.bank7')
    b=text.index('  qm.phaseNow=',a)
    text=text[:a]+text[b:]
    marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
    assert marker in text
    text=text.replace(marker,marker+"""
 local update=#qm.stage_Main_costs
 if update>=30 then
  assert(r(0x767)==194 and r(0x768)==35 and r(0x76b)==INDEX,'Partner ID '..r(0x768)..'/'..r(0x76b))
  assert(r(0x6002)==LEAD and r(0x72da)==OWNER,'Lead changed '..r(0x6002)..'/'..r(0x72da))
  if r(0x13c)==0 then
   local count=0
   for j=0x210,0x2fc,4 do
    if r(j)<240 and r(j+1)&193==193 then count=count+1 end
   end
   assert(count>0,'Missing P2 sprites '..update)
   qm.bodyChecks=(qm.bodyChecks or 0)+1
   qm.pages=qm.pages or {}
   qm.pages[tostring(r(0x14e)+256*(r(0x73e7)&3))]=true
  end
  if update==30 then qm.origin={r(0x5d9d),r(0x5d9e)} end
  if update==90 then qm.jump={r(0x5d9d),r(0x5d9e)} end
  if update==180 then qm.landing={r(0x5d9d),r(0x5d9e)} end
 end
""".replace('INDEX',str(index)).replace('LEAD',str(raw)).replace('OWNER',str(owner)))
    if stage:
        text=traverse(text,index)
    elif same and 'ships' in meta and raw!=18:
        # When P1 moves the camera, screen X can decrease as P2 walks
        # right. Record the matching scroll position on the same tick.
        text=text.replace('  if update==30 then qm.origin=',"""
  if update==30 or update==90 or update==180 then
   qm.camera=qm.camera or {}
   qm.camera[tostring(update)]=r(0x71f)+256*r(0x71d)
  end
  if update==30 then qm.origin=""")
    if partner['name'] in meta.get('ships',()):
        from coop_fleet import native_route
        text=native_route(text,stage)
        if raw==18:
            # After the movement wrapper restores P1's vehicle state,
            # P2 positions and projectiles are parked in the other record.
            start=text.index(' local update=#qm.stage_Main_costs')
            stop=text.index('if update==180 then qm.landing=',start)
            stop=text.index(' end',stop)
            part=text[start:stop].replace('r(0x5d','r(0x6d')
            # The leader auto-scrolls. Compare P2's world X and verify
            # all 33 exchanged player bytes before and after each update.
            part=part.replace('r(0x6d9d)', 'r(0x6d9d)+r(0x71f)+256*r(0x71d)')
            from coop_fleet import verify_exchange
            text=verify_exchange(text[:start]+part+text[stop:])
    elif raw==18 and not stage:
        # P1 parks every partner here, including non-flying partners.
        text=text.replace('r(0x5d9d),r(0x5d9e)','r(0x6d9d),r(0x6d9e)')
    if quick:
        from coop_quick_isolation import observe
        text=observe(text,same)
    return text+"""
emu.addMemoryCallback(guarded(function(a,v)
 if r(0x7da1)==12 then qm.cookie=v end
end),emu.callbackType.write,0xdff3)
emu.addMemoryCallback(guarded(function(a)
 if r(0x145)~=12 or qm.readback then return end
 local pages={PAGES}
 for j=0,6143 do
  local expected=emu.read(pages[1+j//1024]*1024+j%1024,emu.memType.nesChrRom)
  assert(r(0xa000+j)==expected,'RAM12 byte '..j)
 end
 qm.readback=6144
end),emu.callbackType.exec,ENTRY)
""".replace('PAGES',','.join(map(str,PAGES))).replace('ENTRY',str(meta['menu']))


def verify(data,name,meta,lead='MARIO',stage=False):
    assert data['passed'] and data['candidate_SHA256']==meta['candidate_SHA256']
    qm=data['rows'][lead]['receipt']['qm']
    assert qm['readback']==6144 and qm['cookie']==165 and qm['bodyChecks']>15
    if stage:
        assert qm['pole']<qm['arrived']<=qm['finished']-32 and qm['reentry']==[0,35,0]
        assert qm['reentryVariant']==meta['names'].index(name) and qm['reentryWrites']>=4
        assert qm['route'][-1][5:10]==[8,1,194,35,194]
        assert set(map(int,qm['returnPages']))<=set(meta['pages'][name])
        assert qm['shots']>0
        print(name,qm['pole'],qm['arrived'],qm['reentryWrites'],qm['shots'])
        return qm
    if name in meta.get('ships',()):
        if qm.get('shipPartner'):
            rows=qm['motion']
            assert len(rows)==78 and qm['hover'][1]==qm['jump'][1]
            assert any(r[2]&15==9 for r in rows) and any(r[-1] or r[-2] for r in rows)
            for a,b in zip(rows,rows[1:]):
                mask=b[2]&15
                assert mask in (0,1,8,9)
                step=181 if mask==9 and name!='VIC VIPER' else 256
                assert (b[5]+b[12]-a[5]-a[12])*256+b[10]-a[10]==(step if mask&1 else 0)
                assert (a[6]-b[6])*256+a[11]-b[11]==(step if mask&8 else 0)
        elif qm.get('shipFractions'):
            rows=qm['motion']
            assert len(rows)==78 and qm['hover'][1]==qm['jump'][1]
            assert {r[2]&15 for r in rows}>={5,6,9,10}
            assert all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in rows)
            assert any(r[-1] or r[-2] for r in rows)
        elif qm.get('shipMotion'):
            # Matched inputs: compare displacement to the number of
            # actual sampled Up commands, including diagonal movement.
            step=sum(bool(r[2]&8) for r in qm['motion'])
            assert 30<=step<=36 and qm['origin'][1]-qm['hover'][1]==step
            assert qm['hover'][1]==qm['jump'][1]
            assert sum(bool(r[12]&128) for r in qm['motion'])>=1
        else:
            assert qm['hover'][1]==qm['jump'][1] and qm['origin'][1]-qm['hover'][1]>=55,qm['hover']
            assert qm['autofire']>5
        if lead==name:
            assert qm['exchanges']>=120 and qm['jointFire']>0
    assert moved_right(qm) and qm['jump'][1]<qm['origin'][1],(name,qm['origin'],qm['jump'],qm.get('camera'))
    assert qm['landing'][1]==qm['origin'][1]
    assert set(map(int,qm['pages']))<=set(meta['pages'][name]),(name,qm['pages'],meta['pages'][name])
    qm['candidate']=meta['candidate_SHA256']
    qm['emulator']=data['rows'][lead]['emulator_SHA256']
    qm['script']=data['rows'][lead]['script_SHA256']
    print(name,qm['readback'],qm['bodyChecks'],qm['pages'],qm['jump'])
    return qm


def moved_right(qm):
    # Old checks with only screen positions give a conservative lower
    # bound because the opening in 1-1 cannot scroll to the left.
    shift=0
    if 'camera' in qm:
        x0,x1,x2=(qm['camera'][str(t)] for t in (30,90,180))
        assert 0<=x0<=x1<=x2<256
        shift=x1-x0
    return qm['jump'][0]+shift>qm['origin'][0]


def batch(mirror=False,limit=55,*,fleet=False):
    """One emulator queue and a single resumable audit for the partner group."""
    import json
    from pathlib import Path
    from coop_private_probe import run
    from coop_multibody import registry
    from coop_expansion import compose
    from coop_kirby_flight import install
    from roster_madeline_1226 import roster
    import coop_alias_checks as a
    parent=a.N.Lives.T.B.ROM.read_bytes()
    flight=bytearray(a.M.compose(a.K.probe(parent)))
    install(flight)
    base,meta=compose(bytes(flight),roster(a.C.source_parent(parent)),full=True)
    if fleet:
        from coop_fleet import apply
        ship,meta=apply(base,meta)
    if fleet=='quick':
        from coop_quick_isolation import apply as revise
        _,meta=revise(ship,meta)
    prefix='quick-' if fleet=='quick' else 'fleet-' if fleet else 'expanded-'
    suffix='doubles' if mirror else ('partners' if fleet else 'openings')
    path=Path('docs/qa/coop-'+prefix+suffix+'.json')
    result=json.loads(path.read_text()) if path.exists() else {}
    if result.get('candidate_SHA256')!=meta['candidate_SHA256']:
        result=dict(candidate_SHA256=meta['candidate_SHA256'],matching=mirror,
            scope='Real menu through early 1-1. Checks RAM12, controller identity, P1 music owner, P2 body CHR, movement, jump, landing. No stage-clear or ability-parity claim.',
            rows={},failures={})
    names=registry(True)
    count=0
    for name in names:
        if name in result['rows']:continue
        try:
            qm=run(expansion=name,mirror=mirror,fleet=fleet)
            assert qm['candidate']==meta['candidate_SHA256']
            result['rows'][name]={key:qm[key] for key in ('script','emulator','readback','cookie','pages','origin','jump','landing','bodyChecks','turns')}
            if 'camera' in qm:result['rows'][name]['camera']=qm['camera']
            if fleet and name in meta['ships']:
                for key in ('hover','autofire','exchanges','jointFire'):
                    if key in qm:result['rows'][name][key]=qm[key]
            if 'actionReads' in qm:result['rows'][name]['actionReads']=qm['actionReads']
            result['failures'].pop(name,None)
        except Exception as err:
            import traceback
            reason=traceback.format_exc()[-510:]
            result['failures'][name]=reason
            print('FAIL',name,reason,flush=True)
        result['passed']=set(result['rows'])==set(names) and not result['failures']
        path.write_text(json.dumps(result,indent=1)+'\n')
        count+=1
        if count>=limit or len(result['failures'])>=4:break
    print(path,len(result['rows']),list(result['failures']),flush=True)
    return result['passed']


def traverse(text,index):
    from coop_stage import route as stage_route
    text=text.replace('frame<=4000','frame<=2000').replace('#audio.frames<=700','#audio.frames<=192')
    text=stage_route(text,False,'expanded')
    # An absent partner has no sprites during a wipe, death or scripted entry.
    text=text.replace('if update>=30 then','if update>=30 and r(15)==8 and r(0x5d9c)==194 and r(0x5d9e)<224 and r(0x5da8)==0 then')
    text=text.replace('if update==30 then qm.origin=', '''if r(0x5dac)~=0 or r(0x5dad)~=0 then qm.shots=(qm.shots or 0)+1 end
  if update==30 then qm.origin=''')
    a=text.index(' local page=qm.upper*256+v')
    b=text.index(' qm.reentryVariant=',a)
    return text[:a]+"""
 local page=(r(0x73e7)&3)*256+v
 assert(r(0x768)==35 and r(0x76b)==INDEX,'Lost extended partner')
 qm.returnPages=qm.returnPages or {}
 qm.returnPages[tostring(page)]=true
""".replace('INDEX',str(index))+text[b:]


def check_doubles(data,info):
    """Check the aggregate with the catalog and digest from the tested image."""
    assert data['passed'] and not data['failures'] and data['matching']
    assert data['candidate_SHA256']==info['candidate_SHA256']
    assert len(data['rows'])==55 and set(data['rows'])==set(info['names'])
    versions=set()
    for name,v in data['rows'].items():
        assert v['cookie']==165 and v['readback']==6144 and v['bodyChecks']>=16
        assert v['pages'] and set(map(int,v['pages']))<=set(info['pages'][name])
        assert len(v['turns'])==2
        for i,line in enumerate(v['turns'],1):
            assert line[4:6]=='P'+str(i) and line[6:25].strip()==name and line[25:29]=='OK  ',(name,line)
        assert moved_right(v) and v['origin'][1]==v['landing'][1]>v['jump'][1]
        assert len(bytes.fromhex(v['script']))==len(bytes.fromhex(v['emulator']))==32
        versions.add(v['emulator'])
        if name in info['ships']:
            assert v['exchanges']>=120 and v['jointFire']>0
            assert v['hover']==v['jump'] and v['autofire']>5
    assert len(versions)==1
    return dict(verified=len(data['rows']),emulator=versions.pop(),
                body_checks=sum(v['bodyChecks'] for v in data['rows'].values()))
