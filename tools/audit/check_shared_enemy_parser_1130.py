"""Reproduce the local enemy-parser proof; persist one receipt and no ROM."""
import argparse,json
from pathlib import Path
import compose_shared_enemy_parser_1130 as C

def qualify(parent):
    from pathlib import Path
    from collections import Counter
    from unittest.mock import patch
    import sys,json
    sys.path.insert(0,'tools/audit')
    import check_legacy_ui_weapon_dispatch_1130 as Q
    import compose_shared_nr_public_tail_1130 as Nr
    import profile_sonic_empty_cpu_1110 as O
    import profile_roster_empty_draw_1123 as Roster
    N,W=Q.N,Q.W
    raw=parent
    off=lambda b,p:16+(b&127)*8192+(p&8191)
    old=raw[off(2,0xa68d):off(2,0xa6a1)]
    assert old==bytes.fromhex('ad200718693029f0850aad1e0769008509ac3c07')
    new=old[-3:]+old[3:4]+old[:3]+old[4:-3]
    trial=bytearray(raw);trial[off(2,0xa68d):off(2,0xa6a1)]=new
    
    assert raw[off(2,0xa679):off(2,0xa683)]==bytes.fromhex('290fc90ef00ee005900a')
    trial[off(2,0xa679):off(2,0xa683)]=bytes.fromhex('e0059014290fc90ef00d')
    trial=bytes(trial)
    
    
    assert C.compose(raw)==trial and C.inverse(trial)==raw
    allocation=C.ownership(raw)
    pair=[]
    for image in(raw,trial):
     c=N.NesMPU(memory=bytearray(65536));c.memory[0xa000:0xc000]=image[off(2,0xa000):off(2,0xa000)+8192];pair.append(c)
    def result(c):
     return((c.a,c.x,c.y,c.p,c.sp,c.pc),bytes(c.memory[:0x800]))
    def unit(screen,page,offset,p,kind):
     out=[];cost=[]
     if kind=='normal':p&=254
     for gen,c in enumerate(pair):
      c.memory[0x720]=screen;c.memory[0x71e]=page;c.memory[0x73c]=offset;c.memory[9:11]=b'\x55\xaa'
      c.pc=(0xa691 if kind=='normal' else 0xa690 if kind=='row' else 0xa68d)if gen else 0xa68d
      c.a,c.x,c.y,c.p,c.sp=0x81,0x76,(offset^255 if kind=='prefix'else offset),p,224
      before=c.processorCycles
      for _ in range(20):
       if c.pc==0xa6a2:break
       c.step()
      else:raise AssertionError('unit bound')
      out.append(result(c));cost.append(c.processorCycles-before)
     assert out[0]==out[1],('unit',screen,page,offset,p,kind)
     assert cost[1]-cost[0]==dict(normal=-6,row=-4,prefix=0)[kind]
    units=0
    for kind in('normal','row','prefix'):
     for screen in range(256):
      for page in range(256):unit(screen,page,73,0x69,kind);units+=1
     for offset in range(256):
      for p in range(256):
       for screen in(0xcf,0xd0):unit(screen,255,offset,p,kind);units+=1
    print('CALC_UNIT',units,flush=True)
    def precheck(first,second,slot,offset):
     out=[];cost=[];entry=[]
     for gen,c in enumerate(pair):
      c.memory[0xd8:0xda]=bytes.fromhex('0002')
      c.memory[0x200+offset]=first;c.memory[0x200+((offset+1)&255)]=second
      c.memory[0x720]=0xd0;c.memory[0x71e]=255;c.memory[0x73c]=offset;c.memory[9:11]=b'\x55\xaa'
      c.pc=0xa66d;c.a,c.x,c.y,c.p,c.sp=0x81,slot,0x24,0x69,224;c.stPushWord(0x5aff)
      before=c.processorCycles
      for _ in range(50):
       if c.pc in(0xa73f,0xa6a2,0x5b00):break
       if(gen and c.pc==0xa691):assert c.y==offset and not c.p&1
       if(gen and c.pc==0xa690):assert c.y==offset
       c.step()
      else:raise AssertionError(('precheck bound',first,second,slot,offset,hex(c.pc)))
      out.append(result(c));cost.append(c.processorCycles-before)
     assert out[0]==out[1],('precheck',first,second,slot,offset,out)
     expected=0 if first==255 or slot>=5 else(-8 if first&15==14 else-12)
     assert cost[1]-cost[0]==expected,('precheck cost',first,second,slot,offset,cost,expected)
    cases=0
    for first in range(256):
     for second in range(256):
      for slot in(0,4,5):
       for offset in(0,255):precheck(first,second,slot,offset);cases+=1
    print('PROVEN_Y_C_ALL_BYTE_DATA',cases,flush=True)
    class Trace:
     def __init__(self,m):self.m=m;self.outer=[];self.parser=[];self.costs=Counter();self.entries=Counter();self.slotwork=[];self.native=0
     def run(self,c,stop):
      m=self.m;active=None;child=None;before=None
      for _ in range(500000):
       if(c.pc,c.sp)==stop:
        assert active is None and child is None
        return
       tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
       if(tag,c.pc)==(128,0xa260):
        assert active is None
        ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
        active=(c.processorCycles,c.sp,c.x,ret+1,N.get(m,'Enemy_Flag',c.x),m[0x722])
        before=(m[0x73c],m[0x73d],m[0x73e],m[0x6c9],m[0x6cb],m[0x55c])
       if(tag,c.pc)==(130,0xa5e6)and child is None:
        child=(c.processorCycles,c.sp,c.x);self.entries['ProcLoopCommand']+=1
       if child and(c.pc,c.sp)==(0x16e,child[1]+2):
        self.parser.append(c.processorCycles-child[0]);child=None
       if active and(c.pc,c.sp)==(active[3],active[1]+2):
        self.outer.append(c.processorCycles-active[0])
        after=(m[0x73c],m[0x73d],m[0x73e],m[0x6c9],m[0x6cb],m[0x55c])
        self.slotwork.append((active[2],active[4],before,after,m[0x5d+active[2]],m[0x76+active[2]]))
        active=None
       assert m[c.pc],('MainBRK',hex(c.pc),m.rawtags);c.step()
      raise AssertionError('Mainbound')
    rows=[]
    bundle=W.Symbols.bundle()
    for name in('MARIO','BASS'):
     with patch.dict(Roster.ROSTER,{name:Roster.ROSTER[name]}):
      a=Roster.start(raw,bundle,name);z=Roster.start(trial,bundle,name)
     delta=[];outer=[];parser=[];slots=[]
     for pad in(0,)*4+(1,)*4:
      ta,tz=Trace(a),Trace(z)
      ca,na=O.main_step(a,pad,ta);cz,nz=O.main_step(z,pad,tz)
      assert Q.state(a)==Q.state(z)and bytes(a[0x15a:0x17b])==bytes(z[0x15a:0x17b])
      assert na==nz and ta.slotwork==tz.slotwork
      assert len(ta.outer)==len(tz.outer)==6
      delta.append(cz-ca);outer+=ta.outer;parser+=ta.parser;slots=ta.slotwork
     rows.append(dict(name=name,Main=8,Main_deltas=delta,outer_min_max=[min(outer),max(outer)],parser_min_max=[min(parser),max(parser)],outer_counts=dict(Counter(outer)),parser_counts=dict(Counter(parser)),last_slots=slots))
     print('ACTUAL_PROFILE',json.dumps(rows[-1],separators=(',',':')),flush=True)
    
    a=Roster.start(raw,bundle,'MARIO');z=Roster.start(trial,bundle,'MARIO')
    spawn=None;active=0;natural=[]
    for frame in range(120):
     ta,tz=Trace(a),Trace(z);ca,na=O.main_step(a,1,ta);cz,nz=O.main_step(z,1,tz)
     assert Q.state(a)==Q.state(z)and bytes(a[0x15a:0x17b])==bytes(z[0x15a:0x17b])and na==nz
     assert ta.slotwork==tz.slotwork
     if any(O.flags(a))and spawn is None:spawn=frame+1
     if any(v[1]for v in ta.slotwork):active+=1
     natural.append(cz-ca)
     if spawn is not None and frame+1>=spawn+8:break
    assert spawn is not None and active>0,(spawn,active)
    print('NATURAL_SPAWN',json.dumps(dict(Main=len(natural),first_spawn_Main=spawn,Main_with_active_slots=active,delta_hist=dict(Counter(natural))),separators=(',',':')),flush=True)
    import check_shared_resolver_tail_1130 as Shared
    from unittest.mock import patch
    cuts=[];seen=set()
    for first,second,slot,offset in((0x86,0,0,0),(0x0e,0,0,255),(0x0e,0,5,0),(0x86,0x2e,5,255),(0x86,0,5,0),(255,0,0,0)):
     m=Q.seed(trial,W.Symbols.bundle());N.put(m,CurrentBank=130,CurrentBankC=221,SelectedCharacter=0)
     m.raw_page(1,130);m.raw_page(2,221)
     m[0xd8:0xda]=bytes.fromhex('0002');m[0x200+offset]=first;m[0x200+((offset+1)&255)]=second
     m[0x720]=0xd0;m[0x71e]=255;m[0x73c]=offset
     c=N.NesMPU(memory=m,pc=0xa66d);c.a,c.x,c.y,c.p,c.sp=0x81,slot,0x24,0x69,224;c.stPushWord(0x5aff)
     for _ in range(50):
      if c.pc in(0xa73f,0xa6a2,0x5b00):break
      if 0xa679<=c.pc<0xa6a2:
       key=(c.pc,c.p&4,first&15,slot,offset)
       if key not in seen:seen.add(key);cuts.append(Shared.clone(c))
      c.step()
     else:raise AssertionError('snapshot bound')
    isr=Shared.interrupts(raw,cuts)
    # Confirm the live parser inputs across each actual vector as well as the
    # shared scratch/transport fields covered by Shared.interrupts.
    fields=(0xd8,0xd9,0x71e,0x720,0x73c)
    for sample in cuts:
     for kind in('nmi','irq'):
      c=Shared.clone(sample);before=tuple(c.memory[a]for a in fields);stop=c.pc,c.sp
      if kind=='nmi':c.nmi()
      else:c.irq()
      for _ in range(100000):
       if(c.pc,c.sp)==stop:break
       assert c.memory[c.pc];c.step()
      else:raise AssertionError('vector input bound')
      assert tuple(c.memory[a]for a in fields)==before
    print('LOCAL_IRQ_PROOF',json.dumps(dict(parent=Nr.H(raw),candidate=Nr.H(trial),ISR=isr,live_parser_inputs_preserved=list(fields),outputs=0),separators=(',',':')),flush=True)
    # Full byte-level ingress census, including the small reordered predicate.
    far=[];near=[];relative=[];page=raw[off(2,0xa000):off(2,0xa000)+8192]
    for bank in range(128):
     p=raw[16+bank*8192:16+(bank+1)*8192]
     for i in range(8180):
      if(p[i]==p[i+5]==p[i+10]==169 and p[i+2:i+5]==bytes.fromhex('8d6c01')and p[i+7:i+10]==bytes.fromhex('8d6d01')and p[i+11]==130):
       t=p[i+1]|p[i+6]<<8
       if 0xa679<=t<0xa6a2:far.append((bank,i,t))
     if bank in(2,126,127):
      for i in range(8190):
       t=p[i+1]|p[i+2]<<8
       if p[i]in(32,76)and 0xa679<=t<0xa6a2:near.append((bank,i,t))
    for pc in range(0xa679-128,0xa6a2+128):
     if page[pc&8191]in(16,48,80,112,144,176,208,240):
      d=page[(pc+1)&8191];t=pc+2+(d if d<128 else d-256)
      if 0xa679<=t<0xa6a2:relative.append((pc,t))
    assert not far and not near
    assert relative==[(0xa674,0xa679),(0xa67d,0xa68d),(0xa681,0xa68d),(0xa68a,0xa68d)],relative
    import prince_cold_header_compact_1130 as Header
    for data in(raw[1048592:],*Header.extract(raw)[0]):
     for i in range(len(data)-11):
      if(data[i]==data[i+5]==data[i+10]==169 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==130):
       t=data[i+1]|data[i+6]<<8
       assert not 0xa679<=t<0xa6a2
    pub=raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
     ix=pub[0x1975+row];t=pub[0x18e5+row]|pub[0x1a05+ix]<<8
     assert not(pub[0x1a33+ix]==130 and 0xa679<=t<0xa6a2)
    bundle=W.Symbols.bundle()
    for count,bs in((192,'RdaLowerBankTable'),(32,'RdaUpperRawBankTable')):
     at=W.location(bundle,bs);assert all(x&127!=2 for x in raw[at:at+count])
    print('LOCAL_INGRESS_PROOF',json.dumps(dict(relative=[[hex(a),hex(b)]for a,b in relative],no_native_far_near_public144_or_RDA224=True,CHR_and_four_private_chunks_no_call_prefix=True,fast_Y_loaded_at_A66D=True,normal_C_from_CPX5_BCC=True,exact_post_INY_state=True,outputs=0),separators=(',',':')),flush=True)
    
    proof=dict(passed=True,parent_SHA256=Nr.H(raw),candidate_SHA256=Nr.H(trial),
     canonical_pins=dict(parent=C.PARENT,candidate=C.CANDIDATE),
     inverse_exact=C.inverse(trial)==raw,ownership=allocation,
     finite=dict(calc_flag_Y_pairs=units,full_precheck_byte_data_pairs=cases,total_pairs=units+cases,
     ordinary_slots_C_zero_from_CPX5_BCC=True,Y_unchanged_since_A66D=True,
     post_INY_all_AXYP_SP_native_data_exact=True),
     actual_openings=rows,opening_Main=sum(x['Main']for x in rows),
     natural_spawn=dict(Main=len(natural),first_spawn_Main=spawn,Main_with_active_slots=active,
     exact_application_all33_SMC_mapper_and_PPU=True,delta_histogram=dict(Counter(natural))),
     interrupts=isr,live_parser_inputs_preserved=list(fields),
     extents=[dict(file=at,bytes=len(old),old_hex=old.hex(),new_hex=new.hex())for at,old,new in C.static_extents()],
     source_only=True,Mesen=False,installed=False,ROM_copies_written=0,outputs=1,
     limits=['Plain calc matrices stop after the original INY; precheck tests run the real byte parser to that same continuation, frenzy entry or original return.',
     'Natural startup and spawn comparisons run real Main/NMI with ordinary controller input.',
     'Physical cadence and complete-stage traversal require root native qualification.'])
    proof['source_SHA256']={Path(m.__file__).name:C.H(Path(m.__file__).read_bytes())for m in(C,Q,N,W,Nr,O,Roster,Shared,C.Header)}
    proof['source_SHA256'][Path(__file__).name]=C.H(Path(__file__).read_bytes())
    return proof

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    if args.parent:raw=args.parent.read_bytes()
    else:
        import compose_shared_nr_public_tail_1130 as Nr
        raw=Nr.compose(Path('build/prince-floor-current-1130/candidate.nes').read_bytes())
        assert C.H(raw)==C.PARENT,'Exact retained5f input'
    proof=qualify(raw)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('ENEMY_PARSER_RESULT '+json.dumps({k:v for k,v in proof.items()if k not in('actual_openings','source_SHA256')},separators=(',',':')),flush=True)

if __name__=='__main__':main()
