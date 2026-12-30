"""Root Mesen queue: compact simultaneous co-op lives screen observations."""
from unittest.mock import patch
import coop_rygar_pair as pair
from coop_expanded_gate import read

OBSERVE="""
   local card={frame=frame,mask=hardwareMask,oam={},lines={},chr=frozenCHR,palette=qm.lives.palette,
     players={r(0x6002),r(0x768),r(0x76b),r(0x75f),r(0x766),r(0x76a)},events=qm.cardEvents or {}}
   for _,s in ipairs(qm.lives.hardware_oam) do
    if s[1]<224 then table.insert(card.oam,s) end
   end
   for y=12,20 do
    local a={}
    for x=0,31 do a[#a+1]=emu.read(0x2000+y*32+x,emu.memType.nesPpuDebug) end
    table.insert(card.lines,a)
   end
   card.ready=qm.cardReady
   card.visible=coopCardSnapshot()
   local pixels=emu.getScreenBuffer()
   card.bands={}
   for y=64,151,8 do
    local bands={}
    for x=0,255,8 do
     local count=0
     for dy=0,7 do for dx=0,7 do
      if pixels[256*(y+dy)+x+dx+1]~=pixels[256*y+1] then count=count+1 end
     end end
     bands[#bands+1]=count
    end
    card.bands[#card.bands+1]=bands
   end
   qm.test={card,0,0,0,0,0,0}
"""
HOOK="""
function coopCardSnapshot()
 local function bytes(a,b)
  local v={}
  for i=a,b do v[#v+1]=r(i) end
  return v
 end
 return {chr=bytes(0x147,0x152),upper=bytes(0x73e0,0x73ee),queue=bytes(0x4ae,0x4ed),
  flags=bytes(0x774,0x775),state=bytes(0x5d9c,0x5dbc),task=r(0x73f),busy=r(0x13c)}
end
emu.addMemoryCallback(guarded(function(a)
 if not lifeArmed or qm.lives_captured then return end
 local p=emu.convertAddress(a)
 if not p or p.address//8192~=3 then return end
 qm.cardEvents=qm.cardEvents or {}
 qm.cardReady=coopCardSnapshot()
 if #qm.cardEvents>=6 then return end
 table.insert(qm.cardEvents,{frame,a,r(0x6002),r(0x768),r(0x76b),r(0x75f),r(0x766),r(0x76a),
  r(0x13c),r(0x4ae),r(0x5d9d),r(0x5d9e),r(0x5da2),r(0x5daa),r(0x5dac),r(0x5dad),r(0x5db8),r(0x145),r(0x7da1)})
end),emu.callbackType.exec,0xb440)
"""

def observe(image,lead='LEONARDO',label='card-baseline',selector=pair.route,preview=False):
    from coop_private_probe import native
    runner=native.Lives.T.B.Native
    original=runner.run
    def capture(*args,**kwargs):
        result=original(*args,**kwargs)
        if preview and result['passed']:
            print('CARDPNG',result['images'][1]['base64'],flush=True)
        return result
    def route(text):
        text=selector(text)
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        text=text[:a]+text[b:]
        marker='qm.lives_captured=true'
        assert text.count(marker)==1
        return text.replace(marker,OBSERVE+marker)+HOOK
    with patch.object(pair,'route',route),patch.object(runner,'run',capture):
        pair.native(lambda:image,lead,label)
    return read('rygar-'+label)['trace'][0]

def twin(text,original=pair.route):
    text=original(text)
    a=text.index(' for i=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    return text[:a]+text[b:]

def reserves(image,value):
    """Only for testing the P2 count with a distinct initial grant."""
    seed=bytes.fromhex('a9028d6607a9c28d6707ee6a0760')
    assert image.count(seed)==1 and image.index(seed)>16+128*8192
    return image.replace(seed,bytes([169,value])+seed[2:])

def original(image):
    """Show the initial discrepancy with a standard pair and a last-life twin."""
    from coop_rygar_pair import H
    for key,lead,p2,grant in [('card-baseline',19,137,2),('card-baseline-mario',0,137,2),
                              ('card-baseline-last',0,0,0)]:
        result=read('rygar-'+key)
        assert result['passed'] and result['candidate_SHA256']==H(image if grant else reserves(image,0))
        c=result['trace'][0]
        assert c['players']==[lead,p2,0,2,grant,3]
        assert c['ready']['task']==6 and c['visible']['task']==7
        assert c['ready']['state']==[0]*33 and c['visible']['state']==[0]*33
        assert max(s[3] for s in c['oam'])<144
        assert [(k,v) for k,v in enumerate(c['lines'][2]) if v!=36]==[(15,41),(18,3)]
