"""Root-only private native timing/audio check of the bounded Task11 plan."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import capture_lives_native_1214 as C
import study_card_music_bpl_1225 as Plan

H=lambda b:sha256(b).hexdigest()
WATCH=r'''
local bpl={tasks={},requests={},raw_packets={}}
local bplNmi,bplOrigin=0,nil
local bplInNmi=false
emu.addMemoryCallback(guarded(function()
 bplNmi=bplNmi+1;bplInNmi=true
end),emu.callbackType.exec,0xe33c)
emu.addMemoryCallback(guarded(function()bplInNmi=false end),emu.callbackType.exec,0xe40f)
for _,pc in ipairs({0xb62c,$TASK12})do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if p and p.memType==emu.memType.nesPrgRom and p.address//8192==3 and #bpl.tasks<24 then
   bpl.tasks[#bpl.tasks+1]={PC=a,frame=frame,mode=emu.read(0x771,emu.memType.nesDebug)}
   qm.bpl_probe=bpl
  end
 end),emu.callbackType.exec,pc)
end
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if not qm.confirm_frame or not p or p.memType~=emu.memType.nesPrgRom or p.address//8192~=8 then return end
 bpl.requests[#bpl.requests+1]={frame=frame,NMI=bplNmi,A=emu.getState()['cpu.a']}
 if not bplOrigin then bplOrigin=bplNmi end;qm.bpl_probe=bpl
end),emu.callbackType.exec,0xbfa1)
local function bplWrite(a,v)
 if not bplOrigin then return end
 local n=bplNmi-bplOrigin
 if n>=1 and n<=2 then
  assert(#bpl.raw_packets<256,'bounded first-two-NMI packet')
  local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
  bpl.raw_packets[#bpl.raw_packets+1]={NMI=n,address=a,value=v,frame=frame,in_NMI=bplInNmi,
   PC=s['cpu.pc'],physical_type=p and p.memType,physical_address=p and p.address,cycle=s['cpu.cycleCount']}
 end
end
for _,range in ipairs({{0x4000,0x4017},{0x5000,0x5015},{0x5fff,0x5fff}})do
 emu.addMemoryCallback(guarded(bplWrite),emu.callbackType.write,range[1],range[2])
end
'''


def script(raw,row,new):
 text=C.controller(raw,row,transition=True,settled=True)
 marker='local lifeArmed,lifeSeen,lifeNmi';assert text.count(marker)==1
 return text.replace(marker,WATCH.replace('$TASK12',str(0xb63c if new else 0xb63b))+'\n'+marker,1)


def main(a):
 a.output.mkdir(parents=True,exist_ok=True)
 raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Plan.PIN
 records=Plan.local_records(raw);image=Plan.apply(raw,records);assert Plan.apply(image,records,True)==raw
 proof=json.loads((Plan.ROOT/'build/split-isr-1215/receipt.json').read_bytes())
 for key in ('AEC2_card_music_dispatch_transport_1225','AEC2_card_music_BPL_expanded_routes_1225'):
  assert proof[key]['passed']and proof[key]['candidate_SHA256']==H(image)
 target=C.T.B.SHARED/'candidate.nes';controller=C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
 assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
 roster=C.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
 prior=json.loads(path.read_bytes())if path.exists()else{}
 history=list(prior.get('previous_attempts',[]))
 if prior.get('failure'):history.append(dict(source_SHA256=prior.get('source_SHA256'),failure=prior['failure'],
  exact_evidence='docs/qa/card-music-bpl-native-initial-1225.json'))
 report=dict(source_SHA256=H(Path(__file__).read_bytes()),plan_source_SHA256=H(Path(Plan.__file__).read_bytes()),
  parent_SHA256=H(raw),candidate_SHA256=H(image),rows=[],
  previous_attempts=history,
  scope='Private native diagnostic only. Source ordinary-path contracts gate these four actors; title/catchup/ISR/full qualification remains open. No installation or stored images.')
 def save():
  t=path.with_suffix('.tmp');t.write_text(json.dumps(report,separators=(',',':'))+'\n');t.replace(path)
 save()
 try:
  for name in ('MARIO','SCROOGE MCDUCK','KIRBY','OCTOPUS'):
   pair=[]
   for kind,payload in (('AEC2',raw),('private',image)):
    target.write_bytes(payload);controller.write_text(script(payload,roster[name],kind=='private'),encoding='utf-8')
    result=C.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
    assert result['passed']and len(result['images'])==2
    q=result['receipt']['qm'];assert q['bpl_probe']['requests']
    derived=[(r['NMI'],r['address'],r['value'])for r in q['bpl_probe']['raw_packets']
      if r['in_NMI']and r['address']not in(0x4014,0x4016)]
    row=dict(name=name,kind=kind,qm=q,audio_first_two_NMIs=derived,
     image_SHA256=[H(base64.b64decode(x['base64']))for x in result['images']],
     script_SHA256=result['script_SHA256'],emulator_SHA256=result['emulator_SHA256'],seconds=result['seconds'],
     other_processes_untouched=result['other_processes_untouched'])
    report['rows'].append(row);pair.append(row);save()
    print('BPL_NATIVE',name,kind,'stage',q['first_stage_frame'],'phases',q['controller_frame_phases'],
      'request',q['bpl_probe']['requests'],'audio_writes',len(derived),flush=True)
   assert pair[0]['image_SHA256']==pair[1]['image_SHA256'],('Images differ',name)
   assert pair[0]['audio_first_two_NMIs']==pair[1]['audio_first_two_NMIs'],('Audio packet differs',name)
  report['diagnostic_completed']=True;save()
 except BaseException as error:
  report['failure']=repr(error);save();raise
 finally:
  controller.write_bytes(idle);target.write_bytes(raw)
  assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
