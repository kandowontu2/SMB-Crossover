"""Private co-op storage checks, including unmodified one-player launches."""
from pathlib import Path
from unittest.mock import patch
import json
import coop_mario_kernel as K
import coop_pair_menu as M
import compose_deferred_music_1226 as C
import qualify_deferred_music_native_1226 as N
import qualify_deferred_observed_native_1226 as O

def run():
    base=N.Lives.T.B.ROM.read_bytes()
    assert N.H(base)=='0293b56c55700e0ae3627921847c9475acbc3deae64cdbdc04ea0e28336dbb39'
    trial=M.compose(K.probe(base))
    offset=16+86*8192
    assert trial[offset:offset+8192]==base[offset:offset+8192]
    assert len(trial)==len(base)
    changed={i for i,(a,b) in enumerate(zip(base,trial)) if a!=b}
    remapped=bytearray(base)
    roll=M.roll_windows(remapped)
    fourth=M.fourth_windows(remapped)
    from coop_giant import compose as giant
    fourth.update(giant(remapped))
    assert all(trial[i]==remapped[i] for i in fourth)
    changed.difference_update(fourth)
    assert all(trial[i]==remapped[i] for i in roll)
    changed.difference_update(roll)
    ranges=[(120,0x880,320+len(K.proto_records())),(119,0x880,256+len(K.records())),(110,0x880,len(K.assemble(K.SHOTS,0xa880))),(43,0x880,len(K.assemble(K.SOURCE,0xa880))),
            (109,0x880,len(K.assemble(M.MENU,0xa880))),
            (109,0x970,len(K.assemble(K.DRAW,0xa970))),(126,0x41a,45),(66,0x10c0,20)]
    ranges.append((120,0xa9c,len(K.assemble(M.STATUS,0xaa9c))))
    from coop_second_guest import contra_records
    ranges.append((120,0xb50,0xdc8-0xb50))
    ranges.append((120,0xdd4,0xba0+len(contra_records())-0xdd4))
    ranges.append((109,0xb42,len(K.assemble(M.COMMIT,0xab42))))
    from coop_native_pose import extension
    ranges.extend((109,i,len(data)) for i,data in extension(trial))
    ranges=[s for s in ranges if s[0]!=43]
    ranges.extend((43,a,b-a) for a,b in ((0x880,0xbcc),(0xc0b,0xd0a)))
    for bank in (43,109):
        at=16+bank*8192
        for a,b in ((0xbcc,0xc0b),(0xd0a,0xe36)):
            assert trial[at+a:at+b]==base[at+a:at+b]
    from coop_second_guest import POINTER,samus_records
    from coop_second_guest import link_extension,PARTNER_POINTER
    ranges.append((119,0xb42,0x150+len(link_extension(K.assemble(PARTNER_POINTER,0xac92)))))
    ranges.append((14,0x42e,44))
    ranges.extend([(66,0xdae,1),(66,0xdcf,18)])
    for bank,start,size in ranges:
        at=16+bank*8192+start
        changed.difference_update(range(at,at+size))
    assert not changed
    single=N.verify_game(trial,names=('GOKU','SAMUS ARAN','MARIO','LUIGI','ROLL',
        'MEGA GIANT MARIO','MADELINE','MR GIMMICK','DONKEY KONG','DONKEY KONG JR','SUNNY','ZELDA II LINK'),
        roster_source=C.source_parent(base),receipt_name='coop-solo-native.json')
    original=O.controller
    def observer(*a,**kw):
        text=original(*a,**kw)
        start=text.index(' for _,case in ipairs(')
        end=text.index('  if rd(0x73ca)',start)
        text=text[:start]+"""
 local seen={}
 for index=1,77 do
  if index>1 then press('down') end
  local hero=rd(0x73c9)
  if seen[hero] then
   assert(hero==lazy.loads[1].hero and index>65,'Unexpected early wrap')
   lazy.wrap=index-1
   break
  end
  seen[hero]=true
  local case={hero=hero,kind=0,cue=0}
"""+text[end:]
        return text+"""
lazy.tags={}
emu.addMemoryCallback(guarded(function(a,v)
 local k=tostring(v&127)
 lazy.tags[k]=(lazy.tags[k] or 0)+1
end),emu.callbackType.write,0x5117)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom then
  local bank=p.address//8192
  assert(bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120,'Audio execution entered co-op alias')
 end
end),emu.callbackType.exec,0xe880,0xeb41)
local function guardSamus(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom then
  assert(p.address//8192~=119,'Audio entered P2 Samus records '..a)
 end
end
emu.addMemoryCallback(guarded(guardSamus),emu.callbackType.exec,0xeb42,0xedc7)
emu.addMemoryCallback(guarded(guardSamus),emu.callbackType.read,0xeb42,0xedc7)
local function guardContra(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom then
  local bank=p.address//8192
  assert((bank~=120 or a>=0xedc8 and a<0xedd4) and (bank~=109 and bank~=43 or a>=0xed0a or a>=0xebcc and a<0xec0b) and (bank~=110 or a>=0xebd0),'Audio entered co-op extension '..bank..'/'..a)
 end
end
emu.addMemoryCallback(guarded(guardContra),emu.callbackType.exec,0xeb42,0xee33)
emu.addMemoryCallback(guarded(guardContra),emu.callbackType.read,0xeb42,0xee33)
"""
    cases=[dict(route="Down from initial row through first wrap",kind=0,cue=0)]
    with patch.object(O,'controller',observer):
        report=O.verify(trial,cases,receipt_name='coop-alias-sound.json')
    assert report["receipt"]["deferred_music"]["wrap"]==len(report["receipt"]["deferred_music"]["loads"])
    print(report['receipt']['deferred_music']['tags'])
    result=dict(candidate=N.H(trial),parent=N.H(base),spans=ranges,roll_window_bytes=len(roll),
        DragonPowerBank86=N.H(trial[offset:offset+8192]),single=list(single['rows']),
        scope='Private alias investigation. No installation or exhaustive DMC safety claim.')
    Path('docs/qa/coop-alias-scope.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
