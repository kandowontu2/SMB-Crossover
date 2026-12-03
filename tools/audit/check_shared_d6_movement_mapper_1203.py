"""Exact retained D6 mapper/SFC source witness; no CPU matrix or writer."""
from hashlib import sha256
from pathlib import Path

import check_shared_d6_movement_isr_1203 as I

Q,T,C=I.Q,I.T,I.C
H=lambda b:sha256(b).hexdigest()


def qualify(raw,candidate=None):
 assert H(raw)==C.PARENT
 image=C.compose(raw)
 if candidate is not None:assert bytes(candidate)==image
 I.protocol();bundle=T.W.Symbols.bundle()
 assert T.W.address(bundle,'FarCallCommon')==0x15a
 assert T.W.address(bundle,'FarcallJmpTarget_SMC')==0x16b
 at=T.W.location(bundle,'FarCallCommon')
 template=bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
 assert raw[at:at+33]==image[at:at+33]==template
 assert template[0xc:0xf]==template[0x1b:0x1e]==bytes.fromhex('8d1551')
 assert template[9:12]==template[0x18:0x1b]==bytes.fromhex('8d4501')
 p=C.program();emitter=p['chunks'][0xa614][0xc:36]
 assert emitter==bytes.fromhex('b938a68d6c01b93ea68d6d01b97fa78d620168a8284c5d01')
 assert p['tables']==dict(low='b0b252008c20',high='a0a0a3b4b0b4',bank='ddd1d7d5c1d4')
 source=Path('src/mmc5.s');text=source.read_text()
 expected='''FarCallCommon:
  SMC_StoreValue NextBank, a
  lda CurrentBank
  pha
    SMC NextBank, { lda #SMC_Value }
    sta CurrentBank
    BankPRGA a
    SMC SafecallA, { lda #SMC_Value }
    SMC FarcallJmpTarget, { jsr SMC_AbsAdr }
    SMC_StoreValue SafereturnA, a
  pla
  sta CurrentBank
  BankPRGA a
  SMC SafereturnA, { lda #SMC_Value }
  rts'''
 assert expected in text
 return dict(passed=True,source_CPU_only=True,Mesen=False,CPU_vectors_replayed=0,
  parent_SHA256=H(raw),candidate_SHA256=H(image),
  actual_template=dict(ROM_offset=at,bytes=template.hex(),runtime_PC=0x15a,bytes_count=33),
  source_writer_heads=dict(forward_own_A_shadow=0x163,forward_hardware_5115=0x166,
   return_own_A_shadow=0x172,return_hardware_5115=0x175),
  new_emitter_bytes=emitter.hex(),new_emitter_target_bank_store=0x162,new_existing_SFC_entry=0x15d,
  exact_route_transaction_contract=dict(old_prefix=[0xdd,0xfc,0xcf,0xc1],new_prefix=[0xc1],
   old_suffix=[0xcf,0xd6],new_suffix=[0xd6],
   removed='Three leading typed SFC forward mappings and the CF return mapping; every other foreground hardware transaction remains ordered and literal.'),
  interrupted_vector_contract='Only bound source-PC own-A restores whose actual restored value equals the interrupted logicalCurrentBank are symbolic. Each signature is checked at execution; no ISR read of the restored interrupted A view is admitted. All other vector and foreground ports, C/E/lower maps, PPU/OAM, native0100..017A,33SMCs, true live frames and full privateRAM are strict.',
  C1_bookkeeping='The complete unchanged C1 bank is guarded by the composer. Its incoming target, A/X/Y/P and common caller payload were separately qualified by the finite prefix; current+nextMain/IRQ/NMI verify every mutable native/private bookkeeping byte without an AShadow/footer allowance.',
  legacy_restore_counter_precision='Core stage interrupted_own_A_restore_sites is collected after lifetime continuation and therefore describes the latest retained restore list, not an injected-vector-only frequency. Actual injected vector equality and every restore signature/value/read-guard are checked before the lifetime continuation; this field is not used as a frequency assertion.',
  bindings={**I.protocol(),Path(__file__).resolve().relative_to(Q.ROOT).as_posix():H(Path(__file__).read_bytes()),
   'src/mmc5.s':H(source.read_bytes()),Path(I.__file__).resolve().relative_to(Q.ROOT).as_posix():H(Path(I.__file__).read_bytes()),
   Path(I.Engine.__file__).resolve().relative_to(Q.ROOT).as_posix():H(Path(I.Engine.__file__).read_bytes())})


qualify_mapper=qualify
