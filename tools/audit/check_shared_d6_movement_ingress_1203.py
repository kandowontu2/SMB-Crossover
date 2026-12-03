"""Current D6 source-owned122B and typed code/data/mapper ingress review.

Opcode-looking bytes remain in the census and receive exact source/data
classifications. This is not an arbitrary-pointer or raw-interior-entry API.
"""
import argparse
import ast
import inspect
from pathlib import Path
import re

import check_shared_d6_movement_1203 as Q
import check_shared_ff_side_transport_1202 as Census
from check_tmnt_render_oa import address,location
C,T=Q.C,Q.T
ROOT=Q.ROOT


def census(raw):
 tree=ast.parse(inspect.getsource(Census.ingress_census))
 class Retag(ast.NodeTransformer):
  def visit_Constant(self,node):
   value={89:86,0xd9:0xd6}.get(node.value,node.value)if isinstance(node.value,int)else node.value
   if isinstance(value,str):value=value.replace('D9','D6')
   return ast.copy_location(ast.Constant(value),node)
 tree=ast.fix_missing_locations(Retag().visit(tree))
 scope=dict(vars(Census),ROWS=[(pc,old.hex(),'')for pc,old in C.OLD.items()])
 exec(compile(tree,str(Path(__file__).resolve())+'::derived_D6_census','exec'),scope)
 result=scope['ingress_census'](raw)
 result['RDA224_whole_D6_descriptors']=result.pop('RDA224_whole_D9_descriptors')
 return result


