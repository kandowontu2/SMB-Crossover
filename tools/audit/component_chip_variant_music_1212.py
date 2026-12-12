"""Chip/Dale varied playlist selector and original callback proof.
Source-only: compiles an in-memory candidate over the delivered 06f image.
"""
from hashlib import sha256
import json
from pathlib import Path
import re,sys
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/audit'))
import study_shared_chip_host_adapter_1204 as Old
import check_shared_empty_sfx_mix_1202 as T
import check_shared_chip_host_1211 as Check
H=lambda b:sha256(b).hexdigest();OFF=Old.C.off
CURRENT=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
CURRENT_SHA='06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0'
AREAS={0:[3,4,5,8,12,13,14],1:[2,6,7,5,12,13,14]}
EVENTS=[15,16,11,9,11,11,10]

def component():
 b=Old.program();s=b['host']['source'];assert 'SelectedCharacter=$6002' in s
 s=s.replace('SelectedCharacter=$6002','SelectedCharacter=$6002\nCdVariant=$5fe1',1)
 s=s.replace('''Ch24AreaFound:
 lda Ch24Areas,x
 sta RgAudioRequest''','''Ch24AreaFound:
 lda CdVariant
 beq Ch24ChipArea
 lda Ch24AreasDale,x
 jmp Ch24AreaStore
Ch24ChipArea:
 lda Ch24AreasChip,x
Ch24AreaStore:
 sta RgAudioRequest''',1)
 s=s.replace('''Ch24Areas:
 .byte 2,4,5,8,12,13,14
Ch24Events:
 .byte 15,16,11,11,11,11,10''','''Ch24AreasChip:
 .byte 3,4,5,8,12,13,14
Ch24AreasDale:
 .byte 2,6,7,5,12,13,14
Ch24Events:
 .byte 15,16,11,9,11,11,10''',1)
 assert 'Ch24AreasDale' in s and '.byte 15,16,11,9,11,11,10' in s
 host=Old.Chip.Core.assemble(s,{'ENTRY':(0xa176,31),'HOST':(0xddc7,313)})
 assert len(host['images']['HOST'])<=313
 cb={n:host['symbols'][v] for n,v in (('Ch23HostStatus','Ch24Status'),('Ch23HostStore00Y','Ch24Store00Y'),('Ch23HostStore01','Ch24Store01'),('Ch23HostStore05','Ch24Store05'))}
 imports=dict(Ch23WorkBase=0x7400,Ch23PointerZp=0xe5,Ch23MappedC5Zp=0xe3,Ch23MappedC1Zp=0xe7,**cb)
 chip=Old.Chip;body=re.sub(r'(?m)^Ch23Source(?:Init|Play)=Ch23P[0-9A-F]+\s*$','',chip.executable_source())
 layout={chip.SEGMENTS[n]:v for n,v in chip.Core.LAYOUT.items()}
 core=chip.Core.assemble('\n'.join(f'{n}=$'+f'{v:04x}' for n,v in imports.items())+'\n'+body,layout)
 assert len(core['images']['CH23_ORIGINAL_CODE'])==2676
 return dict(host=host,core=core,imports=imports,areas=AREAS,events=EVENTS)

