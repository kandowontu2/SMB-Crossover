"""Private co-op storage checks, including unmodified one-player launches."""
from pathlib import Path
from unittest.mock import patch
import json
import coop_mario_kernel as K
import coop_pair_menu as M
import restore_dk_cursor as C
import qualify_deferred_music_native_1226 as N
import qualify_deferred_observed_native_1226 as O

def alias_guard(*events):
    """Catch calls through E to A-window code, including during lives loading."""
    census = """
 if bank==125 and a>=0xeb68 and a<0xec0b then
  local key=string.format('%04x',a)
  lazy.alias125[key]=(lazy.alias125[key] or 0)+1
  return
 end
""" if 'read' in events else ''
    return """
local function guardCoop(a)
 local p=emu.convertAddress(a)
 if not p or p.memType~=emu.memType.nesPrgRom then return end
 local bank=p.address//8192
 if bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120 and bank~=125 then return end
"""+census+"""
 if bank==125 and a>=0xeb68 and a<0xec0b then return end
 if bank==110 and ((a>=0xeb68 and a<0xeb84) or a>=0xebcc) then return end
 if a>=0xebcc and a<0xec0b then return end
 error(string.format('Co-op alias %d/$%04x',bank,a))
end
"""+''.join(f'emu.addMemoryCallback(guarded(guardCoop),emu.callbackType.{event},0xe880,0xed09)\n' for event in events)

def run():
    base=N.Lives.T.B.ROM.read_bytes()
    assert N.H(base) in (C.PARENT,C.FIXED)
    kernel=K.probe(base)
    original_pair=M.compose(kernel,expanded=False)
    ground=M.compose(kernel)
    from coop_kirby_flight import install as fly
    trial=bytearray(ground)
    flight=fly(trial)
    trial=bytes(trial)
    # E125 playback starts within the protected EB68..EC0B span.
    from coop_nmi import install
    protected=bytearray(base)
    protected[16+126*8192+0x41a:16+126*8192+0x447]=K.assemble(K.DISPATCH,0x841a).ljust(45,b'\xea')
    nmi_spans=install(protected)
    from coop_ff import mount_partner
    ff_span=mount_partner(protected)
    from coop_turtles import mount
    turtle_span=mount(protected)
    start=16+125*8192
    assert original_pair[start:start+8192]==protected[start:start+8192]
    from coop_partner_extension import install as extend
    paired=bytearray(original_pair)
    extension=extend(paired)
    assert paired==ground
    for layer in (extension['shared'],extension['kirby'],extension,flight):
        for record in layer['journal']:
            pos=record['offset']
            if (pos-16)//8192!=125:continue
            data=bytes.fromhex(record['after'])
            assert protected[pos:pos+len(data)]==bytes.fromhex(record['before'])
            assert (start+0x880<=pos and pos+len(data)<=start+0xb68 or
                    start+0xc0b<=pos and pos+len(data)<=start+0xd0a)
            protected[pos:pos+len(data)]=data
    assert trial[start:start+8192]==protected[start:start+8192]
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
    ranges=[(120,0x880,320),(119,0x880,256+len(K.records(trial))),(110,0x880,len(K.assemble(K.SHOTS,0xa880))),(43,0x880,len(K.assemble(K.SOURCE,0xa880))),
            (109,0x880,len(K.assemble(M.MENU,0xa880))),
            (109,0x970,len(K.assemble(K.DRAW,0xa970))),(126,0x41a,45),(66,0x10c0,20)]
    from coop_smb2 import reader
    ranges.extend([turtle_span,ff_span,(120,0xa9a,len(K.assemble(M.DISPATCH,0xaa9a))+len(reader(trial)))])
    from coop_second_guest import guest_extensions
    for bank in (119,120):
        ranges.extend((bank,i,len(data)) for i,data in guest_extensions(trial,bank))
    ranges.append((109,0xb3f,len(K.assemble(M.COMMIT,0xab3f))))
    from coop_native_pose import extension
    ranges.extend((109,i,len(data)) for i,data in extension(trial))
    ranges=[s for s in ranges if s[0] not in (43,110)]
    ranges.extend((110,a,b-a) for a,b in ((0x880,0xb68),(0xb84,0x880+len(K.assemble(K.SHOTS,0xa880)))))
    ranges.extend((43,a,b-a) for a,b in ((0x880,0xbcc),(0xc0b,0xd0a)))
    for bank in (43,109,110,119,120):
        at=16+bank*8192
        for a,b in ((0xbcc,0xd0a if bank==110 else 0xc0b),(0xd0a,0xe37)):
            assert trial[at+a:at+b]==base[at+a:at+b]
    ranges.append((14,0x42e,44))
    ranges.extend([(30,0x1dbb,3),(30,0x1e2b,28)])
    ranges.extend([(66,0xdae,1),(66,0xdcf,18)])
    from coop_camera import install as camera
    from coop_ice import mount as ice
    ranges.extend(ice(bytearray(base)))
    from coop_land import mount as land
    ranges.extend(land(bytearray(base)))
    ranges.extend(camera(bytearray(base)))
    ranges.extend(nmi_spans)
    for bank,start,size in ranges:
        at=16+bank*8192+start
        changed.difference_update(range(at,at+size))
    assert not changed, sorted(changed)[:12]
    single,report=regress(base,trial)
    from coop_contact_checks import check_native_poses
    from coop_pose_checks import check as check_shared
    shared=check_shared(original_pair,expanded=True)
    assert shared['candidate_SHA256']==N.H(ground)==flight['parent_SHA256']
    result=dict(reference_pose_checks=check_native_poses(original_pair),shared_pose_checks=shared,candidate=N.H(trial),parent=N.H(base),spans=ranges,roll_window_bytes=len(roll),
        DragonPowerBank86=N.H(trial[offset:offset+8192]),single=list(single['rows']),
        scope='Private alias investigation. No installation or exhaustive DMC safety claim.')
    Path('docs/qa/coop-alias-scope.json').write_text(json.dumps(result,indent=2)+'\n')

def regress(base,trial,prefix='coop-'):
    single=N.verify_game(trial,names=('GOKU','SAMUS ARAN','MARIO','LUIGI','ROLL',
        'MEGA GIANT MARIO','MADELINE','MR GIMMICK','DONKEY KONG','DONKEY KONG JR','SUNNY','ZELDA II LINK','POPO','NANA'),
        roster_source=C.source_parent(base),receipt_name=prefix+'solo-native.json')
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
lazy.alias125={}
emu.addMemoryCallback(guarded(function(a,v)
 local k=tostring(v&127)
 lazy.tags[k]=(lazy.tags[k] or 0)+1
end),emu.callbackType.write,0x5117)
"""+alias_guard('exec','read')
    cases=[dict(route="Down from initial row through first wrap",kind=0,cue=0)]
    with patch.object(O,'controller',observer):
        report=O.verify(trial,cases,receipt_name=prefix+'alias-sound.json')
    assert report["receipt"]["deferred_music"]["wrap"]==len(report["receipt"]["deferred_music"]["loads"])
    assert report['receipt']['deferred_music']['alias125']['eb84']>0
    print(report['receipt']['deferred_music']['tags'])
    return single,report

if __name__=='__main__':run()
