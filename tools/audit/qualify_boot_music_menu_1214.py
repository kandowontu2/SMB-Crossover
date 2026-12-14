"""Exercise actual Music/SFX Test after the faster full cold decode."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu
import compose_fast_music_boot_1214 as Codec


def controller(image,parity=False):
    text=Menu.controller(image)
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task='''local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real Audio Test opens')
 local function gotoHero(target)
  for n=1,76 do
   if r('SoundTestHero')==target then return end
   press('down')
  end
  error('Music hero navigation bound')
 end
 local function sample(name)
  ticks,nmis,irqCount,visibleWrites,apuWrites,maxCycles=0,0,0,0,0,0
  local isSfx=r('SoundTestKind')==1
  if isSfx then active=true;press('a');wait(30)
  else press('a');wait(45);active=true;wait(120)end
  local expected=pixels()
  for f=1,8 do wait(1);assert(pixels()==expected,'Static menu flickers '..name)end
  assert(r('SoundTestCommand')==0,'Playback command consumed '..name)
  assert(ticks==nmis and ticks>=(isSfx and 48 or 128),'One audio tick per NMI '..name)
  assert(visibleWrites==0,'No visible scroll transfer '..name)
  assert(apuWrites>0,'Actual APU output '..name)
  active=false
  results[#results+1]={name=name,hero=r('SoundTestHero'),kind=r('SoundTestKind'),
   ticks=ticks,nmis=nmis,APU_writes=apuWrites,max_NMI_cycles=maxCycles,pixel_hash=expected}
  press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
 end
 for _,spec in ipairs({{42,'SUNNY',23},{8,'ZELDA II LINK',4}})do
  gotoHero(spec[1])
  for cue=0,13 do sample(spec[2]..' '..cue);if cue<13 then press('right')end end
 end
 gotoHero(42);press('select');assert(r('SoundTestKind')==1,'Actual SFX mode')
 for cue=0,8 do sample('SUNNY SFX '..cue);if cue<8 then press('right')end end
 press('b');assert(r('CrossoverMenuState')==4,'Return to Options')
 finish(true,'Cold boot then28 Music Test and9 SFX Test choices; real controls and static pixels')
end)
'''
    text=text[:start]+task+text[end:]
    if parity:
        text=text.replace('for cue=0,13 do','for cue=0,0 do').replace("if cue<13 then press('right')end",'')
        text=text.replace('for cue=0,8 do','for cue=0,0 do').replace("if cue<8 then press('right')end",'')
        marker='local task=coroutine.create(function()'
        observer='''local dmaParity,dmaWrites,minusPeak,plusPeak,ownNmiBegin=0,0,0,0,nil
emu.addMemoryCallback(guarded(function()
 if active then ownNmiBegin=emu.getState()['cpu.cycleCount']end
end),emu.callbackType.exec,L.NonMaskableInterrupt)
emu.addMemoryCallback(guarded(function()
 if active then dmaParity=emu.getState()['cpu.cycleCount']&1;dmaWrites=dmaWrites+1 end
end),emu.callbackType.write,0x4014)
emu.addMemoryCallback(guarded(function()
 if ownNmiBegin then
  local duration=emu.getState()['cpu.cycleCount']-ownNmiBegin
  minusPeak=math.max(minusPeak,duration-dmaParity);plusPeak=math.max(plusPeak,duration+dmaParity)
  ownNmiBegin=nil
 end
end),emu.callbackType.exec,L.NonMaskableInterrupt_RTI)
'''
        text=text.replace(marker,observer+marker,1)
        text=text.replace("local isSfx=r('SoundTestKind')==1","dmaParity,dmaWrites,minusPeak,plusPeak,ownNmiBegin=0,0,0,0,nil\n  local isSfx=r('SoundTestKind')==1")
        text=text.replace('pixel_hash=expected}', 'pixel_hash=expected,DMA_writes=dmaWrites,minus_DMA_parity_peak=minusPeak,plus_DMA_parity_peak=plusPeak}')
    text=text.replace('Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.',
        '28 Sunny/ZeldaII music choices plus9 Sunny common SFX choices, actual controls; eight stable pixel checks,128 settled music frames or48 frames including the SFX trigger. No waveform equivalence claim.')
    return text


def main(parity=False):
    raw=T.B.ROM.read_bytes();image=Codec.compose(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    bucket='boot_music_menu_DMA_parity'if parity else'boot_music_menu'
    group=q.setdefault(bucket,{})
    if group and not group.get('matched'):
        q['boot_music_menu_short_SFX_window_invalid']=dict(group)
        group={};q[bucket]=group
    try:
        for tag,data in [('baseline',raw),('candidate',image)]:
            target.write_bytes(data)
            script.write_text(controller(data,parity),encoding='utf8')
            response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(data),320,long_no_capture=True)
            assert not response['images']and not response['outputs_written']
            result=response['receipt'];result.pop('audio',None)
            group[tag]=result;path.write_text(json.dumps(q))
            assert response['passed'],result.get('reason')
            print(tag,len(result['results']),flush=True)
        if parity:
            print(json.dumps({k:v['results']for k,v in group.items()}),flush=True)
            return
        assert group['baseline']['results']==group['candidate']['results'],'Menu audio/static output changed'
        group['matched']=True;path.write_text(json.dumps(q))
    finally:target.write_bytes(raw);script.write_bytes(idle)


def validate_existing():
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    group=q['boot_music_menu'];parity=q['boot_music_menu_DMA_parity']
    a,b=group['baseline'],group['candidate']
    assert a['passed']and b['passed']and len(a['results'])==len(b['results'])==37
    for x,y in zip(parity['baseline']['results'],parity['candidate']['results'],strict=True):
        assert x['DMA_writes']==x['nmis']and y['DMA_writes']==y['nmis']
        assert x['plus_DMA_parity_peak']==y['plus_DMA_parity_peak'],(x,y)
    differences=[]
    for x,y in zip(a['results'],b['results'],strict=True):
        assert {k:v for k,v in x.items()if k!='max_NMI_cycles'}=={k:v for k,v in y.items()if k!='max_NMI_cycles'}
        assert abs(x['max_NMI_cycles']-y['max_NMI_cycles'])<=1,(x,y)
        if x['max_NMI_cycles']!=y['max_NMI_cycles']:
            differences.append(dict(name=x['name'],before=x['max_NMI_cycles'],after=y['max_NMI_cycles']))
    group.update(matched=True,controller_APU_counts_static_pixels_exact=True,
        raw_timing_differences=differences,
        timing_scope='Raw maximum NMI costs differ by at most one cycle. Three extra native samples confirm one OAM DMA per observed NMI and equal peaks after adding the observed4014-write parity. Raw measurements are retained; no waveform equivalence claim.')
    path.write_text(json.dumps(q));print('Validated37 rows; one-cycle DMA-phase timing differences retained',flush=True)


if __name__=='__main__':
    validate_existing()if '--validate'in sys.argv else main('--parity'in sys.argv)
