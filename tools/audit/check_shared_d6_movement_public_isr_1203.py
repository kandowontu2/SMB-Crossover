"""Retained named A73D source-API IRQ/normal-NMI complement.

These are canonical public-call fixtures on genuine post-Main worlds, not
advertised as naturally observed A73D calls. No ND, Main marker, owner or
header is forced. The busy-Main matrix is a separate immutable helper.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_d6_movement_isr_1203 as Core

Q,T,C,Clone=Core.Q,Core.T,Core.C,Core.Clone
H=lambda b:sha256(b).hexdigest()
CORE_PIN='e7cc9b7366ddef76e1927aa6248fd69e71d9603ff910eb779d0af0d46c1b0ea0'
NAMES=('SONIC','PRINCE PERSIA','EXCITEBIKE')


class CPU(Core.CPU):
 def step(self):
  m=self.memory
  if getattr(m,'d6_API_target',None)==T.point(self)and getattr(m,'d6_API_seed',None)is None:
   m.d6_API_seed=Clone.clone(self)
  return super().step()


def capture(raw,name):
 memory=T.Q.P.start(raw,name)
 for _ in range(4):T.B.main_step(memory,0,T.Trace())
 assert list.__getitem__(memory,0x139)==0,('Actual post-Main normal-ready state',name)
 assert T.W.address(memory.bundle,'CdCameraMovementAdmission')==0xa73d
 assert (T.W.location(memory.bundle,'CdCameraMovementAdmission')-16)//8192==0x56
 Core.reset(memory);memory.d6_API_target=(0xd6,0xa73d);memory.d6_API_seed=None
 T.N.invoke(memory,'CdCameraMovementAdmission',a=T.N.get(memory,'SelectedCharacter'))
 seed=memory.d6_API_seed;assert seed is not None and seed.pc==0xa73d
 assert list.__getitem__(seed.memory,0x139)==0
 return seed,(0x5b00,224)


def qualify(raw,name='SONIC',limit=None):
 assert H(Path(Core.__file__).read_bytes())==CORE_PIN
 bindings=Core.protocol();image=C.compose(raw)
 bridge=bytes.fromhex('ad450148a9be8d1551203da0aa688d15518a')
 assert raw[C.OFF(0xfe,0x809a):C.OFF(0xfe,0x809a)+len(bridge)]==bridge
 source=Path('src/mmc5.s');text=source.read_text()
 part=text.split('StartPublication:\n',1)[1].split('::DwResidentGraphicsSelector:',1)[0]
 assert all(s in part for s in('lda CurrentBank','pha','sta MMC5_PRG_BANK_A','jsr X5PublishChr','tax','pla','txa'))
 with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.W,'ControllerBus',Core.Bus),\
      patch.dict(Core.Engine.RESTORES,{(0xfe,0x80a8):'3da0aa688d1551'}):
  seed,api_stop=capture(raw,name);old,oldpoints,_=Core.trace(seed,raw);new,_,cuts=Core.trace(seed,image)
  Core.endpoint((old,new),(name,'Uninterrupted retained A73D API'))
  chosen=cuts if limit is None else cuts[:limit]
  counts=Counter();dead=set();pending=set();witness=[]
  for cut in chosen:
   reference,why=Core.reference(cut,oldpoints,seed)
   witness.append(dict(candidate_PC=cut[0],original_PC=T.point(reference),original_SP=reference.sp,candidate_SP=cut[3].sp,target=cut[2].hex(),reference=why))
   for kind in('irq','nmi'):
    if kind=='irq'and(reference.p|cut[3].p)&4:counts['masked_irq']+=1;continue
    pair=[Clone.clone(reference,raw),Clone.clone(cut[3],image)]
    for c in pair:
     T.clear(c.memory);c.memory.side_vector_interval=None
     if c.memory.d6_pending is None:
      c.memory.d6_pending=dict(start=0,entry=(0xd6,0xa73d),owner=list.__getitem__(seed.memory,0x6002),stop=Q.callback_stop(seed))
     assert list.__getitem__(c.memory,0x139)==0,('Do not manufacture normal readiness',name,T.point(c))
     Core.Engine.interrupt(c,kind);Core.run(c,Q.callback_stop(seed))
    Core.endpoint(pair,(name,kind,cut[0],'Retained A73D callback'))
    d,u=Core.lifetime(pair,api_stop,(name,kind,cut[0],'Canonical API outer return and next genuine Main'))
    dead.update(d);pending.update(u);counts[kind]+=1
 return dict(passed=True,qualification_complete=limit is None,name=name,entry=[0xd6,0xa73d],
  source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
  actual_NmiDisable=0,source_API_fixture=True,genuine_natural_incoming_call_claim=False,
  no_ND_Main_marker_owner_header_mutation=True,available_cuts=len(cuts),tested_cuts=len(chosen),
  vectors=dict(counts),phase_witnesses=witness,retired_cells=sorted(dead),remaining_unread=sorted(pending),
  all_native0100_017A_liveframes_private_AXYP_SMC_and_ordered_IO_exact=True,
  complete_outer_API_then_following_normal_NMI_and_Main=True,
  extra_own_A_restore=dict(tag=0xfe,PC=0x80a8,bridge_PC=0x809a,bytes=bridge.hex(),source='src/mmc5.s',source_SHA256=H(source.read_bytes()),
   contract='Exact CurrentBank0145/PHA/mapBE/JSR/PLA/STA5115 bridge; actual restore value must equal interrupted logicalA, and no later ISR read of that A view is allowed.'),
  endpoint_P_masks=[],private_footer_masks=[],mapper_port_masks=[],executed_ISR_core_SHA256=CORE_PIN,
  bindings={**bindings,'src/mmc5.s':H(source.read_bytes()),Path(__file__).resolve().relative_to(Q.ROOT).as_posix():H(Path(__file__).read_bytes())})


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--name',default='SONIC');ap.add_argument('--limit',type=int);args=ap.parse_args()
 Core.ctypes.windll.kernel32.GetCurrentProcess.restype=Core.ctypes.c_void_p
 Core.ctypes.windll.kernel32.SetPriorityClass.argtypes=(Core.ctypes.c_void_p,Core.ctypes.c_ulong)
 assert Core.ctypes.windll.kernel32.SetPriorityClass(Core.ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 print('D6_PUBLIC_ISR '+json.dumps(qualify(Q.parent(),args.name,args.limit),separators=(',',':')),flush=True)
