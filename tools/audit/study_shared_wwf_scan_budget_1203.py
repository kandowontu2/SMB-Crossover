"""Unqualified Scan-only size study; no image transform or candidate.

Requires a source-proved completed rotated DrawAll span. Paint still visits
all64 physical slots. Private Core A/Y/P and transient write ordering are
not promised equivalent by this byte ledger; its owning saved-frame caller
and all interrupt consumers must be closed before any runtime proposal.
"""
from hashlib import sha256
from pathlib import Path
import json

import compose_shared_wwf_oam_tag_skip_1202 as Late

H=lambda q:sha256(q).hexdigest()


def program():
 source=Late.SOURCE
 old=''' sta $deb4
 jsr $decb
 lda #0
 sta $deb7
 ldx #0
Scan:
'''
 new=''' sta $deb4
 sta $deb7
 jsr $decb
 lda $6c0a
 lsr a
 lsr a
 tay
 beq ScanDone
 ldx $6c08
Scan:
'''
 assert source.count(old)==1;source=source.replace(old,new,1)
 old=''' and #$18
 cmp #8
 beq OwnPart
 cmp #16
 bne ScanNext
 lda #2
 bne Visible
OwnPart:
 lda #1
Visible:
'''
 new=''' and #$18
 beq ScanNext
 cmp #$18
 beq ScanNext
 lsr a
 lsr a
 lsr a
'''
 assert source.count(old)==1;source=source.replace(old,new,1)
 old=''' bne Scan
 lda #2
'''
 new=''' dey
 bne Scan
ScanDone:
 lda #2
'''
 assert source.count(old)==1;source=source.replace(old,new,1)
 old=''' and #1
 beq SetChoice
 lda #1
 bne SetChoice
'''
 new=''' and #1
 bpl SetChoice
'''
 assert source.count(old)==1;source=source.replace(old,new,1)
 code,labels=Late.Assembly.Asm.assemble(source,Late.START)
 assert len(code)==164 and len(Late.program()[0])==165
 return dict(qualified=False,assembled_size=len(code),existing_owned_size=165,spare=1,
  code_SHA256=H(code),labels=labels,source=source,
  writes_or_reads_no_new_RAM=True,Paint_still64=True,
  existing_state_inputs=['RgOamUsed6C0A logical bytes divisible4','RgOamRotation6C08','GuestOamRotationActive must be1 from completedDrawAll'],
  funding_bytes=dict(move_Visible_zero_before_restore=2,compact_Scan_classification=5,
   AND1_BPL_choice=4,subtotal=11,additional_bounded_Scan_control=10),
  pending=['All genuine LateCore EpochA7 entries follow the completed DrawAll span publication',
   'All visible OAM outside the rotated used logical interval is excluded by producer/allocator closure',
   'No source-valid public/direct callback enters the narrow path with stale used/rotation fields',
   'Saved-frame caller dominates internal A/Y/P differences and no IRQ/NMI consumer observes reordered Visible updates',
   'Full byte/reader/branch ingress and downstream caller return equivalence',
   'Actual sparse/full/occupied Main net costs; no gain claimed by this size-only study'],
  candidate_constructed=False,ROM_copies=0,output_files=0,
  source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,Late.__file__)})


def measure_core(seed):
 """Two captured instruction views, not full images or callback proof."""
 import check_shared_empty_sfx_mix_1202 as T
 import check_shared_header_pair_1130 as Clone
 spec=program();new,_=Late.Assembly.Asm.assemble(spec['source'],Late.START)
 new=new.ljust(165,b'\xea');old=Late.program()[0]
 assert T.point(seed)==(2,Late.START)
 pair=[Clone.clone(seed),Clone.clone(seed)]
 pair[1].memory.ram[2][0x1f20:0x1fc5]=new
 pair[1].memory.raw_page(2,2)
 stop=(list.__getitem__(seed.memory,0x101+seed.sp)+256*list.__getitem__(seed.memory,0x102+seed.sp)+1,(seed.sp+2)&255)
 cycles=[]
 for cpu in pair:
  begin=cpu.processorCycles;T.execute(cpu,stop,bound=10000)
  cycles.append(cpu.processorCycles-begin)
 states=[]
 for cpu,expected in zip(pair,(old,new)):
  state=list(T.J.state(cpu.memory));ram=[bytearray(q)for q in state[3]]
  assert ram[2][0x1f20:0x1fc5]==expected
  ram[2][0x1f20:0x1fc5]=old;state[3]=tuple(map(bytes,ram));states.append(tuple(state))
 assert states[0]==states[1],('captured Core app state differs',cycles)
 assert T.peek(pair[0].memory,0x100,0x17b)==T.peek(pair[1].memory,0x100,0x17b)
 return dict(counterfactual_instruction_view_only=True,candidate_constructed=False,
  old_cycles=cycles[0],new_cycles=cycles[1],saved=cycles[0]-cycles[1],
  old_AXYP_SP_PC=T.regs(pair[0]),new_AXYP_SP_PC=T.regs(pair[1]),
  required_app_OAM_palette_queue_and_native0100_017A_exact=True,
  only_code_view_normalized=True,
  no_complete_callback_or_Main_or_ISR_equivalence_claim=True)


