"""Root-only private native diagnostic after bound source comparison gates.

Reuse the single Mesen queue and keep both screenshots per run in memory.
This never installs Downloads, publishes a candidate, or changes emulated RAM.
"""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
import capture_lives_native_1214 as Capture

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'

WATCH=r'''
local music={active=false,done=false,NMIs=0,PPU_reads=0,rendered_reads=0,port_frames={}}
local musicMask=0
local function musicBank(a,wanted)
 local p=emu.convertAddress(a)
 return p and p.memType==emu.memType.nesPrgRom and p.address//8192==wanted
end
emu.addMemoryCallback(guarded(function(a,v)musicMask=v end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function(a)
 if music.active or music.done or not musicBank(a,14)then return end
 local s=emu.getState()
 if s['cpu.a']~=$SCORE or emu.read(0x771,emu.memType.nesDebug)~=0
 or emu.read(0x7307,emu.memType.nesDebug)~=2 then return end
 music.active=true;music.enter_frame=frame;music.enter_cycle=s['cpu.cycleCount']
 music.return_sp=(s['cpu.sp']+2)&255;qm.music_probe=music
end),emu.callbackType.exec,$LOAD)
emu.addMemoryCallback(guarded(function(a)
 if not music.active or not musicBank(a,14)then return end
 local s=emu.getState();if s['cpu.sp']~=music.return_sp then return end
 music.active=false;music.done=true;music.exit_frame=frame;music.exit_cycle=s['cpu.cycleCount']
 music.full_frames=math.max(0,music.exit_frame-music.enter_frame-1)
 music.input_free_full_frames=0
 for f=music.enter_frame+1,music.exit_frame-1 do
  if not music.port_frames[tostring(f)]then music.input_free_full_frames=music.input_free_full_frames+1 end
 end
end),emu.callbackType.exec,$RETURN)
emu.addMemoryCallback(guarded(function(a)
 if music.active and musicBank(a,127)then music.NMIs=music.NMIs+1 end
end),emu.callbackType.exec,0xe33c)
emu.addMemoryCallback(guarded(function()
 if music.active then music.port_frames[tostring(frame)]=true end
end),emu.callbackType.read,0x4016)
emu.addMemoryCallback(guarded(function()
 if music.active then
  music.PPU_reads=music.PPU_reads+1
  if musicMask&24~=0 then music.rendered_reads=music.rendered_reads+1 end
 end
end),emu.callbackType.read,0x2007)
'''


def load_gate(path,child):
 q=json.loads(path.read_bytes())
 assert q.get('candidate_SHA256',q.get('layout_candidate_SHA256'))==child,path
 assert q['source_only']and not q['Mesen']and q['ROM_files']==0,path
 return q


def script(image,row,obj,score):
 text=Capture.controller(image,row,transition=True,settled=True)
 z=obj['symbols'];marker='local lifeArmed,lifeSeen,lifeNmi'
 assert text.count(marker)==1
 watch=WATCH.replace('$SCORE',str(score)).replace('$LOAD',str(z['LoadIfNeeded'])).replace('$RETURN',str(z['Confirm']))
 return text.replace(marker,watch+'\n'+marker,1)


def main(a):
 a.output.mkdir(parents=True,exist_ok=True)
 raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
 module=importlib.import_module(a.module);p=module.program()
 owner=module if hasattr(module,'local_records')else module.B
 records,_=owner.local_records(raw,p);image=owner.apply(raw,records)
 assert H(image)==a.expected and owner.apply(image,records,True)==raw
 layout=load_gate(a.layout,a.expected)
 assert H(Path(module.__file__).read_bytes())==layout['source_SHA256']
 fallback=load_gate(a.fallback,a.expected);assert fallback['passed']and fallback['cases']==32
 readers=load_gate(a.readers,a.expected);assert readers['passed']
 public=[load_gate(x,a.expected)for x in (a.public10,a.public11)]
 assert all(x['public_final_comparison_passed']for x in public)
 assert {x['stage']for x in public}=={'start10','start11'}
 target=Capture.T.B.SHARED/'candidate.nes';controller=Capture.T.B.SHARED/'controller.lua'
 idle=controller.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
 roster=Capture.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
 report=json.loads(path.read_bytes())if path.exists()else dict(rows=[])
 if not path.exists():
  report['setup_failures']=[dict(error='Initial receipt writer lacked output-directory creation; first AEC2 run completed but its data was not retained. No candidate ran and no comparison was claimed.')]
 report.update(source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PIN,candidate_SHA256=a.expected,
  scope='Private native diagnostic only; no installation or production qualification. Both images remain in memory; only hashes are retained.',
  source_gates={str(x):H(x.read_bytes())for x in(a.layout,a.fallback,a.readers,a.public10,a.public11)})
 def save():
  temp=path.with_suffix('.tmp');temp.write_text(json.dumps(report,separators=(',',':'))+'\n');temp.replace(path)
 save()
 try:
  for name,score in [('JAY MCCRAY',10),('STEVE HERMANN',11)]:
   pair=[]
   for kind,payload,obj in [('AEC2',raw,p['parent']['before']),('private',image,p['obj'])]:
    target.write_bytes(payload);controller.write_text(script(payload,roster[name],obj,score),encoding='utf-8')
    response=Capture.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
    assert response['passed']and len(response['images'])==2
    q=response['receipt']['qm'];w=q['music_probe'];assert w['done']and w['rendered_reads']==0,w
    top=q['lives']['top_name_row'];menu=q['menu_name_tiles']
    assert Capture.name_glyphs(menu)==Capture.name_glyphs(top[:18])
    assert Capture.stage_display_contract(name,roster[name],menu,q['stage_top_name_row'],q['stage_hud_values'])['passed']
    # Hash exact PNG bytes; no filesystem image/video outputs or Base64 forest.
    import base64
    hashes=[H(base64.b64decode(item['base64']))for item in response['images']]
    row=dict(name=name,kind=kind,ROM_SHA256=H(payload),qm=q,image_SHA256=hashes,
     script_SHA256=response['script_SHA256'],emulator_SHA256=response['emulator_SHA256'],
     seconds=response['seconds'],other_processes_untouched=response['other_processes_untouched'])
    pair.append(row);report['rows'].append(row);save()
    print('C108_NATIVE',name,kind,w,flush=True)
   assert pair[0]['image_SHA256']==pair[1]['image_SHA256'],('Native images differ',name)
  report['diagnostic_completed']=True;save()
 finally:
  controller.write_bytes(idle);target.write_bytes(raw)
  assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
 for name in('module','expected'):p.add_argument('--'+name,required=True)
 for name in('layout','fallback','readers','public10','public11'):p.add_argument('--'+name,required=True,type=Path)
 main(p.parse_args())
