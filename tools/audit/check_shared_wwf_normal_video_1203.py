"""Actual native NMI video CFG/store-domain supplement; no CPU matrix.

AudioUpdate is an explicit external obligation. Native video calls own
lowFE, fixedE, C93 via9FF6 then its C116 fallback, and A62 only via CHR publication.
No reference-only opcode inference or linear scan across data is used.
"""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path

import profile_current_cpu_pages_1130 as P

H=lambda data:sha256(data).hexdigest()
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
STORES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')


def qualify(raw,candidate=None):
 raw=bytes(raw);off=lambda b,pc:16+(b&127)*8192+(pc&8191)
 def get(b,pc,n):return raw[off(b,pc):off(b,pc)+n]
 # These actual fixed gateway instructions establish the only two variable
 # PRG-window ownerships traversed below. No general A/C map is assumed.
 assert get(126,0x9ff6,9)==bytes.fromhex('a9dd8d16514c0edfea')
 nmi=int.from_bytes(get(127,0xfffa,2),'little');assert nmi==0xe33c,hex(nmi)
 for pc in(0xe375,0xe3fa):assert get(127,pc,3)==bytes.fromhex('205df0')
 start=(127,nmi);queue=deque([start]);seen={};writers=[];calls=[];audio=[];returns=[]
 def locate(pc,cbank=None):
  if 0x8000<=pc<0xa000:return 126,pc
  if 0xa000<=pc<0xc000:
   return 62,pc
  if 0xc000<=pc<0xe000:
   return(cbank if cbank is not None else 93 if pc>=0xdf00 else 116),pc
  assert 0xe000<=pc<=0xffff,('Non-ROM video target',hex(pc))
  return 127,pc
 def add(pc,origin=None):
  key=locate(pc&65535,origin)
  if key not in seen:queue.append(key)
 while queue:
  b,pc=queue.popleft()
  if(b,pc)in seen:continue
  op=get(b,pc,1)[0];mn,mode=P.N.NesMPU.disassemble[op]
  assert mn not in('???','BRK')and mode in SIZES,('Unsupported video opcode',b,hex(pc),hex(op),mn,mode)
  n=SIZES[mode];code=get(b,pc,n);assert len(code)==n
  operand=int.from_bytes(code[1:],'little')if n>1 else None
  seen[b,pc]=(mn,mode,code.hex())
  cb=b if 0xc000<=pc<0xe000 else None
  if mn in STORES and mode!='acc':
   assert mode not in('inx','iny','ind'),('Indirect native-video writer',b,hex(pc),mn,mode,operand)
   dom=range(256)if mode in('zpx','zpy')else range(operand,operand+(256 if mode in('abx','aby')else 1))
   targets=[v&65535 for v in dom]
   oam=[v for v in targets if v<0x2000 and 0x200<=(v&0x7ff)<0x300]
   assert not oam,('Native video OAM writer',b,hex(pc),mn,mode,operand,oam[:8])
   writers.append(dict(bank=b,PC=f'{pc:04X}',op=mn,mode=mode,operand=operand))
  if mn in('RTS','RTI'):continue
  if mn=='JMP':
   assert mode=='abs',('Indirect native-video jump',b,hex(pc),operand)
   if operand==0x80c5:
    # The current direct-palette gateway's fallback emits a real C116
    # return word, then uses the fixed STA5116/RTS physical mapper tail.
    # A plain stackless CFG would otherwise omit CD28 and its callees.
    emitted=get(b,pc-8,11)
    assert emitted[0]==emitted[3]==emitted[6]==0xa9 and emitted[2]==emitted[5]==0x48 and emitted[8:]==bytes.fromhex('4cc580'),(b,hex(pc),emitted.hex())
    mapped=emitted[7]&127;target=((emitted[1]<<8)|emitted[4])+1
    assert emitted[7]&128 and 0xc000<=target<0xe000,(b,hex(pc),mapped,hex(target))
    assert get(126,0x80c5,4)==bytes.fromhex('8d165160')
    returns.append(dict(bank=b,PC=f'{pc:04X}',mapped_C=mapped,return_PC=f'{target:04X}',emitter=emitted.hex()))
    queue.append((mapped,target))
   add(operand,cb);continue
  if mn=='JSR':
   if(b,pc)in((127,0xe375),(127,0xe3fa)):
    audio.append((b,pc,operand))
   else:
    assert not(cb is not None and cb!=116 and operand in(0x8082,0x8044)),('Must mapC116 before native VRAM copy',b,hex(pc))
    calls.append((b,pc,operand));add(operand,cb)
   add(pc+n,cb);continue
  if mode=='rel':add(pc+2+(code[1]-256 if code[1]&128 else code[1]),cb)
  add(pc+n,cb)
  assert len(seen)<5000,'Bounded actual video CFG'
 # Fixed E variants used by the retained source DMC owner are byte-exact
 # for every instruction consumed by this video graph.
 for bank in(119,120,125,127):
  for(b,pc),(mn,mode,encoded)in seen.items():
   if b==127:assert get(bank,pc,len(bytes.fromhex(encoded))).hex()==encoded,(bank,hex(pc))
 if candidate is not None:
  for b,pc in seen:
   at=off(b,pc);n=len(bytes.fromhex(seen[b,pc][2]));assert bytes(candidate)[at:at+n]==raw[at:at+n]
 # Close the only places where the simple graph drops a C context while
 # traversing fixed/low code. Every external entry into native VRAM work
 # comes from the C116 owner; native/fast-copy work never remaps C.
 cross_C=[];vram_entries=[]
 def vram_region(bank,pc):return bank==126 and 0x8044<=pc<0x8092 or bank==127 and 0xe058<=pc<0xe066
 assert get(127,0xe058,14)==bytes.fromhex('900ba9e08500a90785014c828060'),'Native fixed palette-flush relay'
 for(b,pc),(mn,mode,encoded)in seen.items():
  code=bytes.fromhex(encoded);n=len(code)
  direct=int.from_bytes(code[1:],'little')if n==3 else None
  if mn in('JSR','JMP')and mode=='abs'and 0xc000<=direct<0xe000 and not 0xc000<=pc<0xe000:
   cross_C.append((b,pc,mn,direct))
  targets=[]
  if mn in('RTS','RTI'):pass
  elif mn=='JMP':targets=[direct]
  elif mn=='JSR':targets=[direct,pc+n]
  elif mode=='rel':targets=[pc+2+(code[1]-256 if code[1]&128 else code[1]),pc+n]
  else:targets=[pc+n]
  for target in targets:
   target_region=0x8044<=target<0x8092 or 0xe058<=target<0xe066
   if target_region and not vram_region(b,pc):
    assert b==116 and mn in('JSR','JMP'),('Non-C116 native VRAM entry',b,hex(pc),mn,hex(target))
    assert target==0x8082 if mn=='JSR'else target in(0x8076,0xe058),('Unexpected VRAM interior transfer',b,hex(pc),mn,hex(target))
    vram_entries.append((b,pc,mn,target))
  if mn in STORES and direct==0x5116:
   assert not(vram_region(b,pc)or b==116 and 0xc999<=pc<0xc9fc),'VRAM path remaps C'
 assert sorted(cross_C)==[(126,0x806b,'JMP',0xc999),(126,0x9ffb,'JMP',0xdf0e)],cross_C
 assert get(126,0x809e,14)==bytes.fromhex('a9be8d1551203da0aa688d15518a'),'Actual BE publication map/restore bridge'
 return dict(passed=True,source_CPU_only=True,Mesen=False,input_SHA256=H(raw),
  reached_official_instruction_heads=len(seen),writer_heads=len(writers),indirect_writers=0,OAM_RAM_targets=0,
  mapper_owned_video_windows=dict(low=126,fixedE_aliases=[119,120,125,127],temporaryC=[70,93,116,117],publisherA=62),
  cross_window_C_transfers=cross_C,native_VRAM_incoming_contexts=vram_entries,
  VRAM_no_C_remap_and_all_external_entries_C116=True,
  calls=calls,constructed_C_map_returns=returns,external_AudioUpdate_calls=audio,writers=writers,
  instruction_graph_SHA256=H(json.dumps(sorted((b,pc,*v)for(b,pc),v in seen.items()),separators=(',',':')).encode()),
  opcode_banks_SHA256={str(b):H(raw[16+b*8192:16+(b+1)*8192])for b in sorted({p[0]for p in seen}|{119,120,125})},
  limits=['AudioUpdate and its reachable native/imported driver writers are a separate source proof.',
   'Initialized source command/pointer domains and original non-overflow/non-nested stack contract; no arbitrary corrupted mapper/control pointers.',
   '4014 DMA reads native0200..02FF into hardware OAM; it does not store that CPU shadow page.'],
  source_SHA256=H(Path(__file__).read_bytes()),output_files=0)


if __name__=='__main__':
 print('WWF_NATIVE_VIDEO '+json.dumps(qualify(ROM.read_bytes()),separators=(',',':')),flush=True)
