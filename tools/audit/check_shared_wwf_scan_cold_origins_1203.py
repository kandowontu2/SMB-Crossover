"""One real cold/menu/Start PPUDATA-buffer physical-origin witness.

The read-only observer follows the exact retained peripheral model's delayed
PPUDATA buffer. Every interleaved hardware event must match. A differing read
is accepted only at the same actual physical CHR byte of the declared165B
code extent, with each returned value checked against its own complete ROM.
No RAM/flags/model behavior is changed. No output/ROM/emulator API.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_scan_used_1203 as Q

T=Q.T
H=lambda x:sha256(x).hexdigest()


class OriginBus(T.AuditBus):
 def __init__(self,*a,**kw):
  self.origin_buffer=('initial',0);self.origin_events=[]
  super().__init__(*a,**kw)
  self.origin_initial=(self.ppu_addr,self.toggle,self.buffer,self.ppuctrl,
   tuple(self.chr_latches),self.lastset,self.upper,H(self.vram))
 def __getitem__(self,key):
  if key==0x2007:
   at=self.ppu_addr
   if at<8192:
    slot=at//1024;slot=8+slot%4 if self.lastset else slot
    physical=self.chr_latches[slot]
    fetched=('CHR',1048592+1024*physical+(at&1023))
   else:fetched=('VRAM',at)
   returned=fetched if at>=0x3f00 else self.origin_buffer
   value=super().__getitem__(key)
   self.origin_buffer=fetched
   self.origin_events.append(('read',key,value,returned,fetched))
   return value
  value=super().__getitem__(key)
  if isinstance(key,int)and T.J.io(key):self.origin_events.append(('read',key,value,None,None))
  return value
 def __setitem__(self,key,value):
  if isinstance(key,int)and T.J.io(key):self.origin_events.append(('write',key,value&255,None,None))
  return super().__setitem__(key,value)


def qualify(raw,candidate=None):
 assert H(raw)==Q.C.PARENT
 image=Q.C.compose(raw)
 if candidate is not None:assert bytes(candidate)==image
 with T.context(),patch.object(T.W,'ControllerBus',OriginBus):
  models=[T.Q.P.start(blob,'HULK HOGAN')for blob in(raw,image)]
 assert models[0].origin_initial==models[1].origin_initial
 assert Q.normal_state(models[0],raw,image)==Q.normal_state(models[1],raw,image)
 old,new=(m.origin_events for m in models)
 assert len(old)==len(new),('interleaved event count',len(old),len(new))
 chr_at=Q.C.Prior.CHR+649*1024+(Q.C.START&1023)
 changed=Counter();kinds=Counter();reads=0
 for index,(a,z)in enumerate(zip(old,new)):
  assert a[:2]==z[:2]and a[3:]==z[3:],('hardware/origin phase',index,a,z)
  kinds[a[0],a[1]]+=1
  if a[0]=='read'and a[1]==0x2007:
   reads+=1;origin=a[3]
   if origin[0]=='CHR':
    at=origin[1]
    assert (a[2],z[2])==(raw[at],image[at]),('actual physical returned byte',index,origin,a,z)
   if a[2]!=z[2]:
    assert origin[0]=='CHR'and chr_at<=origin[1]<chr_at+165,('undeclared changed physical byte',index,a,z)
    changed[origin[1]]+=1
  else:assert a[2]==z[2],('other literal hardware event',index,a,z)
 expected={at for at in range(chr_at,chr_at+165)if raw[at]!=image[at]}
 assert set(changed)==expected,('every declared code byte observed',set(changed)^expected)
 assert set(changed.values())<={1,2}and len(set(changed.values()))==1
 assert models[0].ram[2][0x1f20:0x1fc5]==Q.C.Prior.program()[0]
 assert models[1].ram[2][0x1f20:0x1fc5]==Q.C.program()['code']
 return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
  actual_controller_cold_menu_Start=True,initial_PPU_and_buffer_state_exact=True,
  interleaved_hardware_events=len(old),PPUDATA_reads=reads,
  changed_return_count=sum(changed.values()),changed_physical_bytes=len(changed),
  read_multiplicity=sorted(set(changed.values())),
  exact_declared_CHR_extent=[chr_at,chr_at+165],
  changed_origins_SHA256=H(repr(sorted(changed.items())).encode()),
  buffered_read_same_physical_origin_and_exact_each_ROM_value=True,
  all_other_interleaved_hardware_values_and_orders_exact=True,
  actual_loaded_C2_and_normalized_application_endpoint_exact=True,
  limits='Source-model physical-origin witness foronegenuineHogancold path; otherroles cold/Main stages compare identicalinitializedstate/hardwarepublications/readaddresses andexactuniformdeclaredbytedeltas. No hardwaretiming/native claim.',
  source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,Q.__file__,Q.C.__file__,T.__file__,T.J.__file__,Q.ROOT/'tools/audit/arthur_cache_host_controls_v1.py')})
