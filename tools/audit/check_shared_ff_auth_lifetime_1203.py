"""Read-only FF header-writer/lifetime inventory; no lease implementation.

Reuses byte-bound decoded instruction graphs, not CPU matrices. The output
describes a deliberately narrow proposed internal scope. It neither allocates
RAM nor authorizes bypassing any public, cold, load, retire or fault guard.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import ctypes
import os
import re
import sys

from py65.devices.mpu6502 import MPU
import compose_shared_routes_current_1203 as Routes
import compose_shared_ff_four_lane_auth_1202 as Four
import compose_shared_nmi_admission_1130 as Nmi
import check_shared_ff_body_readers_1203 as Readers
import check_shared_ff_window_writers_1203 as Writers

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
OUT=ROOT/'build/ff-auth-lifetime-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
BASE='696eef4ed674ed2a5e86d94e5d11b2bc0d84531e3ec1af8dbc18091e78134f43'
CURRENT='ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
EXPECTED=bytes.fromhex('a716000c01ec0e521c7648ffcfc9a9ba')
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
get=lambda raw,bank,pc,n:raw[off(bank,pc):off(bank,pc)+n]
ALIASES=((0xbfe0,0xbff0),(0xdfe0,0xdff0),(0xffe0,0xfff0))


def decode(code,start):
 pc=start
 while pc<start+len(code):
  mn,mode=MPU.disassemble[code[pc-start]]
  assert mn not in('???','BRK')
  size=Readers.Video.SIZES[mode];part=code[pc-start:pc-start+size]
  assert len(part)==size
  yield pc,mn,mode,int.from_bytes(part[1:],'little')if size>1 else None,part
  pc+=size


def loaded_parent(raw):
 raw=bytes(raw);subject=H(raw)
 assert subject in(BASE,CURRENT),('Strict current/source parent',subject)
 base=Routes.inverse(raw,BASE)if subject==CURRENT else raw
 assert H(base)==BASE and Routes.PARENT==BASE and Routes.CANDIDATE==CURRENT
 current=Routes.compose(base);assert H(current)==CURRENT
 if subject==CURRENT:assert current==raw
 return base,current,subject


def own_writers(raw):
 p=Four.program();Four.guard(raw)
 assert get(raw,0xbe,Four.START,Four.END-Four.START)==p['new']
 assert get(raw,0xbe,0xaf0e,16)==EXPECTED
 cold=p['new_load']['images']['LOAD']
 assert cold==get(raw,0xbe,0xaa7e,len(cold))and len(cold)==298
 sites=[]
 for pc,mn,mode,operand,part in decode(cold,0xaa7e):
  if mn=='STA'and(mode=='iny'or operand==0xdfe0):sites.append((pc,part.hex(),mode))
 assert sites==[(0xaacd,'8de0df','abs'),(0xaaea,'9103','iny'),(0xab1a,'9de0df','abx'),(0xab22,'8de0df','abs'),(0xab32,'8de0df','abs')]
 assert get(raw,0xbe,0xaac3,13)==bytes.fromhex('a9038da17d8d1651a9008de0df')
 invalid=bytes.fromhex('0848ada17d48a9038da17d8d1651ade0dfc9a7d00cade1dfc916d005a9008de0df688da17d8d1651682860')
 assert get(raw,0xbe,0xabb7,len(invalid))==invalid
 # A second numeric DFE0 store exists in this ROM bank but its actual
 # dominating destination map is raw2. Do not call it an FF-header writer.
 assert get(raw,0xbe,0xbfde,13)==bytes.fromhex('a9028da17d8d1651a9008de0df')
 text=Four.SOURCE.read_text()
 assert 'sta $dfe0                    ; first destination write, validity invalid FIRST'in text
 assert 'sta $dfe0                    ; valid published LAST'in text
 assert 'sta $dfe0,x'in text and 'sta (R0),y'in text
 return dict(passed=True,physical_bank=3,physical_header_half_open=[0x1fe0,0x1ff0],
  actual_expected_ROM_cookie=dict(bank=0xbe,PC=0xaf0e,bytes=EXPECTED.hex(),runtime_writers=0,
   format='A7,22,0,revision12 plus twelve build-fingerprint bytes; one fixed class-independent ROM key. The running checker compares bytes and does not rehash the8KB payload.'),
  loader_entry=0xaa7e,loader_writer_heads=sites,
  interpretation={'AACD':'Raw3 validity0 before copy','AAEA':'STA(R0),Y copies C000..DFFF; header is included on pageDF before verification/publication',
   'AB1A':'Stamp cookie indices15..1','AB22':'Stamp validityA7 last','AB32':'Failure validity0','ABD5':'FwInvalidate, raw3, only existing A7/22 header'},
  invalidator_entry=0xabb7,invalidator_bytes=invalid.hex(),retire_entry=0xaba8,
  retirement='FwRetire selected22 returns without invalidating. Explicit FwInvalidate can clear an FF cookie and must be a lease-ending boundary.',
  numeric_non_FF_writer=dict(bank=0xbe,PC=0xbfe8,destination_raw_bank=2,dominating_map_PC=0xbfde))


def private_packet(raw):
 start=1048592+893*1024;k=raw[start:start+8192]
 assert H(k)=='01ec0e521c7648ffcfc9a9ba164ba054e1cb9d053db6dbfcf2f6d11ac1d5c9ef'
 assert k[0x1fe0:0x1ff0]==b'\xff'*16
 assert EXPECTED==EXPECTED[:4]+sha256(k).digest()[:12]
 direct=[];indirect=[];scope_field=[]
 for i in range(len(k)-2):
  mn,mode=MPU.disassemble[k[i]]
  if mn not in Writers.WRITES or mode=='acc':continue
  if mode in('inx','iny','ind'):indirect.append((0xa000+i,mn,mode,k[i+1]));continue
  if mode not in('abs','abx','aby'):continue
  operand=int.from_bytes(k[i+1:i+3],'little');domain=Writers.domain(mode,operand)
  if any(any(lo<=v<hi for lo,hi in ALIASES)for v in domain):direct.append((i,mn,mode,operand))
  if 0x6002 in domain or 0x727d in domain or 0x5113 in domain:scope_field.append((i,mn,mode,operand))
 assert not direct
 # The sole conservative scope-field overlap is an instruction operand:
 # LDA$1E / BEQ+5F. It is not ASL5FF0,X and cannot write Selected6002.
 assert scope_field==[(0xbff,'ASL','abx',0x5ff0)]
 assert k[0xbfe:0xc02]==bytes.fromhex('a51ef05f')
 assert indirect==[(0xa2d2,'STA','inx',0x90),(0xa5ec,'STA','iny',3),(0xa603,'STA','iny',3),(0xb276,'STA','iny',0xb3)]
 assert k[0x2ce:0x2d5]==bytes.fromhex('adfa7fc9819028')
 assert k[0x1275:0x1278]==bytes.fromhex('b991b3')
 render=ROOT/'tools/reference/final_fantasy_host_render_v6.s'
 text=render.read_text();body=text.split('.proc NativeSubset\n',1)[1].split('.endproc',1)[0]
 assert all(x in body for x in('lda #<FfRenderBuffer','adc HStart','sta R0','lda #>FfRenderBuffer','adc #0','sta R1'))
 assert body.count(' sta (R0),y')==2 and body.count(' ldy #0')==2
 # The two actual indirect stores are both within this exact source body;
 # unlike arbitrary opcode triples they receive a typed pointer contract.
 first=k[0x5ec:0x5ee];last=k[0x603:0x605]
 assert first==last==bytes.fromhex('9103')
 assert H(raw[16+4*8192:16+5*8192])=='c54e5f17d0828dc19175bc813e4fe0d89a1506ff38ba30550b8dfcca1ed82085'
 renderer=(ROOT/'src/metasprite_engine.s').read_text().split('.proc MetaspriteRenderLoop',1)[1].split('.endproc',1)[0]
 assert 'Ptr = R0'in renderer and not re.search(r'(?im)^\s*(?:sta|stx|sty|inc|dec)\s+(?:R0|R1|Ptr)(?:\s|$)',renderer)
 return dict(passed=True,source_packet_SHA256=H(k),placeholder_header='FF'*16,
  direct_or_indexed_header_writer_negative_census=[],all_byte_offsets_checked=True,
  actual_indirect_store_heads=[0xa5ec,0xa603],
  operand_aliases={0xa2d2:'CMP immediate81 operand',0xb276:'LDA B391,Y low operand'},
  indirect_pointer_contract='NativeSubset constructs R0/R1=5C40+unsigned HStart and Y0, temporarily changes/restores descriptor length. Even allowing any HStart byte, writes stay5C40..5D3F. The existing source-valid native renderer Ptr-preservation ABI and IRQ/NMI R0/R1-preservation contract are inherited, not a new arbitrary-callee/pointer theorem.',
  inherited_native_renderer_bank4_SHA256=H(raw[16+4*8192:16+5*8192]),
  Selected_previous25_and_lowerRAM_bank_actual_writers=[],
  scope_field_operand_alias=dict(PC=0xabff,bytes=k[0xbfe:0xc02].hex(),meaning='LDA$1E / BEQ; false ASL5FF0,X raw overlap'),
  foreign_code_or_raw_interior_entries_not_admitted=True)


def interrupt_writers(raw,current):
 audio,ap=Readers.graph(Readers.Audio,raw,'heads',22)
 video,vp=Readers.graph(Readers.Video,raw,'seen')
 auxiliary,xh=Readers.auxiliary_graph(raw)
 groups=(('guest22',list(Writers.rows(audio.pop('_heads'),False))),
  ('video',list(Writers.rows(video.pop('_heads'),True))),('aux22',list(Writers.rows(xh,True))))
 fields={'Selected':0x6002,'previous25':0x727d,'lowerRAMBank':0x5113,'FfReady':0x5fc1,'FfVariant':0x5fef,
  'Cshadow':0x7da1,'Ashadow':0x145,'Cmap':0x5116,'Amap':0x5115,'EMap':0x5117}
 rows=[];all_indirect=[]
 for name,heads in groups:
  writers=[];hits={f:[]for f in fields};header=[];indirect=[]
  for bank,pc,mn,mode,operand in heads:
   size=Readers.Video.SIZES[mode]
   assert get(raw,bank,pc,size)==get(current,bank,pc,size),('Joint route edit changes admitted ISR instruction',bank,pc)
   if mn not in Writers.WRITES or mode=='acc':continue
   writers.append((bank,pc,mn,mode,operand))
   if mode in('inx','iny','ind'):indirect.append(writers[-1]);continue
   domain=Writers.domain(mode,operand)
   for key,address in fields.items():
    if address in domain:hits[key].append(writers[-1])
   if any(any(lo<=v<hi for lo,hi in ALIASES)for v in domain):header.append(writers[-1])
  assert not header
  assert all(not hits[f]for f in('Selected','previous25','lowerRAMBank','FfReady','FfVariant','Ashadow'))
  all_indirect+=indirect
  rows.append(dict(group=name,heads=len(heads),writer_heads=len(writers),direct_header_alias_writers=header,indirect_stores=indirect,fields=hits))
 assert [r['heads']for r in rows]==[1295,998,642]
 assert [r['writer_heads']for r in rows]==[331,192,140]
 assert all_indirect==[(38,0xcb90,'STA','iny',0xe3)]
 assert get(raw,38,0xcb26,13)==bytes.fromhex('a27486e4a90085e185e285e360')
 wrap=bytes.fromhex('91e3e6e3d00ce6e4a5e4c97cd004a97485e48a60')
 assert get(raw,38,0xcb90,len(wrap))==wrap
 irq=get(raw,126,0x8000,68)
 assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
 for at,old,new,role in Nmi.changes():assert raw[at:at+len(new)]==current[at:at+len(new)]==new
 assert get(raw,127,0xe404,6)==bytes.fromhex('8da17d8d1651')
 assert get(raw,126,0x80c2,7)==bytes.fromhex('8da17d8d165160')
 return dict(passed=True,graphs=rows,derived_graph_AST_SHA256=dict(guest22=ap,video=vp),
  normal_and_busy_video_superset=True,IRQ=dict(bytes=68,SHA256=H(irq),header_or_PRG_writes=False),
  sole_indirect_writer=dict(bank=38,PC=0xcb90,base_half_open=[0x7400,0x7c00],anyY_upper_exclusive=0x7cff,
   source='Initialized position starts7400 and wraps7C00→7400; existing bounded generated music/LZ pointer contract, no malformed streams.'),
  proposed_shared_NMI_admission='Selected22 and previous-owner727D!=25 take the ordinary direct native path. The retirement/full fallback remains excluded from reuse; these admitted graphs do not write either field.',
  C_coherence='Native80C2/80C5 and audio9161/9166 map/restoreC; ExitNMI E404/E407 restores capturedCurrentBankC then5116. A maps are real source operations. Cached hits should retain the original checker C3/oldC pair, avoiding a new pending-map normalization assumption.',
  entire_audio_catalog_execution_claim=False,source_valid_initialized_nonnested_domain=True)


def changed_routes(base,current):
 extents=Routes.static_extents(base)
 assert sorted(len(old)for at,old,new in extents)==[49,73,118]
 key=off(0xbe,0xaf0e);packet=1048592+893*1024
 assert base[key:key+16]==current[key:key+16]==EXPECTED
 assert base[packet:packet+8192]==current[packet:packet+8192]
 rows=[]
 for at,old,new in extents:
  assert base[at:at+len(old)]==old and current[at:at+len(new)]==new
  bank=(at-16)//8192;assert bank in(66,86)
  assert not(key<at+len(old)and at<key+16)and not(packet<at+len(old)and at<packet+8192)
  rows.append(dict(offset=at,bank=bank,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new)))
 return dict(passed=True,exact_three_hunks=rows,FF_key_and_source_packet_unchanged=True,
  new_code_effect='Frozen D6 selectors and FF native draw frontend stage only nativeSFC fields and ordinary matched CPU-stack values before unchanged target handlers. Their independent finite/ingress/callback/ISR proofs remain mandatory; disjointness alone is not a general joint runtime qualification.')


def qualify(raw):
 base,current,input_SHA=loaded_parent(raw)
 own=own_writers(base);packet=private_packet(base);interrupts=interrupt_writers(base,current)
 changed=changed_routes(base,current)
 game=(ROOT/'src/game.s').read_text();bridge=(ROOT/'src/guest_injury.s').read_text()
 assert game.index('farcall X5BounceUiDispatch')<game.index('clabel GameCoreRoutine')
 assert 'jsr GuestGameRoutinesBridge'in game and 'farcall GameRoutines,jmp'in bridge
 assert get(base,126,0x82d9,8)==bytes.fromhex('a9ff8d3901205983')
 assert get(base,63,0xb41b,22)==bytes.fromhex('2031b49006eeff5f4c2bb4a9008dff5f68288d390160')
 mapper=(ROOT/'src/mmc5.s').read_text()
 assert 'lda #0\n  sta MMC5_PRG_BANK_6\n  sta $5010'in mapper
 # Lower SRAM is the preexisting global bank0, never an alias of raw3.
 # This is part of the initialized mapper contract, not a new map lease.
 lower_init=bytes.fromhex('a9008d13518d10508d1550')
 fixed=base[16+127*8192:16+128*8192]
 assert fixed.count(lower_init)==1
 for alias in(119,120,125,127):
  assert get(base,alias,0xe000+fixed.index(lower_init),len(lower_init))==lower_init
 reservation=ROOT/'docs/qa/checkpoints/2026-10-30/ff-ram3-private-allocation/root-review-and-reservations.json'
 grant=json.loads(reservation.read_text())
 assert 'never remap5113'in grant['PRG_RAM']['bank0']
 files=[Path(__file__),Path(Routes.__file__),Path(Routes.Movement.__file__),Path(Routes.Draw.__file__),
  Path(Four.__file__),Four.SOURCE,Path(Nmi.__file__),Path(Readers.__file__),Path(Writers.__file__),
  Path(Readers.Audio.__file__),Path(Readers.Video.__file__),Readers.WWF,
  ROOT/'src/game.s',ROOT/'src/guest_injury.s',ROOT/'src/reset.s',ROOT/'src/mmc5.s',
  ROOT/'src/final_fantasy_core.s',ROOT/'src/final_fantasy_state.inc',ROOT/'src/metasprite_engine.s',
  ROOT/'src/music_drivers/audio.s',ROOT/'tools/reference/native_audio_frame_token_1110_v1.s',
  ROOT/'tools/reference/final_fantasy_host_render_v6.s',reservation]
 files+= [Path(m.__file__).resolve()for m in tuple(sys.modules.values())
  if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
  and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts)]
 bindings={p.resolve().as_posix():H(p.read_bytes())for p in set(files)}
 return dict(passed=True,read_only_source_inventory_complete=True,source_CPU_only=True,Mesen=False,
  input_SHA256=input_SHA,source_parent_SHA256=H(base),current_SHA256=H(current),
  current_recovered_strictly_in_memory=input_SHA==CURRENT,own_header_writers=own,private_packet_writer_domains=packet,
  IRQ_busy_audio_and_video_writer_domains=interrupts,current_three_hunk_rebinding=changed,
  safe_interval=dict(status='Implementable conditional source scope; lease absent',
   entry='A genuine post-UI GameCore logicalMain, Selected22, previousRogue727D!=25, initialized FF/native audio/renderer state and canonical global lowerSRAM bank0. First successful complete16-byte FwCheck may arm ONLY a new internal lease; worker-return carry is not the authentication result.',
   exit='Before that Main publishes NmiDisable0, every catchup/newMain reset, or before any public/cold/scene/load/invalidate/retire/foreign replacement boundary. Unknown foreign callbacks end eligibility conservatively.',
   public='Every public/API/cold/audio guard stays full. Failed full checks never arm reuse; a public failure or invalidator should disable the lease for the rest of that Main.',
   mutable_fields='Ready5FC1, FfVariant5FEF, gameplay state, palette/OAM epochs and workspace remain live. No frame counter, FamilyMainCommit bit, saved-SP marker or LastBlue is a substitute for an explicit scoped lease.',
   mapper='Retain the existing checker saveCurrentC/mapraw3/restoreCurrentC+5116 sequence on hits; skip only the redundant comparison loop. No removed C-map transaction or unproved mapper gap is proposed.',
   header_writer_rule='Disable reuse before AACD/AAEA/ABD5 or any foreign bulk-copy/header writer, never only when publishing validity last.'),
  fault_limit='An unsignalled injected header change after a positive lease can distinguish old and cached internal checks. Before-first-check and all public API poison/reject paths can remain exact. Arbitrary midlease corruption equivalence would require rereading the header; it is outside this initialized source-writer lifetime.',
  unresolved_implementation_gates=['Explicit new RAM ownership/allocation','Exact internal-only table/entry/funding and boundary invalidation hooks','Full ABI/fault/IRQ/NMI qualification of any eventual implementation','Measured net source/native cadence'],
  runtime_lease_qualified=False,lease_implemented=False,RAM_allocations=0,CPU_cases=0,ROM_files=0,
  inherited_global_lower_SRAM=dict(bank=0,reset_PC=0xe000+fixed.index(lower_init),fixed_aliases=[119,120,125,127],reset_bytes=lower_init.hex(),
   FF_private_and_admitted_interrupt_5113_writers=0,new_mapping_claimed=False),
  header_equality_not_8KB_runtime_hash=True,bindings=bindings)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
 assert args.output.resolve()==OUT.resolve()
 ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
 ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
 assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 result=qualify(ROM.read_bytes());OUT.parent.mkdir(exist_ok=True)
 with OUT.open('w',encoding='utf-8',newline='\n')as f:
  json.dump(result,f,separators=(',',':'));f.write('\n');f.flush();os.fsync(f.fileno())
 print('FF_AUTH_LIFETIME_SOURCE '+json.dumps(dict(passed=result['passed'],input=result['input_SHA256'],
  SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,lease_implemented=False,CPU_cases=0),separators=(',',':')),flush=True)
