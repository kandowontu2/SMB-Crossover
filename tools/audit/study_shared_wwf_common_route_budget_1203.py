"""Rejected common-route byte ledger; no image, transform, or writer.

This assembles a virtual worker only to count a concrete guarded three-field
route. A000 below is not a lease. Current duplicate arrays and old factoring
studies do not constitute complete entry/reader/interrupt ownership proofs.
"""
from hashlib import sha256
from pathlib import Path

import prince_private_first_1129 as Asm
import compose_shared_fc_key_lookup_1130 as Key
import compose_shared_nr_public_tail_1130 as Nr

H=lambda b:sha256(b).hexdigest()
PARENT='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
SOURCE='''cmp #29
bne Slow
cpx #3
bcs Slow
lda $01fa
cmp #$84
beq Slow
lda $5fe8
and #7
cmp #6
bcs Slow
lda Lo,x
sta $016c
lda Hi,x
sta $016d
lda #$e0
sta $0162
jmp $a824
Slow:
jmp $a52b
Lo:
.byte $e6,$f1,$47
Hi:
.byte $b2,$b3,$b5
'''


def qualify(raw):
 raw=bytes(raw);assert H(raw)==PARENT
 get=lambda tag,pc,n:raw[16+(tag&127)*8192+(pc&8191):16+(tag&127)*8192+(pc&8191)+n]
 # Accepted-key callback selection, raw41 admission and published WWF
 # target triples stay source obligations of any future implementation.
 assert get(0xfc,0xa716,15)==bytes.fromhex('ad0260c929f0034c24a84cc7a8eaea')
 # Both29 and37 take this same high-owner branch with C1 before the
 # unchanged return-checksum decoder. That decoder identifies the caller
 # field, not the selected owner, and never inspects FmGroups5FE8.
 assert get(0xfc,0xa1cc,11)==bytes.fromhex('ad0260c9149012c91bb00b')
 assert get(0xfc,0xa1e2,3)==bytes.fromhex('4cfba4')
 assert get(0xe0,0xb7dc,9)==bytes.fromhex('e6b2e0f1b3e047b5e0')
 assert get(0xe0,0xb639,13)==bytes.fromhex('ade85f2907c906b00238601860')
 assert get(0xfc,0xa4fb,104)==Key.program()['images']['CORE']
 assert get(0xfc,0xa824,10)==Key.program()['images']['TAIL']
 # Worker enters only after original A716 LDA/CMP41, so A is Selected.
 data_labels=dict(Lo=0xa02f,Hi=0xa032)
 code,labels=Asm.Pipe.Cold.Lift.assemble(SOURCE.split('Lo:\n',1)[0],data_labels,0xa000)
 assert len(code)==47
 code+=bytes.fromhex('e6f147b2b3b5');labels.update(data_labels)
 assert len(code)==53
 assert labels['Lo']==0xa02f and labels['Hi']==0xa032
 duplicate_groups=((0xa105,(0xa2ea,0xa372,0xa434,0xa495,0xa4f6)),
                   (0xa666,(0xa6c9,)),(0xa66b,(0xa6ce,)))
 arrays=[]
 for retained,duplicates in duplicate_groups:
  original=get(0xfc,retained,5)
  for pc in duplicates:
   assert get(0xfc,pc,5)==original
   arrays.append(dict(retained=f'{retained:04X}',duplicate=f'{pc:04X}',bytes=5))
 # All direct five-element consumers seen by this local schema use the
 # same table loader. This is not a global indirect-reader closure.
 consumers=[]
 for call in Nr.CALLERS:
  body=get(0xfc,call+3,21)
  assert body[0]==body[6]==body[12]==0xb9
  for delta in (0,6,12):
   table=int.from_bytes(body[delta+1:delta+3],'little')
   if any(table==pc for retained,duplicates in duplicate_groups for pc in duplicates):
    consumers.append(dict(PC=f'{call+3+delta:04X}',table=f'{table:04X}'))
 return dict(passed_byte_count=True,qualified=False,parent_SHA256=H(raw),
  scope='Read-only rejected byte ledger; virtual worker, no target allocation or candidate.',
  common_entry='FC:A716 after original full checksum/key membership; retain raw41.',
  admitted_fields={0:'E0:B2E6 Movement',1:'E0:B3F1 Graphics',2:'E0:B547 Draw'},
  guards=['Selected29','accepted key index X<3','01FA !=84','(5FE8&7)<6'],
  key_admission=dict(owner_not_implied='Selected29 and37 share exactly the high-owner A1CC branch/C1 and the same per-caller checksum. A716 only separates41.',
   low3_not_implied='A1CC high-owner branch and unchanged checksum decoder do not read5FE8. Valid field keys0/1/2 exist independently of all256flag bytes, including low3=6/7 rejected later by E0:B639.',
   corruption='Intentional invalid-key BRK and every original lookup/failure path remain outside the proposed hook and unchanged.'),
  worker=dict(virtual_origin='A000 NOT A LEASE',bytes=len(code),hex=code.hex(),labels=labels,
   tables=6,source=SOURCE),
  candidate_constructed=False,ROM_copies=0,output_files=0,
  available_if_all_funding_proofs_pass=dict(exact_duplicate_arrays=35,
   PublicTail_reflow=2,Reset_admission_reflow=4,total=41),
  deficit_before_fragmentation=12,
  array_groups=arrays,indexed_schema_consumers=consumers,
  reflow_contract='PublicTail publishes CF into0162; A824 becomes the common10B register/stack restore ending JMP FE2F. Existing internal math-entry edges must follow PublicTail. Reset XOR22 admission retains exactly20/21/23 and restores original A/P. Neither reflow is qualified here.',
  rejection='The53B worker exceeds the41B preliminary owned-data/reflow budget by12B even before branch/linker fragmentation. No additional live emitter is leased.',
  pending=['Complete reader/entry closure for moved arrays and code',
   'All A/P/X/Y/SMC/live-stack and checksum-origin equivalence',
   'Full old route admission/retirement and unchanged owning entry contracts',
   'IRQ/NMI and exact removed mapper transaction lifetime',
   'Real assembled placement and whole Main net measurement'],
  source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,Asm.__file__,Key.__file__,Nr.__file__)})


if __name__=='__main__':
 import json
 print('WWF_COMMON_ROUTE_BUDGET '+json.dumps(qualify(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()),separators=(',',':')),flush=True)
