"""Root-owned native Goku Music Test and common SFX checks; zero captures.

run(image,target) uses the already staged target and restores the shared Lua
controller. It never stages a ROM or writes a receipt. --check-only compiles
both controllers in memory without launching Mesen.
"""
from pathlib import Path
import argparse
import json

import component_goku_menu_1213 as Header
import run_quick_music_1213 as Quick
import run_sfx_menu_current_1202 as Effects

B,H=Quick.B,Quick.H
ROW,COUNT,FRAME,BANK,LAST_CUE=44,45,0xdda6,47,0x6fd0
EXPECTED=(0,1,2,3,4,5,6,7,8,9,10,8,10,11)
GROUP_REQUESTS=((4,5,6),(13,14,15),(24,25,26),(36,37,38),(7,8),(0,1,2,3),
                (0,1,2,3),(29,30,31,32),(29,30,31,32),(9,10,11,12),
                (9,10,11,12),(100,101))
OUT=Header.ROOT/'build/goku-menu-controller-1213/receipt.json'


def one(text,before,after):
    assert text.count(before)==1,before
    return text.replace(before,after,1)


def head(image):
    p=Header.read_header(image,COUNT)
    assert p['all_names'][ROW]==Header.Append.tiles('GOKU')
    t=p['tables']
    assert (t['SoundTestHeroIds'][ROW],t['SoundTestVariantLo'][ROW],
            t['SoundTestVariantHi'][ROW],t['SoundTestVariantValue'][ROW])==(24,0xe5,0x5f,128)
    assert t['SoundTestSfxCounts'][ROW]==t['SoundTestCommonCounts'][ROW]==9
    return p


def observer(sfx=False):
    return r'''
local function gRead(at)return emu.read(at,emu.memType.nesDebug)end
local gk={frames=0,tones=0,writes=0,groups={},pitch_hash=2166136261}
local function resetGoku()
 gk={frames=0,tones=0,writes=0,groups={},pitch_hash=2166136261}
end
emu.addMemoryCallback(guarded(function(pc)
 if not active or bank(pc)~=47 then return end
 assert(not @@SFX@@,'Common SFX must not clock Goku music')
 assert(gRead(0x73c9)==44 and gRead(0x73ca)==0,'Goku music row/category')
 assert(gRead(0x6002)==24 and gRead(0x5fe5)==128,'Goku selected identity')
 assert(gRead(0x727d)==24,'Goku original engine owner')
 gk.frames=gk.frames+1
end),emu.callbackType.exec,0xdda6)
emu.addMemoryCallback(guarded(function(pc,value)
 if not active then return end
 if #gk.groups==0 or gk.groups[#gk.groups]~=value then
  gk.groups[#gk.groups+1]=value;assert(#gk.groups<=12,'Bounded Goku cue transitions')
 end
end),emu.callbackType.write,0x6fd0)
emu.addMemoryCallback(guarded(function(pc,value)
 if not active or gk.frames==0 then return end
 gk.writes=gk.writes+1
 if pc%4==2 then
  gk.tones=gk.tones+1
  gk.pitch_hash=((gk.pitch_hash~((pc<<8)|value))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x4000,0x400f)
'''.replace('@@SFX@@','true' if sfx else 'false')


def music_controller(image):
    p=head(image);text=Quick.Menu.controller(image)
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in name).rstrip()
           for name in p['all_names']]
    start=text.index('local heroes={');end=text.index('\nlocal frame,',start)
    text=text[:start]+'local heroes='+Quick.Gameplay.R.PREV.Timing.value(names)+text[end:]
    text=one(text,"wait(70);press('down')","wait(300);press('down')")
    text=one(text,'local function wait(n)',observer()+'\nlocal function wait(n)')
    text=one(text,' for i,name in ipairs(heroes)do',r'''
 local saved=gRead(0x5fe5)
 press('up')
 for cue=0,13 do
  local i=45
  local name=heroes[i]..' '..cue
  assert(gRead(0x73cb)==cue,'Actual Goku Music Test index')
  resetGoku()
''')
    text=one(text,"active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",r'''
  local row=results[#results]
  row.index=cue;row.last_cue=gRead(0x6fd0);row.goku_frames=gk.frames
  row.groups=gk.groups;row.tones=gk.tones;row.music_writes=gk.writes;row.pitch_hash=gk.pitch_hash
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  assert(gRead(0x5fe5)==saved,'Goku FmAlts restored on Stop')
  row.alternate_restored=true
  if cue<13 then press('right')end''')
    text=one(text,'if active then nmis=nmis+1;nmiStart=',
             "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=")
    Quick.Gameplay.R.PREV.LuaRuntime().compile(text)
    return text


