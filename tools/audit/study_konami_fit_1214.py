"""Read-only Konami-family fit screen; one aggregate, no ROM/host writer.

Literal matches identify candidate shared engine fragments. They do not prove
score compatibility, audible equivalence, storage ownership or integration.
"""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import json
import re
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/konami-fit-1214/receipt.json'
H=lambda b:sha256(b).hexdigest()
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)

def load(name):
 p=Path('C:/NES')/name;raw=p.read_bytes()
 return raw,raw[16:16+raw[4]*16384]

def matches(a,b):
 index=defaultdict(list)
 for i in range(len(a)-15):
  key=a[i:i+16]
  if len(set(key))>=9:index[key].append(i)
 best=[];covered=set()
 for j in range(len(b)-15):
  for i in index.get(b[j:j+16],()):
   if (i,j)in covered:continue
   n=16
   while i+n<len(a)and j+n<len(b)and a[i+n]==b[j+n]:n+=1
   if n>=24:
    best.append((n,i,j))
    covered.update((i+k,j+k)for k in range(n-15))
 return sorted(best,reverse=True)[:6]

def disasm(data,offset,count=24):
 rows=[];pc=offset
 for _ in range(count):
  name,mode=MPU.disassemble[data[pc]];n=SIZES[mode]
  rows.append([hex(pc),name,mode,data[pc+1:pc+n].hex()]);pc+=n
 return rows

def main():
 donors={}
 for name in ('Getsu Fuuma Den (Japan).nes','Contra Force (USA).nes',"Castlevania III - Dracula's Curse (USA).nes"):
  raw,prg=load(name);donors[name]=(raw,prg)
 refs={}
 raw,prg=load('Contra (USA).nes');refs['Contra original audio bank1']=(prg[0x4000:0x7000],0x4000,H(raw))
 raw,prg=load('Castlevania (USA).nes')
 marker=bytes.fromhex('00010203040506070004a000be0007f01e')
 at=prg.index(marker);refs['CV1 original audio8187 onward']=(prg[at+0x187:at+0x1000],at+0x187,H(raw))
 raw,prg=load('Parodius Da! (Japan).nes');refs['Parodius original core8000']=(prg[12*8192:12*8192+0xda5],12*8192,H(raw))
 nsf=next((ROOT/'reference/new-roster-audio/tmnt').glob('*.nsf')).read_bytes()
 refs['TMNT original8612 onward']=(nsf[128+0x612:128+0x118e],0x612,H(nsf))
 result=dict(scope='Literal original-code capsule screen only; code-bearing ranges may include tables. No score adaptation or port qualification.',ROM_writes=0,Mesen=False,refs={},donors={},comparisons=[])
 for name,(blob,at,digest)in refs.items():result['refs'][name]=dict(input_SHA256=digest,PRG_start=at,bytes=len(blob))
 for name,(raw,prg)in donors.items():
  result['donors'][name]=dict(SHA256=H(raw),PRG_bytes=len(prg),mapper=(raw[6]>>4)|(raw[7]&240))
  for ref,(blob,start,_)in refs.items():
   hits=matches(blob,prg)
   result['comparisons'].append(dict(donor=name,reference=ref,matches=[dict(bytes=n,reference_PRG_offset=start+i,donor_PRG_offset=j,donor_8KiB_bank=j//8192,donor_bank_offset=j%8192,decoded_prefix=disasm(prg,j,8))for n,i,j in hits]))
 cf=json.loads((ROOT/'build/cf-music-1213/census.json').read_bytes())
 result['Contra_Force_existing_original_census']={k:cf[k]for k in ('static_audio_code_bytes','executed_code_bytes','sampled_noncode_bytes','sampled_read_union_bytes','DPCM_source_bytes','DPCM_source_ranges')}
 result['Contra_Force_existing_original_census']['input_receipt_SHA256']=H((ROOT/'build/cf-music-1213/census.json').read_bytes())
 # Bind observed parser instructions directly to supplied PRG bytes. These
 # incompatible branch/command roots rule out an unmodified data substitution.
 parser_specs=[('Getsu Fuuma Den (Japan).nes',0x535,30,'E8/E9/EA/EB/EC/ED explicit command comparisons; score pointer AA'),
 ('Castlevania (USA).nes',0x62e,30,'E8/E9/EA then high-nibble E0 command family; score pointer BA'),
 ('Contra Force (USA).nes',0x12a9e,30,'10/DF/D0 thresholds; score pointer E0'),
 ("Castlevania III - Dracula's Curse (USA).nes",0x30005,30,'FF terminator then C0 high-nibble dispatcher; score pointer E0')]
 result['parser_fingerprints']=[]
 for name,pc,n,note in parser_specs:
  raw,prg=load(name)
  result['parser_fingerprints'].append(dict(source=name,source_SHA256=H(raw),PRG_offset=pc,bytes=prg[pc:pc+n].hex(),observation=note))
 result['conclusion']=dict(data_only_substitution_qualified=False,
  smallest_next_investigation='Getsu -> existing CV1 interpreter: closest early-Konami parser, but explicit EB/EC/ED and state/instrument differences need a source-semantics translator or small driver extension. No authentic equivalence is proved.',
  smallest_measured_native_path='Contra Force: relocate measured 3257-byte annotated code closure plus original scores and 598 sampled DPCM bytes; one driver serves Burns/Smith/Iron/Beans. Full RAM/APU recurrence and complete sample census remain required.',
  CV3='Own later banked score interpreter; pitch table matches are not score compatibility. USA source is ordinary NES APU/MMC5 cartridge, no Japanese VRC6 music conversion is implicated.',
  limitations='Literal screen is not semantic equivalence. No exact storage grant, new score translator, native relocation, playback, host or Mesen qualification.')
 result['recipe_SHA256']=H(Path(__file__).read_bytes())
 OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
 for row in result['comparisons']:print(row['donor'],row['reference'],[(r['bytes'],hex(r['donor_PRG_offset']),hex(r['reference_PRG_offset']))for r in row['matches'][:3]])
 print('CF_CENSUS',result['Contra_Force_existing_original_census'])

if __name__=='__main__':main()
