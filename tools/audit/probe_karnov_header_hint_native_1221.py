"""Root-only passive Karnov parent/child control; one aggregate, no ROM output.

Run only after the exact EB parent is delivered. Existing menu/lives captures
remain unchanged; one final endFrame stage capture is added in memory.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,io,json
import prepare_karnov_header_hint_1221 as Source

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
PARENT='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
CHILD='e55aeec94f3626f87a65fa40a9eee53f781e0a7a5e24abd719ccedda1032dfec'
SOURCE_SHA256='ecc7cd253e2c96e7977b8607dbb86a48b1bcf40c3316f8f78187e6cd3d08db57'
CENSUS_SOURCE_SHA256='e6ad734b762ba748ea8c4336b6a0b45b30685de38b09794f558a62a9f283cde5'
RECTANGLES=((80,16,136,24),(128,8,184,16))
HINT=[28,14,21,14,12,29,36]
QUALIFICATION='karnov-header-hint-nightly-qualification-1221.json'


def controller(image,row):
    import probe_jay_stage_control_1215 as Extended
    text=Extended.controller(image,row,transition=True,settled=True,foot=True)
    tail="  finish(true,'Control through24 physical stage frames and16 Main completions; intentional timer hold separate');return"
    assert text.count(tail)==1
    position=text.index(tail)
    event=text.rfind('emu.addEventCallback(guarded(function()',0,position)
    frame=text.index(" frame=frame+1;assert(frame<=2000,'Physical bound')")
    assert 0<=event<frame<position and 'emu.eventType.endFrame' in text[position:]
    snapshot='''  qm.karnov_hint={callback='endFrame',frame=frame,PPU_scanline=emu.getState()['ppu.scanline'],
   cookie_RAM2={},cookie_RAM3={},hint_2030={},old_hint_204A={},packet_RAM2={}}
  local k=qm.karnov_hint
  for i=0,15 do
   k.cookie_RAM2[#k.cookie_RAM2+1]=emu.read(2*8192+0x1fe0+i,emu.memType.nesWorkRam)
   k.cookie_RAM3[#k.cookie_RAM3+1]=emu.read(3*8192+0x1fe0+i,emu.memType.nesWorkRam)
  end
  for i=0,6 do
   k.hint_2030[#k.hint_2030+1]=emu.read(0x2030+i,emu.memType.nesPpuDebug)
   k.old_hint_204A[#k.old_hint_204A+1]=emu.read(0x204a+i,emu.memType.nesPpuDebug)
  end
  for i=0,35 do k.packet_RAM2[#k.packet_RAM2+1]=emu.read(2*8192+0xd55+i,emu.memType.nesWorkRam)end
  print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
'''
    text=text.replace(tail,snapshot+tail,1)
    assert text.count("print('SMB_NATIVE_IMAGE '")==3
    return text


def glyph_text(tiles):
    import capture_lives_native_1214 as Lives
    return ''.join(chr(v-10+65)if 10<=v<=35 else ' 'if v==36 else '?'for v in Lives.name_glyphs(tiles))


def observe(response,image,expected_name):
    """Retain all failed observations; assertions belong after receipt saving."""
    import capture_lives_native_1214 as Lives
    receipt=response.get('receipt')or {};qm=receipt.get('qm')or {};images=response.get('images')or []
    k=qm.get('karnov_hint')or {};menu=qm.get('menu_name_tiles')or []
    stage=qm.get('stage_top_name_row')or [];life=(qm.get('lives')or {}).get('top_name_row')or []
    expected_cookie=list(image[Source.COOKIE:Source.COOKIE+16]);errors=[]
    def require(value,message):
        if not value:errors.append(message)
    require(response.get('passed')is True and receipt.get('passed')is True,'Native controller failed')
    require(response.get('capture_watchdog')is True and response.get('shared_Mesen_queue')is True,'Missing queue/watchdog witness')
    require(response.get('outputs_written')==0 and receipt.get('script_RAM_writes')==0,'Unexpected native file or emulated-state write')
    require(len(images)==3,'Expected menu/lives/stage images')
    require(glyph_text(menu)=='KARNOV'and glyph_text(life[:18])=='KARNOV','Menu/lives name is not canonical Karnov')
    require(glyph_text(stage[:18])==expected_name,'Unexpected stage name')
    require(k.get('callback')=='endFrame'and k.get('frame')is not None,'Missing actual endFrame snapshot')
    require(k.get('cookie_RAM2')==expected_cookie and k.get('cookie_RAM3')==expected_cookie,'Physical RAM2/3 cache cookie mismatch')
    require(k.get('packet_RAM2')==list(image[Source.HINT-16:Source.HINT+20]),'Mounted RAM2 packet differs from exact source')
    require(len(qm.get('stage_Main_costs')or [])>=16,'Missing sixteen real stage Main completions')
    require(qm.get('first_stage_frame')is not None and k.get('frame',-1)>=qm.get('first_stage_frame',0)+24,'Missing24 physical stage frames')
    canonical=bool(menu)and Lives.name_glyphs(menu)==Lives.name_glyphs(stage[:18])
    require(canonical==(expected_name=='KARNOV'),'Canonical-name result disagrees with expected before/after')
    if expected_name=='KARNOV':require(k.get('hint_2030')==HINT,'New row1 hint differs from all seven authored glyphs')
    else:require(k.get('old_hint_204A')==HINT,'Parent did not reproduce the old overlapping hint')
    return dict(passed=not errors,errors=errors,receipt=receipt,
        image_hashes=[q.get('SHA256')for q in images],stage_name=glyph_text(stage[:18]),
        canonical_name_exact=canonical,cache_cookie_expected=expected_cookie,
        execution={key:response.get(key)for key in('passed','ROM_SHA256','script_SHA256','emulator_SHA256',
            'returncode','seconds','receipt_SHA256','capture_watchdog','shared_Mesen_queue','outputs_written')})


def compare_pixels(before,after):
    from PIL import Image
    images=[Image.open(io.BytesIO(base64.b64decode(q['base64'],validate=True))).convert('RGB')for q in(before,after)]
    assert images[0].size==images[1].size==(256,240)
    old,new=(list(q.getdata())for q in images);outside=[bytearray(),bytearray()]
    total=inside=0;outside_count=0
    for i,(a,b)in enumerate(zip(old,new)):
        x,y=i%256,i//256;allowed=any(l<=x<r and t<=y<d for l,t,r,d in RECTANGLES)
        if a!=b:
            total+=1
            if allowed:inside+=1
            else:outside_count+=1
        if not allowed:
            outside[0].extend(a);outside[1].extend(b)
    return dict(passed=outside_count==0 and inside>0,dimensions=[256,240],
        excluded_rectangles_half_open=[list(r)for r in RECTANGLES],
        compared_pixels=256*240-sum((r-l)*(d-t)for l,t,r,d in RECTANGLES),
        changed_pixels=total,changed_inside_rectangles=inside,changed_outside_rectangles=outside_count,
        outside_RGB_SHA256=[H(q)for q in outside],pixel_comparison='Every RGB pixel outside only the two exact rectangles compared directly.')


def historical_case():
    import census_roster_lives_costs_1221 as Census
    assert H(Path(Census.__file__).read_bytes())==CENSUS_SOURCE_SHA256
    path=ROOT/'build/roster-lives-costs-1221/receipt.json';q=json.loads(path.read_bytes());row=q['cases']['KARNOV']
    assert row['passed']is False and row['execution']['ROM_SHA256']=='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
    assert row['expected_Lua_SHA256']==row['actual_Lua_SHA256']and glyph_text(row['names']['stage_tiles'][:18])=='KARNSELECT'
    return dict(path=path.relative_to(ROOT).as_posix(),case='KARNOV',case_canonical_JSON_SHA256=H(J(row)),
        setup_pin=q['setup_pin'],actual_Lua_SHA256=row['actual_Lua_SHA256'],execution=row['execution'],
        errors=row['errors'],names=row['names'],passed=False,
        preservation='The failed census case is read only, retains its4e79 scope and is never reclassified as a candidate pass.')


def run(out,save_stage_preview=False):
    import capture_lives_native_1214 as Lives
    import census_roster_lives_costs_1221 as Census
    T=Lives.T;raw=T.B.ROM.read_bytes();assert H(raw)==PARENT==Source.PARENT
    assert H(Path(Source.__file__).read_bytes())==SOURCE_SHA256
    image,spans=Source.plan(raw);assert H(image)==CHILD and Source.inverse(image,raw)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=out/'receipt.json';q=json.loads(path.read_bytes())if path.exists()else dict(schema='karnov-header-hint-native-1221/v1',attempts=[])
    assert q['schema']=='karnov-header-hint-native-1221/v1'
    attempt=dict(passed=False,parent_SHA256=PARENT,candidate_SHA256=CHILD,
        source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=SOURCE_SHA256,
        historical_census=historical_case(),controls={},PNG_files_retained=0,script_RAM_writes=False)
    q['attempts'].append(attempt);q['passed']=False
    def save():
        out.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    save();responses={};owned=False;reads=Census.ReadInputs()
    try:
        for name,payload,expected in(('before',raw,'KARNSELECT'),('after',image,'KARNOV')):
            reads.begin()
            try:
                row=T.Q.R.PREV.roster(payload)['KARNOV'];lua=controller(payload,row).encode('utf8')
            finally:opened=reads.end()
            deps=Census.dependencies();deps.update(Census.read_dependencies(opened))
            observed=dict(passed=False,dependencies=deps,expected_Lua_SHA256=H(lua));attempt['controls'][name]=observed;save()
            assert T.B.ROM.read_bytes()==raw and target.read_bytes()==raw and script.read_bytes()==idle
            T.B.Native.require_free_workspace(ROOT,T.B.ROM,allow_interactive=True)
            owned=True;target.write_bytes(payload);script.write_bytes(lua)
            response=T.B.Native.run(script,target,T.B.SHARED/'capture',H(payload),180)
            observed.update(observe(response,payload,expected));responses[name]=response
            observed['actual_Lua_SHA256']=response.get('script_SHA256')
            if observed['actual_Lua_SHA256']!=H(lua):observed['errors'].append('Executed Lua source changed');observed['passed']=False
            script.write_bytes(idle);target.write_bytes(raw);owned=False;save()
            Census.check_dependencies(deps)
            assert observed['passed'],(name,observed['errors'])
        before,after=(attempt['controls'][key]for key in('before','after'))
        a,b=(row['receipt']['qm']for row in(before,after))
        attempt['comparison']=dict(menu_picture_exact=before['image_hashes'][0]==after['image_hashes'][0],
            lives_picture_exact=before['image_hashes'][1]==after['image_hashes'][1],
            menu_name_exact=a['menu_name_tiles']==b['menu_name_tiles'],
            lives_name_exact=a['lives']['top_name_row']==b['lives']['top_name_row'],
            card_interval_exact=a['lives_to_stage_frames']==b['lives_to_stage_frames'],
            confirm_to_lives_exact=a['confirm_to_lives_frames']==b['confirm_to_lives_frames'],
            stage_pixels=compare_pixels(responses['before']['images'][2],responses['after']['images'][2]))
        compare=attempt['comparison'];save()
        assert all(compare[key]is True for key in('menu_picture_exact','lives_picture_exact','menu_name_exact',
            'lives_name_exact','card_interval_exact','confirm_to_lives_exact'))and compare['stage_pixels']['passed'],compare
        assert T.B.ROM.read_bytes()==raw and historical_case()==attempt['historical_census']
        if save_stage_preview:
            preview=base64.b64decode(responses['after']['images'][2]['base64'],validate=True)
            (out/'after-stage.png').write_bytes(preview);attempt['PNG_files_retained']=1
            attempt['stage_preview']=dict(path='after-stage.png',SHA256=H(preview),bytes=len(preview),unaltered_native_capture=True)
        attempt.update(passed=True,installed_unchanged=True,ROM_outputs=0,
            scope='Fresh Karnov menu/lives and24 physical stage frames/16 Main completions; exact parent bug and data-only child repair. No all-roster or campaign claim.')
        q['passed']=True;q['successful_attempt']=len(q['attempts'])-1;save()
    except BaseException as error:
        attempt['failure']=repr(error)[:2000];save();raise
    finally:
        if owned:script.write_bytes(idle);target.write_bytes(raw)
        attempt['controller_restored']=script.read_bytes()==idle
        attempt['queue_ROM_restored']=target.read_bytes()==raw
        attempt['installed_unchanged']=T.B.ROM.read_bytes()==raw;save()
    print('KARNOV_HINT_NATIVE_PASSED',CHILD,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--save-stage-preview',action='store_true');a=p.parse_args();run(a.output,a.save_stage_preview)