def visibility_consumers(raw):
 """Existing exact-code graph supplement, not interrupt CPU equivalence."""
 import check_shared_wwf_proxy_consumers_1203 as Consumers
 P=Consumers.Prior
 fields={0x1eb4,0x1eb7}
 def scan(rows):
  hits=[];indirect=[]
  for bank,pc,mn,mode,at in rows:
   if mn not in Consumers.MEMORY or mode in('imp','acc','imm','rel'):continue
   if mode in('inx','iny','ind'):
    indirect.append((bank,pc,mn,mode,at));continue
   for target in P.domain(mode,at):
    if target>=0x8000 and target&8191 in fields:hits.append((bank,pc,mn,mode,at,target))
  return hits,indirect
 audio,ap=Consumers.Graph.graph(Consumers.Native,raw,'heads',29);ah=audio.pop('_heads')
 audio_hits,audio_ind=scan((29 if 0xa000<=pc<0xc000 else 126 if pc<0xa000 else 127,
  pc,mn,mode,at)for pc,(op,mn,mode,at)in ah.items())
 assert not audio_hits and not audio_ind,(audio_hits,audio_ind)
 imported,imported_proof=Consumers.Extent.reconstruct(raw)
 imported_hits,imported_ind=scan((1,q['pc'],q['op'],q['mode'],q['operand'])for q in imported['instructions'])
 assert not imported_hits and imported_ind==[(1,0xa6dc,'LDA','iny',3)]
 extent=Consumers.Extent.qualify(raw)
 kernel=Consumers.Imported.C.packet(raw)[2]
 publish=bytes.fromhex('a9018d45018d1551')
 assert kernel.count(publish)==1 and 0xc000+kernel.index(publish)==0xde2e
 video,vp=Consumers.Graph.graph(Consumers.Video,raw,'seen');vh=video.pop('_heads')
 video_hits,video_ind=scan((bank,pc,mn,mode,int.from_bytes(bytes.fromhex(encoded)[1:],'little'))
  for(bank,pc),(mn,mode,encoded)in vh.items())
 assert not video_hits,video_hits
 assert len(video_ind)==13 and all(row[4]==0 for row in video_ind)
 irq=raw[16+126*8192:16+126*8192+68]
 assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
 return dict(passed_graph_supplement=True,fields=['physicalRAM2:DEB4 Epoch','physicalRAM2:DEB7 Visible'],
  native_audio_heads=len(ah),native_audio_hits=audio_hits,native_audio_indirect=audio_ind,
  imported_instructions=len(imported['instructions']),imported_direct_hits=imported_hits,
  imported_indirect=imported_ind,imported_physical_A_RAM_bank=1,imported_extent=extent,
  normal_video_heads=len(vh),normal_video_direct_hits=video_hits,normal_video_indirect=video_ind,
  normal_video_temporary_C=video['mapper_owned_video_windows']['temporaryC'],
  native_audio_protocol=ap,normal_video_protocol=vp,IRQ68_SHA256=H(irq),
  conclusion='No admitted initialized selected29 audio or normalvideo observes reordered Epoch/Visible updates; source ReadMapped uses physicalRAM1, not selectedRAM2. SavedP/other ISR publication and complete continuation remain unqualified.',
  source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,Consumers.__file__,P.__file__,Consumers.Graph.__file__,Consumers.Native.__file__,Consumers.Video.__file__,Consumers.Extent.__file__,Consumers.Imported.__file__)})


if __name__=='__main__':
 print('WWF_SCAN_BUDGET '+json.dumps(program(),separators=(',',':')),flush=True)