def qualify(raw,candidate=None):
 raw=bytes(raw);assert Q.H(raw)==C.PARENT
 image=C.compose(raw)
 if candidate is not None:assert bytes(candidate)==image
 get=lambda bank,pc,n:raw[C.OFF(bank,pc):C.OFF(bank,pc)+n]
 v=census(raw)
 assert v['near_patterns']==[(86,0x51b,0x20,0xa614),(86,0x640,0x4c,0xa741)],v['near_patterns']
 assert get(86,0xa514,13)==bytes.fromhex('48a5758dfd7f682014a64c2da5')
 assert not v['native_SFC_patterns']and not v['public144_targets']and not v['private_tagged_patterns']
 assert not v['RDA224_whole_D6_descriptors']
 # Every genuine relative edge stays inside the rewritten envelopes. The
 # single external raw lookalike is LDA#B0's operand, not an incoming branch.
 external=[q for q in v['relative_patterns']if not any(p<=q[0]<p+len(old)for p,old in C.OLD.items())]
 assert external==[(0xa7cc,0xb0,0xa75b)]
 assert get(86,0xa7cb,2)==bytes.fromhex('a9b0')
 assert get(86,0xa74e,2)==bytes.fromhex('f030') # A74F is its displacement.
 assert not v['read_patterns'],v['read_patterns']

 # Full255-index reach is classified, not only literal operand targets.
 indexed=[];ops={0xbd,0xb9,0xbe,0xbc,0x1d,0x19,0x3d,0x39,0x5d,0x59,0x7d,0x79,0xdd,0xd9,0xfd,0xf9,0x9d,0x99,0x1e,0x3e,0x5e,0x7e,0xde,0xfe}
 for bank in(86,119,120,125,126,127):
  q=get(bank,0xa000,8192)
  for i in range(8190):
   d=q[i+1]|q[i+2]<<8
   if q[i]in ops and any(d<pc+len(old)and d+255>=pc for pc,old in C.OLD.items()):indexed.append((bank,0xa000+i,q[i],d))
 expected=[(86,0xa005,0xfe,0xa57f),(86,0xa667,0x7d,0xa67f),(86,0xa670,0xbd,0xa685),(86,0xa6b6,0xbd,0xa685),(86,0xa713,0x7d,0xa660),(86,0xb355,0x1e,0xa55c),(86,0xba90,0x19,0xa518),(86,0xbadb,0xbd,0xa548)]
 fixed=[(k,0xa9a7,0x1e,0xa548)for k in(119,120,125,127)]
 fixed +=[(120,0xb189,0xfe,0xa55f),(120,0xb252,0x59,0xa5a9),(120,0xb3de,0xfe,0xa54f),
  (125,0xbaaa,0xf9,0xa70f),(126,0xb163,0x7d,0xa6a9),(127,0xbaaa,0xf9,0xa70f)]
 assert indexed==sorted(expected+fixed),indexed
 for bank in(119,120,125,127):assert get(bank,0xe9a6,2)==bytes.fromhex('a51e')
 assert get(126,0x9161,3)==bytes.fromhex('8da17d')
 bass=(ROOT/'audio/bass/water-shield.dmc').read_bytes();assert len(bass)==3281
 assert get(127,0xf140,len(bass))==bass
 assert get(125,0xf681,0xfaf7-0xf681)==bass[0xf681-0xf140:0xfaf7-0xf140]
 # Recover only the three actual operand/data windows from retained source,
 # not a historical expanded build or an inferred whole-bank code label.
 smb=ROOT.parent/'mario in kid icarus/vendor/smb2/src/music/dpcm-samples.asm'
 samples={};label=None
 for line in smb.read_text().splitlines():
  code=line.split(';',1)[0].strip()
  if re.match(r'^DPCMSampleData_[A-Za-z0-9_]+:$',code):label=code[:-1];samples[label]=bytearray()
  if label and code.startswith('.db '):samples[label].extend(int(x.strip().replace('$','0x'),0)for x in code[4:].split(','))
 origins=[]
 for pc in(0xf189,0xf252,0xf3de):
  data=get(120,pc-8,24)
  matches=[(name,bytes(blob).find(data))for name,blob in samples.items()if data in blob]
  assert len(matches)==1,('SMB2 DPCM source window',hex(pc),matches)
  origins.append(dict(bank=120,pc=pc,data_SHA256=Q.H(data),source=matches[0]))
 assert 'all_callable_bytes_outside_F140_FE10_exact=True'in(ROOT/'tools/prepare_smb2_roster_audio_v1.py').read_text()
 containing=[(0xa004,'8dfe7f'),(0xa711,'8d8c7d'),(0xb354,'8d1e5c'),(0xba8f,'d019'),(0xbada,'a5bd')]
 for pc,enc in containing:assert get(86,pc,len(bytes.fromhex(enc)))==bytes.fromhex(enc)
 assert get(86,0xa64c,3)==bytes.fromhex('984aaa')
 # Even arbitrary8-bitY givesX<=127 afterTYA/LSR/TAX: both reserve tables
 # end atA704, before the second lease, and begin after the first lease.
 assert 0xa685+127<0xa73d and 0xa67f>0xa645
 x5=(ROOT/'src/x5_bounce.s').read_text()
 flush=x5.split('.proc X5NativeStatusFlush\n',1)[1].split('.endproc',1)[0]
 assert 'lda #0\n  sta NativeStatusCursor'in flush
 assert 'inc NativeStatusCursor'in flush and 'cmp #6'in flush
 assert get(86,0xa6b3,3)==bytes.fromhex('aef75f')

 # The rawA626 word is consecutive bit-reversed input bytes, not a pointer.
 reverse=bytes(int(f'{i:08b}'[::-1],2)for i in range(256));page=get(86,0xa000,8192)
 at=page.find(reverse);assert at>=0 and page.find(reverse,at+1)<0
 assert 0xa000+at<=0xb56b<0xa000+at+256
 dp=(ROOT/'src/dragon_power_host.s').read_text()
 assert 'DpInputReverse:\n.repeat 256,I\n .byte ((I&1)<<7)'in dp
 words=[0xa000+i for i in range(8191)if any(pc<=int.from_bytes(page[i:i+2],'little')<pc+len(old)for pc,old in C.OLD.items())]
 assert words==[0xa51c,0xa641,0xb56b],words

 # Actual assets distinguish numeric/table aliases from executablevectors.
 music=[]
 for bank,name in((46,'audio/expanded/playlist-07.bin'),(53,'audio/expanded/playlist-0e.bin')):
  blob=(ROOT/name).read_bytes();assert get(bank,0xa000,len(blob))==blob;music.append((bank,name,Q.H(blob)))
 flare=(ROOT/'src/bill_flare_lifetime.inc').read_text().split('BillFlareLate27:\n',1)[1].split('.popseg',1)[0]
 blob=bytes(int(q.strip())for line in flare.splitlines()if '.byte'in line for q in line.split('.byte',1)[1].split(','))
 assert len(blob)==2048 and get(20,0xd3ce,len(blob))==blob
 assert v['tagged_patterns']==[(20,0x1439,'3fa7d6')],v['tagged_patterns']
 assert v['private_near_patterns']==[(0,1597,'4c41a6'),(3,1362,'4c1ca6'),(3,1370,'4c1ca6'),
  (3,1389,'4c1ca6'),(3,1513,'4c21a6'),(3,1533,'4c14a6'),(3,3071,'4c4aa7')]
 parts,rows,*unused=Census.Header.extract(raw)
 for part,i,enc in v['private_near_patterns']:
  target=int.from_bytes(bytes.fromhex(enc)[1:],'little')
  assert rows[part][1]==0xa000 and 0xa000<=target<0xa000+len(parts[part])
 expectedC=[(46,46609,76,50712),(53,44421,32,51064),(62,48950,32,51056),(67,43698,108,51020),
  (70,42619,76,51057),(70,42629,76,51057),(70,42639,76,51057),(70,42659,32,51058),
  (70,42778,32,51058),(97,42864,32,51062),(97,43005,76,51024)]
 expectedE=[(9,41512,32,59246),(9,41964,32,59246),(9,42218,32,59246),(9,42255,32,59246),
  (10,41492,32,59211),(55,45153,32,58927),(55,46645,32,58925),(60,46632,108,58925),
  (99,42335,32,59211),(102,43635,108,58904),(119,45228,32,59230),(120,45228,32,59230),
  (125,45228,32,59230),(126,44247,32,59212),(127,45228,32,59230)]
 assert [(b,0xa000+i,op,d)for b,i,op,d in v['C_E_aliases'][0xc000]]==expectedC
 assert [(b,0xa000+i,op,d)for b,i,op,d in v['C_E_aliases'][0xe000]]==expectedE

 # The other numeric C operands either straddle instruction boundaries or
 # execute in their original explicitly owned C97/C70 windows, never C86.
 assert get(67,0xaab0,6)==bytes.fromhex('9d7f6c4cc7aa')
 assert get(62,0xbf1e,8)==bytes.fromhex('a9e18da17d8d1651')
 assert get(62,0xbf36,3)==bytes.fromhex('2070c7')
 assert get(97,0xa770,6)==bytes.fromhex('2076c74cb4d3') and get(97,0xa7fd,3)==bytes.fromhex('4c50c7')
 # Bridge the actual277B current ArPalOamWhite, not a staleDBG range alone.
 bundle=T.W.Symbols.bundle();sym=bundle['syms']['ArPalOamWhite'];seg=bundle['segs'][sym['seg']]
 assert address(bundle,'ArPalOamWhite')==0xc674 and int(seg['size'],0)==277
 pos=location(bundle,'ArPalOamWhite');assert(pos-16)//8192==70
 assert raw[pos:pos+277]==bundle['raw'][pos:pos+277]
 assert get(70,0xc771,1)==b'\x60'and get(70,0xc772,3)==bytes.fromhex('bd0202')
 assert 'ARTHUR_PALETTE_WHITE:load=X5_NEW_46,type=ro;'in(ROOT/'tools/audit/arthur_integrate_host_v1.py').read_text()
 # E is always one of four typed fixed mirrors; literalE targets cannot
 # alias the A-window D6 lease. Bind every actual writer and typed lookup.
 stores=[]
 for bank in range(128):
  q=get(bank,0xa000,8192);stores.extend((bank,i)for i in range(8190)if q[i:i+3]==bytes.fromhex('8d1751'))
 assert stores==Census.Residency.E_STORES
 for bank,i in stores:
  if(bank,i)==(74,0x1b93):assert get(bank,0xbb8e,10)==bytes.fromhex('ad7f6f09808d1751297f')
  else:assert get(bank,0xa000+i-2,5)==bytes.fromhex('a9fd8d1751'if(bank,i)==(125,0x1b61)else'a9ff8d1751')
 assert get(74,0xbc71,8)==bytes((120,120,120,119,120,120,119,119))

 paths=['tools/reference/mini_movement_prefix_1110.s','tools/reference/mini_movement_admission_1110_v1.s',
  'src/x5_bounce.s','src/hud_tail.s','src/bill_native_rare.s','src/dragon_power_host.s',
  'src/bill_flare_lifetime.inc','src/expanded_music.inc','src/rogue_dawn_audio_live_v1.s',
  'src/rogue_dawn_audio_reader_v6.s','src/rogue_dawn_audio_upper_map_v4.inc',
  'tools/audit/arthur_integrate_host_v1.py','tools/audit/arthur_body_fair_white_scratch_v5.py',
  'tools/audit/check_shared_tail_residency_1130.py','src/reset.s','src/smb2_roster_audio.s',
  'tools/prepare_smb2_roster_audio_v1.py','audio/bass/water-shield.dmc']+[name for bank,name,digest in music]
 for name in('build/kirby-approach-owner-1101-v3/candidate.nes','build/bub-menu-candidate-1102-v2/combined-event.nes','build/thomas-current-candidate-1102-v3/candidate.nes'):
  paths.extend((name,str(Path(name).with_suffix('.dbg'))))
 bindings={p:Q.H((ROOT/p).read_bytes())for p in paths}
 bindings[smb.resolve().as_posix()]=Q.H(smb.read_bytes())
 bindings.update({Path(__file__).resolve().relative_to(ROOT).as_posix():Q.H(Path(__file__).read_bytes()),Path(Census.__file__).resolve().relative_to(ROOT).as_posix():Q.H(Path(Census.__file__).read_bytes())})
 return dict(passed=True,parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),source_CPU_only=True,Mesen=False,
  owned_bytes=122,used_bytes=120,public_A73D_prefix_retained=True,Mini15_unchanged_not_leased=True,
  census=v,indexed_full255_reach=indexed,indexed_operand_classifications=containing,
  Reserve_max_X=127,Flush_initialized_X_range=[0,5],DpInputReverse=[0xa000+at,256,Q.H(reverse)],
  source_asset_classifications=music,BillFlareLate27_SHA256=Q.H(blob),SMB2_DPCM_source_origins=origins,
  private_directory_rows=rows,private_parts_SHA256=[Q.H(q)for q in parts],
  C_alias_domains=['playlist07/0E immutable data','67AAB2 STA6C7F,X/JMPAAC7 operand alias','62BF36 mapsC97;97C770/C7FD remain selfC97','current277B ArPalOamWhite compiledC70 remains selfC70; C771RTS/C772OAM-maskhelper'],
  E_stores=stores,E_typed_mirrors=[119,120,125,127],
  source_SHA256=bindings,
  limits=['Valid source-published entry/initialized mapper/table/pointer domains; no arbitrary C86 remap, corrupted index, rawinteriorentry or self-modifying synthesized vector.',
   'Private numeric near targets retain their original RAM-window ownership; no private bank-qualified D6 target exists.',
   'Owning/auth ABI, interrupted execution and future stack lifetime are separate mandatory qualification gates.'])


if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
 raw=Q.parent();image=C.compose(raw);Q.save(args.output,'ingress-source-ownership',qualify(raw,image),raw,image)
