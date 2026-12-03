"""In-memory WWF bounded-Scan source stages; one aggregate, no ROM writer.

An incomplete receipt is not qualification. Code/cookie normalization names
only the declared loaded source bytes. Every application endpoint is exact;
Visible's deliberately reordered private stores have an explicit data-derived
journal oracle, not a state exclusion. Interrupt qualification is separate.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_wwf_scan_used_1203 as C
import check_shared_empty_sfx_mix_1202 as T
import check_shared_header_pair_1130 as Clone

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda q:sha256(q).hexdigest()
WF=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT')
CONTROLS=('MARIO','MINI MARIO','BASS','SONIC','FF FIGHTER','PRINCE PERSIA')


def parent():
 raw=ROM.read_bytes()
 if H(raw)==C.PARENT:return raw
 import compose_shared_ff_window_once_1203 as FF
 raw=FF.inverse(raw);assert H(raw)==C.PARENT
 return raw


def bindings():
 out={}
 for module in tuple(sys.modules.values()):
  p=getattr(module,'__file__',None)
  if not p:continue
  p=Path(p).resolve()
  if p.suffix=='.py'and p.is_file()and(p.is_relative_to(ROOT)or'py65'in p.parts):
   out[str(p)]=H(p.read_bytes())
 return out


def protocol():
 text=Path(__file__).read_text();tree=ast.parse(text)
 return H(ast.dump(tree,include_attributes=False).encode())


def normal_state(memory,raw,image,poison=None):
 state=list(T.J.state(memory));ram=[bytearray(q)for q in state[3]]
 oldcookies=C.Prior.cookies(raw);newcookies=C.Prior.cookies(image)
 old=[oldcookies[i:i+16]for i in range(0,96,16)]
 new=[newcookies[i:i+16]for i in range(0,96,16)]
 if ram[2][0x1f20:0x1fc5]==C.program()['code']:
  ram[2][0x1f20:0x1fc5]=C.Prior.program()[0]
 for bank in(2,3):
  expected_old=list(old);expected_new=list(new)
  if poison is not None and poison[0]==bank:
   for records in(expected_old,expected_new):
    for role in range(6):
     value=bytearray(records[role]);value[poison[1]]^=1;records[role]=bytes(value)
  cookie=bytes(ram[bank][0x1fe0:0x1ff0])
  if cookie in expected_new:
   role=expected_new.index(cookie);ram[bank][0x1fe0:0x1ff0]=expected_old[role]
  elif cookie in expected_old:
   if bank==2:assert ram[2][0x1f20:0x1fc5]==C.Prior.program()[0]
 state[3]=tuple(map(bytes,ram));return tuple(state)


def endpoint(a,z,raw,image,label,poison=None):
 assert T.regs(a)==T.regs(z),(label,'AXYP/SP/PC',T.regs(a),T.regs(z))
 assert normal_state(a.memory,raw,image,poison)==normal_state(z.memory,raw,image,poison),(label,'application state')
 assert T.peek(a.memory,0x100,0x17b)==T.peek(z.memory,0x100,0x17b),(label,'all0100..017A')
 assert T.peek(a.memory,0x101+a.sp,0x200)==T.peek(z.memory,0x101+z.sp,0x200),(label,'live stack')
 for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
  assert getattr(a.memory,field)==getattr(z.memory,field),(label,field)


def rebind(seed,raw,image):
 c=Clone.clone(seed,image);m=c.memory
 old=C.Prior.cookies(raw);new=C.Prior.cookies(image)
 for bank in(2,3):
  cookie=bytes(m.ram[bank][0x1fe0:0x1ff0]);role=next((i for i in range(6)if cookie==old[16*i:16*i+16]),None)
  assert role is not None,('actual owning header',bank,cookie.hex())
  m.ram[bank][0x1fe0:0x1ff0]=new[16*role:16*role+16]
 m.ram[2][0x1f20:0x1fc5]=C.program()['code']
 for window,tag in enumerate(tuple(m.rawtags)):
  if tag<128:m.raw_page(window,tag)
 T.clear(m);return c


def visible_oracle(seed,narrow):
 m=seed.memory;value=0;stores=[0]
 used=list.__getitem__(m,0x6c0a);rotation=list.__getitem__(m,0x6c08)
 positions=[(rotation+i)&255 for i in range(0,used,4)]if narrow else range(0,256,4)
 for x in positions:
  y=list.__getitem__(m,0x200+x);kind=list.__getitem__(m,0x202+x)&0x18
  if y<240 and kind in(8,16):value|=kind>>3;stores.append(value)
 return stores


def journals(pair,seed,label):
 streams=[]
 for index,c in enumerate(pair):
  rows=c.memory.ram_writes
  # Bus journal is physical(bank,offset,value). Only this one reordered
  # private publication is described by the exact traversal oracle.
  seen=[value for bank,at,value in rows if bank==2 and at==0x1eb7]
  assert seen==visible_oracle(seed,bool(index)),(label,'Visible oracle',index,seen)
  streams.append([q for q in rows if q[:2]!=(2,0x1eb7)])
 assert streams[0]==streams[1],(label,'all other ordered private writes')


class Capture(T.Trace):
 def __init__(self):super().__init__();self.seed=None;self.stop=None
 def run(self,c,stop):
  self.stop=stop
  def watch(q):
   if self.seed is None and T.point(q)==(0xe0,0xb9e8):self.seed=Clone.clone(q)
  T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def capture(raw,name,warm=16,buttons=0):
 m=T.Q.P.start(raw,name)
 for _ in range(warm):T.B.main_step(m,buttons,T.Trace())
 trace=Capture();T.B.main_step(m,0,trace)
 assert trace.seed is not None,(name,'actual LateDispatch')
 return m,trace


def callback_pair(seed,raw,image,status=None,poison=None):
 pair=[Clone.clone(seed),rebind(seed,raw,image)]
 if status is not None:
  for c in pair:c.p=status
 if poison is not None:
  bank,offset=poison
  for c in pair:
   c.memory.ram[bank][0x1fe0+offset]^=1
   for win,tag in enumerate(tuple(c.memory.rawtags)):
    if tag==bank:c.memory.raw_page(win,tag)
 stop=(list.__getitem__(seed.memory,0x101+seed.sp)+256*list.__getitem__(seed.memory,0x102+seed.sp)+1,(seed.sp+2)&255)
 cycles=[]
 for c in pair:
  T.clear(c.memory);start=c.processorCycles;T.execute(c,stop);cycles.append(c.processorCycles-start)
 endpoint(*pair,raw,image,('Late full callback',status,poison),poison)
 if poison is None:journals(pair,seed,('Late full callback',status))
 return cycles[0]-cycles[1]


def callback(raw,image,names=WF):
 rows=[]
 with T.context():
  for name in names:
   _,trace=capture(raw,name);hist=Counter()
   hist[callback_pair(trace.seed,raw,image)]+=1
   for p in range(256):hist[callback_pair(trace.seed,raw,image,p)]+=1
   # Preserve the original AuthC2 policy, including C3-only faults which
   # do not reject this resident callback. No new two-header rule is added.
   faults=Counter()
   for bank in(2,3):
    for byte in range(16):faults[callback_pair(trace.seed,raw,image,poison=(bank,byte))]+=1
   rows.append(dict(name=name,actual_warm_Main_seed=True,pairs=289,all256P=True,
    cookie_faults=32,savings=dict(hist),fault_savings=dict(faults),
    full_AXYP_PC_SP_live_stack_native0100_017A_and_app_state_exact=True,
    only_declared_loaded_code_cookie_normalization=True,
    explicit_Visible_write_oracle_all_other_private_order_exact=True))
 return dict(passed=True,rows=rows,pairs=sum(q['pairs']for q in rows),source_CPU_only=True,Mesen=False)


def fit(raw,image):
 assert H(raw)==C.PARENT and image==C.compose(raw)
 assert C.inverse(image)==raw
 extents=C.static_extents(raw)
 assert len(extents)==2 and sorted(len(old)for _,old,_ in extents)==[96,165]
 allowed={at+i for at,old,new in extents for i in range(len(old))if old[i]!=new[i]}
 assert {i for i,(a,b)in enumerate(zip(raw,image))if a!=b}==allowed
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),code_used=164,owned=165,
  paint_slots=64,all6_cookie_bytes=96,changed_bytes=len(allowed),inverse_exact=True,
  extents=[dict(at=at,size=len(old),old_SHA256=H(old),new_SHA256=H(new))for at,old,new in extents],
  full_own_packets_and_native_DrawAll_caller_restore_guarded=True,ROM_outputs=0)


def endpoint_memory(a,z,raw,image,label):
 assert a.joint_last_Main==z.joint_last_Main,(label,'actual Main AXYP/SP/PC')
 assert normal_state(a,raw,image)==normal_state(z,raw,image),(label,'application endpoint')
 assert T.peek(a,0x100,0x17b)==T.peek(z,0x100,0x17b),(label,'all0100..017A')
 sp=a.joint_last_Main[4]
 assert T.peek(a,0x101+sp,0x200)==T.peek(z,0x101+sp,0x200),(label,'actual live stack')
 for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
  assert getattr(a,field)==getattr(z,field),(label,field)


def mains(raw,image,names=WF,updates=18):
 rows=[]
 with T.context():
  original=T.B.main_step
  def startup(memory,pad,trace=None):return original(memory,pad,T.Trace())
  for name in names:
   with patch.object(T.B,'main_step',startup):models=[T.Q.P.start(blob,name)for blob in(raw,image)]
   endpoint_memory(*models,raw,image,(name,'actual cold/menu/Start/settle'))
   hist=Counter();nmis=Counter();calls=Counter()
   for index in range(updates):
    traces=[Capture(),Capture()];pad=0 if index<16 else 1
    costs=[T.B.main_step(m,pad,traces[i])for i,m in enumerate(models)]
    endpoint_memory(*models,raw,image,(name,'actual Main',index,pad))
    assert costs[0][1]==costs[1][1],(name,index,'normal NMI cost')
    hist[costs[0][0]-costs[1][0]]+=1;nmis[costs[0][1]]+=1
    if traces[0].seed is not None:
     assert traces[1].seed is not None
     for trial,m in enumerate(models):
      seen=[v for b,at,v in m.ram_writes if b==2 and at==0x1eb7]
      assert seen==visible_oracle(traces[trial].seed,bool(trial)),(name,index,'actual Visible stores')
     calls['LateDispatch']+=1
   rows.append(dict(name=name,controller_created_cold_menu_Start=True,paired_Main=updates,
    source_Main_savings=dict(hist),normal_NMI_costs=dict(nmis),calls=dict(calls),
    full_native0100_017A_live_stack_AXYP_SMC_app_private_hardware_exact=True,
    scope='Serial source normal Main,16idle+2Right; no native cadence or catchup/IRQ equivalence claim.'))
 return dict(passed=True,rows=rows,paired_Main=sum(q['paired_Main']for q in rows),source_CPU_only=True,Mesen=False)


def metadata(raw,image):
 """Input-shape units from every authored pose; not fabricated gameplay."""
 from prepare_wwf_roster_package_bounded_v1 import decode
 blob=C.Prior.packet(raw)[3];rows=[];cases=0;hist=Counter();stress=[]
 with T.context():
  _,trace=capture(raw,WF[0]);base=trace.seed
  for role in range(6):
   at=C.Prior.METADATA_OFFSETS_AT+2*role
   offset=int.from_bytes(raw[at:at+2],'little');meta=blob[offset:offset+1687]
   posecount=0;maximum=0
   for group in range(meta[0]):
    begin=meta[2+2*group];end=meta[4+2*group]if group+1<meta[0]else meta[1]
    for frame in range(end-begin):
     width,cells=decode(meta,group,frame);posecount+=1;maximum=max(maximum,len(cells))
     for face in(0,1):
      for rotation in(0,4,128,252):
       for queue in(0,77):
        seed=Clone.clone(base);m=seed.memory
        native_count=4 if (frame+group)%2 else 0;count=len(cells)+native_count
        m[0x6c0a]=4*count;m[0x6c08]=rotation;m[0x6c0b]=1;m[0x04ae]=queue
        m.ram[2][0x1eb5]=(frame+group)&1
        # Arbitrary stale attributes outside the produced span are retained
        # as inputs. TheirYisF8; the complete64Paint must still clean them.
        for logical in range(0,256,4):
         physical=(logical+rotation)&255
         for byte,value in enumerate((248,(logical*3)&255,(logical*37+role)&255,logical)):
          m[0x200+physical+byte]=value
        for index,(tile,attribute,x,y,page)in enumerate(cells):
         physical=(4*index+rotation)&255
         record=(160 if index%3 else 239,tile,attribute|(face<<6)|8,(width-x if face else x)&255)
         for byte,value in enumerate(record):m[0x200+physical+byte]=value
        for index in range(len(cells),count):
         physical=(4*index+rotation)&255
         for byte,value in enumerate((128,index,16|1,64)):m[0x200+physical+byte]=value
        hist[callback_pair(seed,raw,image)]+=1;cases+=1
   rows.append(dict(role=role,poses=posecount,facings=2,rotations=[0,4,128,252],
    queue_offsets=[0,77],maximum_cells=maximum,metadata_SHA256=H(meta)))
  assert sum(q['poses']for q in rows)==195 and cases==3120
  # Deliberately overapproximate dense OAM for an explicit worst-cost
  # unit. It is not asserted to be a source-owned WWF body pose.
  for count in(0,1,17,32,63):
   seed=Clone.clone(base);m=seed.memory
   m[0x6c0a]=count*4;m[0x6c08]=252;m[0x6c0b]=1;m[0x04ae]=77
   for logical in range(0,256,4):
    physical=(logical+252)&255
    m[0x200+physical]=160 if logical<count*4 else 248
    m[0x202+physical]=8
   saved=callback_pair(seed,raw,image);stress.append(dict(slots=count,all_attrs_own8=True,queue_full=True,saved=saved))
 return dict(passed=True,cases=cases,source_pose_records=195,rows=rows,savings=dict(hist),stress=stress,
  source_CPU_only=True,Mesen=False,
  scope='Declared OAM-input callback units, all195metadata poses/twofacings/fourrotations/twoqueue domains andstaleunusedattrs. Metadata shapes come fromsixsource records; units retain the actualHogan owning seed and are not natural gameplay or per-role loader proof.')


def save(out,key,value,raw,image):
 out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
 receipt=json.loads(out.read_text())if out.exists()else dict(passed=False,source_qualified=False,
  source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),stages={})
 assert receipt['parent_SHA256']==H(raw)and receipt['candidate_SHA256']==H(image)
 assert key not in receipt['stages'],('stage already durable',key)
 value=dict(value,executed_checker_SHA256=H(Path(__file__).read_bytes()),
  executed_checker_text=Path(__file__).read_text(),executed_checker_AST_SHA256=protocol(),
  source_SHA256=bindings())
 receipt['stages'][key]=value
 out.write_text(json.dumps(receipt,separators=(',',':')))
 print('WWF_SCAN_STAGE '+json.dumps(dict(stage=key,passed=value['passed'],
  parent_SHA256=H(raw),candidate_SHA256=H(image),receipt_SHA256=H(out.read_bytes()),
  result={k:v for k,v in value.items()if k not in('executed_checker_text','source_SHA256')}),separators=(',',':')),flush=True)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--stage',choices=('fit','fit_guard','callback','mains','metadata'),required=True)
 ap.add_argument('--names',nargs='+',default=list(WF))
 ap.add_argument('--output',type=Path,required=True)
 args=ap.parse_args();raw=parent();assert H(raw)==C.PARENT;image=C.compose(raw)
 if args.stage.startswith('fit'):
  save(args.output,args.stage,fit(raw,image),raw,image)
 elif args.stage=='callback':
  for name in args.names:
   save(args.output,'callback:'+name,callback(raw,image,(name,)),raw,image)
 elif args.stage=='mains':
  for name in args.names:
   save(args.output,'mains:'+name,mains(raw,image,(name,)),raw,image)
 else:save(args.output,'metadata',metadata(raw,image),raw,image)