def qualify():
 p=component();raw=CURRENT.read_bytes();assert H(raw)==CURRENT_SHA
 base=Old.program();ext=[]
 for bank,pc,key,blob in ((115,0xa176,'ENTRY',base['host']['images']['ENTRY']),(101,0xddc7,'HOST',base['host']['images']['HOST'])):
  a=OFF(bank,pc);assert raw[a:a+len(blob)]==blob,key;ext.append([bank,pc,len(blob),H(blob)])
 chip=Old.Chip
 for old,new in chip.SEGMENTS.items():
  if new not in base['core']['images']:continue
  pc=chip.Core.LAYOUT[old][0];bank=100 if pc<0xc000 else 101;blob=base['core']['images'][new];a=OFF(bank,pc)
  assert raw[a:a+len(blob)]==blob,new;ext.append([bank,pc,len(blob),H(blob)])
 plan=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip'];nsf=(ROOT/plan['source']).read_bytes()
 assert H(nsf)==plan['source_sha256'];payload=[]
 for bank,pc,size,start in ((100,0xa300,0x1d00,0x180),(101,0xc000,0x11b0,0x1e80)):
  a=OFF(bank,pc);blob=nsf[start:start+size];assert len(blob)==size and raw[a:a+size]==blob
  payload.append(dict(bank=bank,PC=pc,bytes=size,NSF_offsets=[start,start+size],SHA256=H(blob)))
 menu=(ROOT/'tools/audit/capture_roster_menu.py').read_text();state=(ROOT/'src/chip_dale_state.inc').read_text();sel=(ROOT/'src/character_select.s').read_text()
 assert "('Chip',13,14,'CdVariant',0)" in menu and "('Dale',13,14,'CdVariant',1)" in menu
 assert 'CdVariant=$5fe1' in state and 'lda CdVariant\n  eor #1\n  sta CdVariant' in sel
 # EndCastle=$08 is event-table index3. Preserve all other installed jingles.
 constants=(ROOT/'inc/constants.inc').read_text()
 for text in ('DeathMusic            = %00000001','GameOverMusic         = %00000010','VictoryMusic          = %00000100','EndOfCastleMusic      = %00001000','AltGameOverMusic      = %00010000','EndOfLevelMusic       = %00100000','TimeRunningOutMusic   = %01000000'):assert text in constants
 image=bytearray(raw);a=OFF(101,0xddc7);image[a:a+len(p['host']['images']['HOST'])]=p['host']['images']['HOST']
 for old,new in chip.SEGMENTS.items():
  if new not in p['core']['images']:continue
  pc=chip.Core.LAYOUT[old][0];bank=100 if pc<0xc000 else 101;a=OFF(bank,pc);blob=p['core']['images'][new];image[a:a+len(blob)]=blob
 image=bytes(image);results=[]
 with T.context(),patch.object(T.N,'NesMPU',Check.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Check.CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(Check.C,'program',return_value=p):
  for name,var in (('CHIP',0),('DALE',1)):
   rec=Check.Recorder();Check.CPU.recorder=rec;m=T.Q.P.start(image,name)
   assert T.N.get(m,'SelectedCharacter')==14 and T.N.get(m,'CdVariant')==var,(name,T.N.get(m,'CdVariant'))
   assert rec.calls>0,(name,var,rec.calls,rec.starts[:12])
   for i,t in enumerate(AREAS[var]):
    T.N.put(m,AreaMusicQueue=1<<i,EventMusicQueue=0);Check.host_call(m);assert rec.starts[-1]==t,(name,'area',i,rec.starts[-1],t)
   for i,t in enumerate(EVENTS):
    T.N.put(m,AreaMusicQueue=0,EventMusicQueue=1<<i);Check.host_call(m);assert rec.starts[-1]==t,(name,'event',i,rec.starts[-1],t)
   results.append(dict(name=name,CdVariant=var,areas=AREAS[var],events=EVENTS,calls=rec.calls,
    ordered_original_APU_writes=rec.writes,callbacks_AXYP=rec.callback_cases,original_state_exact=True,ZP_restored=rec.borrow is None))
 Check.CPU.recorder=None
 return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,current_SHA256=CURRENT_SHA,
  candidate_SHA256=H(image),host_bytes=len(p['host']['images']['HOST']),host_lease=313,
  area_tables=AREAS,event_table=EVENTS,current_extents=ext,full_payload=payload,
  full_original_data_bytes=sum(x['bytes']for x in payload),variants=results,
  entry_other_character_fallback_unchanged=True,
  limits='Source CPU callbacks and compiled Chip/Dale identity only; not installed and no hardware/lag qualification.')

if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 q=qualify();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
 print('CHIP_VARIANT_MUSIC '+json.dumps({k:q[k] for k in ('passed','candidate_SHA256','host_bytes','variants')},separators=(',',':')),flush=True)

