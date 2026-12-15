"""Root-owned native adapter: real controls, full Zelda notes/APU observation.

This module never launches an emulator or writes a ROM. Root can use
controller(image) and check(receipt); compose/inverse use the recorded grant.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_zelda2_loader_workspace_1214 as C
import audit_zelda2_bgm_current_1214 as A
import run_sound_menu_current_1130 as Menu

H=lambda b:sha256(b).hexdigest()
def compose(raw):return C.transform(raw,grant=True)
def inverse(raw):return C.transform(raw,True,grant=True)

def controller(image):
    import component_bgm_remote_names_1214 as Packed
    rows=list(Packed.read_rows(image));names=list(map(A.label,rows))
    z=A.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    declarations=''.join(f'{k}=${v:04x}\n'for k,v in z['exports'].items())
    obj=A.Route.assemble(declarations+A.Route.GATE+A.Route.HOST+'.byte '+','.join(map(str,A.Route.INDICES))+'\n',{'GATE':(0xdc00,85),'ZHOST':(0xac8f,136)})
    tick,= [r['pc']+3 for r in obj['instructions']if r['op']=='JSR'and r.get('operand')==z['exports']['Z2MusicTick']]
    text=Menu.controller(image)
    text=text.replace("local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end", "local function r(n)local a=assert(L[n],n);if a>=0x6000 and a<0x8000 then return emu.read(a&8191,emu.memType.nesWorkRam)end;return emu.read(a,emu.memType.nesDebug)end")
    observer=f'''
local zcase=nil
local function w0(a)return emu.read(a&8191,emu.memType.nesWorkRam)end
local function physical4(pc)
 local p=emu.convertAddress(pc)
 return p and p.memType==emu.memType.nesWorkRam and p.address//8192==4
end
local function hex0(a,n)
 local out={{}};for i=0,n-1 do out[#out+1]=string.format('%02x',w0(a+i))end
 return table.concat(out)
end
emu.addMemoryCallback(guarded(function(pc)
 if not zcase or zcase.ticks>=96 or not physical4(pc)then return end
 zcase.events[#zcase.events+1]={{kind='init',value=emu.getState()['cpu.a']}}
end),emu.callbackType.exec,{z['exports']['Z2MusicInit']})
emu.addMemoryCallback(guarded(function(pc)
 if not zcase or zcase.ticks>=96 or not physical4(pc)then return end
 zcase.ticks=zcase.ticks+1
 zcase.events[#zcase.events+1]={{kind='tick',state=hex0(0x6f3d,{len(A.Zelda.Common.STATE)}),APU=hex0(0x7282,16)}}
end),emu.callbackType.exec,{tick})
'''
    start=text.index('local task=coroutine.create(function()');end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task=f'''local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM Test opens')
 local function go(target)
  for n=1,76 do if r('SoundTestHero')==target then return end;press('down')end
  error('BGM canonical identity navigation bound')
 end
 local function sample(cue,label)
  zcase={{cue=cue,label=label,ticks=0,events={{}}}}
  press('a')
  for f=1,160 do if zcase.ticks>=96 then break end;wait(1)end
  assert(zcase.ticks==96,'96 actual ZeldaII ticks '..cue)
  results[#results+1]=zcase;zcase=nil
  press('start');assert(r('SoundTestPlaying')==0,'Zelda stop responds')
 end
 go({names.index('MR GIMMICK')});press('a');wait(48);press('start')
 go({names.index('ZELDA II LINK')})
 for cue=0,13 do sample(cue,'AfterGimmick');if cue<13 then press('right')end end
 go({names.index('SUNNY')});press('a');wait(48);press('start')
 go({names.index('MR GIMMICK')});press('a');wait(48);press('start')
 go({names.index('ZELDA II LINK')});sample(0,'SunnyGenericReverse')
 finish(true,'Genuine Gimmick->ZeldaII all14 and Sunny->Gimmick->Zelda; physical private-state/APU observations for independent originalNSF comparison')
end)
'''
    text=text[:start]+observer+task+text[end:]
    text=text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'", "scope='15 ZeldaII choices; physical original-driver note-state and16-byte APU observations. No RAM writes, screenshots or waveform files.'")
    Menu.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text

def check(receipt):
    nsf,original,_=A.Zelda.Common.sources();z=A.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'));rows=[]
    for case in receipt['results']:
        source=A.Zelda.Common.Bus(nsf,original);diffs=[];ticks=0;h=sha256()
        for event in case['events']:
            if event['kind']=='init':
                value=event['value'];assert 0<=value<len(A.Zelda.TRACKS)
                if A.Zelda.TRACKS[value]==24:
                    for at in A.Zelda.Common.STATE:list.__setitem__(source,at,0)
                A.Zelda.Common.call(source,0x87f9,a=A.Zelda.TRACKS[value]-1)
            else:
                A.Zelda.Common.call(source,0x8803);actual=bytearray.fromhex(event['state']);index=A.Zelda.Common.STATE.index(0xe0)
                pointer=int.from_bytes(actual[index:index+2],'little')
                for first,end,dest in z['score_chunks']:
                    if dest<=pointer<dest+end-first:actual[index:index+2]=(pointer-dest+first).to_bytes(2,'little');break
                apu=bytes.fromhex(event['APU']);expected=A.Zelda.Common.state(source)
                if actual!=expected or apu!=bytes(source.apu[:16]):
                    diffs.append(dict(tick=ticks,state=[(i,a,b)for i,(a,b)in enumerate(zip(actual,expected))if a!=b],APU=[(i,a,b)for i,(a,b)in enumerate(zip(apu,source.apu[:16]))if a!=b]))
                h.update(actual+apu);ticks+=1
        assert ticks==case['ticks']==96
        rows.append(dict(cue=case['cue'],label=case['label'],ticks=ticks,mismatched_ticks=len(diffs),first_mismatch=diffs[:2],note_APU_SHA256=h.hexdigest()))
    assert len(rows)==15 and [r['cue']for r in rows[:14]]==list(range(14))
    return dict(passed=receipt['passed']and not any(r['mismatched_ticks']for r in rows),rows=rows,
        scope='All55 normalized source-private bytes and16-byte buffered APU image afterevery actual original-driver tick, originalNSF interpreter. ExistingInitClear57 mirrored forNSF24 only; priorAPUretained. Hardware waveforms are not compared.')

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raw=C.Routes.S.ROM.read_bytes();image=compose(raw)
    assert inverse(image)==raw and compose(image)==image and inverse(raw)==raw
    text=controller(image);path=a.output/'receipt.json';q=json.loads(path.read_bytes())
    q['ZeldaII_native_adapter_1214']=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),Lua_bytes=len(text),Lua_SHA256=H(text.encode()),source_SHA256=H(Path(__file__).read_bytes()),native_pending=True)
    path.write_text(json.dumps(q,separators=(',',':'))+'\n');print('ZELDA_NATIVE_ADAPTER',len(text),H(image),flush=True)
if __name__=='__main__':main()