def expected_effects(image):
    t=head(image)['tables']
    pointer=t['SoundTestCommonLo'][ROW]|t['SoundTestCommonHi'][ROW]<<8
    assert t['SoundTestSfxCounts'][ROW]==t['SoundTestCommonCounts'][ROW]==9
    return [tuple(image[Header.off(99,pointer+26*i):Header.off(99,pointer+26*i)+2]) for i in range(9)]


def sfx_controller(image):
    p=head(image);W=Effects.Sound.E.W;bundle=W.Symbols.bundle()
    text=Quick.Menu.controller(image);prefix=text[:text.index('\nlocal done=false')]
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in name).rstrip()
           for name in p['all_names']]
    config=dict(SoundTestIndex=0x73cb,
        SoundTestCueKind=W.address(bundle,'SoundTestCueKind'),
        SoundTestCueValue=W.address(bundle,'SoundTestCueValue'))
    extra='\nC.first=44\nC.count=1\nC.heroes='+Quick.Gameplay.R.PREV.Timing.value(names)
    extra+='\nC.counts='+Quick.Gameplay.R.PREV.Timing.value(list(p['tables']['SoundTestSfxCounts']))+'\n'
    extra+='\n'.join('C.labels.%s=%d'%v for v in config.items())+'\n'
    lua=Effects.LUA
    lua=one(lua,"wait(70);press('down')","wait(300);press('down')")
    lua=one(lua,'local function wait(n)',observer(True)+'\nlocal function wait(n)')
    lua=one(lua," for i=1,C.first do press('down')end",r'''
 local saved=gRead(0x5fe5)
 press('up')''')
    lua=one(lua,'nmiStart=nil;active=true;press(\'a\');wait(80)',
            "resetGoku();nmiStart=nil;active=true;press('a');wait(80)")
    lua=one(lua,"   active=false;nmiStart=nil;press('start')",r'''
   results[#results].goku_frames=gk.frames
   assert(gk.frames==0,'SFX stays in common effect family')
   active=false;nmiStart=nil;press('start')
   assert(gRead(0x5fe5)==saved,'Goku FmAlts restored after common SFX')
   results[#results].alternate_restored=true''')
    lua=one(lua,'if active then nmis=nmis+1;nmiStart=',
            "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=")
    text=prefix+extra+lua
    Quick.Gameplay.R.PREV.LuaRuntime().compile(text)
    return text


def run(image,target):
    """Run both native controller batches on root's already staged target."""
    image=bytes(image);target=Path(target);assert target.read_bytes()==image
    script=B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    q=dict(passed=False,sha=H(image),music=[],SFX=[],captures=0)
    try:
        for sfx in (False,True):
            text=sfx_controller(image) if sfx else music_controller(image)
            script.write_text(text,encoding='utf8')
            response=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
            obs=response['receipt']
            assert response['passed'] and not response['images'] and not response['outputs_written'],(sfx,obs.get('reason'),len(obs.get('results',[])))
            rows=obs['results'];assert len(rows)==(9 if sfx else 14)
            for i,row in enumerate(rows):
                assert row['ticks']==row['nmis'] and row['max_NMI_cycles']<29780
                assert not row['visible_scroll_writes'] and not row['IRQ_calls'] and row['alternate_restored']
                if sfx:
                    assert row['static_checks']==3 and row['goku_frames']==0
                    assert (row['kind'],row['value'])==expected_effects(image)[i]
                    assert row['APU_writes']>0
                else:
                    assert row['index']==i and row['static_frames']==30
                    assert row['last_cue']==EXPECTED[i],(i,row)
                    assert row['goku_frames']>=270 and row['goku_frames']<=row['ticks']
                    assert row['tones']>0 and row['music_writes']>0
                    assert row['groups'] and row['groups'][-1]==EXPECTED[i]
                    assert set(row['groups'])<={0,EXPECTED[i]},(i,row)
            q['SFX' if sfx else 'music']=rows
            print('Goku menu', 'SFX' if sfx else 'music',len(rows),'PASS',flush=True)
        q['passed']=True
        return q
    finally:
        script.write_bytes(idle)
        assert target.read_bytes()==image


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true',required=True)
    parser.parse_args()
    raw=Header.parent();image=Header.compose(raw)
    # No emulator invocation or shared queue mutation in this source check.
    scripts=[music_controller(image),sfx_controller(image)]
    assert all('emu.write(' not in text and 'io.' not in text and 'takeScreenshot' not in text for text in scripts)
    q=dict(passed=True,source_compile_only=True,Mesen=False,ROM_files=0,
        parent=H(raw),menu_image=H(image),row=ROW,music_choices=14,common_SFX_choices=9,
        expected_music_last_cues=EXPECTED,expected_common_SFX=expected_effects(image),
        frame_entry=dict(bank=BANK,PC=FRAME),last_cue=LAST_CUE,
        script_SHA256=[H(text.encode()) for text in scripts],
        source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('GOKU_MENU_CONTROLLER PASS compile only music14/SFX9; no Mesen')


if __name__=='__main__':main()
