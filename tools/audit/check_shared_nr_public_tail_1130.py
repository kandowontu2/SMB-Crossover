"""Reproduce the Nr public tail proof with all fixtures held in memory."""
import argparse,json
from pathlib import Path
import compose_shared_nr_public_tail_1130 as C

def qualify(parent):
    from pathlib import Path
    import sys,json
    from collections import Counter
    sys.path.insert(0,'tools/audit')
    import prince_private_first_1129 as Asm
    import check_legacy_ui_weapon_dispatch_1130 as Q
    import check_shared_resolver_tail_1130 as Shared
    N,W=Q.N,Q.W
    raw=parent
    H=Q.Build.H; off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
    assemble=Asm.Pipe.Cold.Lift.assemble
    source='''asl a
    asl a
    sta $016c
    lda #$b6
    sta $016d
    tya
    tax
    pla
    pla
    pla
    tay
    plp
    pla
    pla
    lda #$cf
    sta $0162
    jmp $0163
    '''
    reset='''php
    pha
    lda $6002
    bne CheckSelected
    lda $730a
    cmp #4
    beq Own
    CheckSelected:
    lda $6002
    cmp #20
    beq Own
    cmp #21
    beq Own
    cmp #23
    beq Own
    pla
    plp
    jmp $a404
    '''
    rare='''txa
    tay
    tsx
    lda $0101,x
    adc $0102,x
    jmp $a4fb
    nop
    nop
    '''
    tail,_=assemble(source,{},0xa509)
    r,_=assemble(reset,dict(Own=0xa563),0xa533)
    p,_=assemble(rare,{},0xa555)
    assert (len(tail),len(r),len(p))==(27,34,14),(len(tail),len(r),len(p))
    old=raw[off(252,0xa509):off(252,0xa563)]
    table=raw[off(252,0xa51e):off(252,0xa52d)]
    new=tail+table+r+p
    assert len(new)==len(old)==90
    image=bytearray(raw);image[off(252,0xa509):off(252,0xa563)]=new
    assert raw[off(252,0xa4fe):off(252,0xa500)]==bytes.fromhex('1ea5')
    assert raw[off(252,0xa1e3):off(252,0xa1e5)]==bytes.fromhex('54a5')
    assert raw[off(221,0xa095):off(221,0xa097)]==bytes.fromhex('a932')
    image[off(252,0xa4fe):off(252,0xa500)]=bytes.fromhex('24a5')
    image[off(252,0xa1e3):off(252,0xa1e5)]=bytes.fromhex('55a5')
    image[off(221,0xa096)]=0x33
    image=bytes(image);assert C.compose(raw)==image and C.inverse(image)==raw
    allocation=C.ownership(raw);bundle=W.Symbols.bundle()
    print('PROTOTYPE',json.dumps(dict(parent=H(raw),candidate=H(image),tail=len(tail),span90=True,Reset_entry='A533',rare_entry='A555',hash='A524'),separators=(',',':')),flush=True)
    cuts=[];cutkeys=set()
    def one(code,owner,flags=0,p=0x69,kind='side',variant=0,capture=False,stage=(8,0,0),ix=0,iy=1):
     m=Q.seed(code,bundle)
     for tag in (1,2,3):m.ram[tag][0x1fe0:0x1ff0]=bytes(16)
     N.put(m,SelectedCharacter=owner,CurrentBank=161,CurrentBankC=221,RlVariant=variant,Cv3Variant=variant,Z2Variant=variant,MarioVariant=variant)
     m[0x5fe5]=flags;N.put(m,GameEngineSubroutine=stage[0],GamePauseStatus=stage[1],TimerControl=stage[2]);m.raw_page(1,161);m.raw_page(2,221)
     m[0x16a]=0;m[0x16c:0x16e]=(0xbc58 if kind=='side' else 0xa532+(code is image)).to_bytes(2,'little')
     c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=(217 if kind=='side' else 252),ix,iy,p,224;c.stPushWord(0x5aff)
     hits=Counter();stacks=[];pcset=set()
     for count in range(30000):
      if(c.pc,c.sp)==(0x5b00,224):break
      tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
      hits[tag,c.pc]+=1;pcset.add((tag,c.pc))
      if capture and((tag==252 and 0xa509<=c.pc<0xa563)or(0x15a<=c.pc<0x17b)):
       key=(tag,c.pc,c.sp,c.p&4,owner in(20,22,29,43),stage)
       if key not in cutkeys:cutkeys.add(key);cuts.append(Shared.clone(c))
      if(tag,c.pc)==(252,0xa509):
       ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
       outer=m[0x105+c.sp]|m[0x106+c.sp]<<8
       assert outer==0x16d,('unproved outer',owner,kind,hex(ret),hex(outer),c.sp)
       stacks.append((hex(ret),hex(outer),m[0x107+c.sp]))
      if kind=='reset'and(tag,c.pc)in((252,0xa563),(252,0xa404)):
       return dict(boundary=(tag,c.pc,c.a,c.x,c.y,c.p,c.sp),live=bytes(m[0x101+c.sp:0x200]),state=Q.state(m),smc=bytes(m[0x15a:0x17b]),hits=hits,cycles=c.processorCycles,stacks=stacks)
      assert m[c.pc],('BRK',owner,kind,hex(c.pc),m.rawtags)
      c.step()
     else:raise AssertionError(('bound',owner,kind,hex(c.pc),m.rawtags))
     return dict(regs=(c.a,c.x,c.y,c.p,c.sp),state=Q.state(m),smc=bytes(m[0x15a:0x17b]),live=bytes(m[0x101+c.sp:0x200]),hits=hits,cycles=c.processorCycles,stacks=stacks)
    def same(a,z,owner):
     assert a['regs']==z['regs']and a['state']==z['state']and a['smc']==z['smc']and a['live']==z['live'],('difference',owner,[k for k in('regs','state','smc','live')if a[k]!=z[k]])
    costs=Counter();cases=0
    for owner in range(256):
     for flags in(0,32,64,255):
      for p in(0x20,0x69,0xed):
       a=one(raw,owner,flags,p);z=one(image,owner,flags,p,capture=p==0x69 and flags==0 and owner in(0,20,22,29,43))
       same(a,z,owner);costs[owner,z['cycles']-a['cycles']]+=1;cases+=1
    print('SIDE_SELECTOR_MATRIX',cases,flush=True)
    for owner in(0,2,9,10,20,22,27,29,31,33,35,38,41,43):
     for p in range(256):
      flags=32 if owner==9 else 0
      a=one(raw,owner,flags,p,ix=5,iy=6);z=one(image,owner,flags,p,ix=5,iy=6)
      same(a,z,owner);cases+=1
    print('SIDE_ALL_STATUS_MATRIX',cases,flush=True)
    for owner in(2,9,10,20,21,22,23,24,25,26,27,29,31,33,35,36,38,41,43):
     for stage in((7,0,0),(9,0,0),(8,1,0),(8,0,1)):
      a=one(raw,owner,32,stage=stage);z=one(image,owner,32,stage=stage,capture=owner in(22,29))
      same(a,z,owner);cases+=1
    print('SIDE_COLD_PAUSE_FOREIGN',cases,flush=True)
    resetpairs=0
    for owner in range(256):
     for variant in(0,1,4):
      for p in(0x20,0x69,0xed):
       a=one(raw,owner,p=p,kind='reset',variant=variant);z=one(image,owner,p=p,kind='reset',variant=variant,capture=p==0x69 and owner in(0,20,22))
       assert a['boundary']==z['boundary']and a['live']==z['live']and a['state']==z['state'],('reset boundary',owner,variant)
       assert[(i,x,y)for i,(x,y)in enumerate(zip(a['smc'],z['smc']))if x!=y]==[(0x16c-0x15a,0x32,0x33)]
       resetpairs+=1
    print('RESET_BOUNDARIES',resetpairs,flush=True)
    isrs=Shared.interrupts(raw,cuts)
    print('ISR',json.dumps(isrs,separators=(',',':')),flush=True)
    names=('NrMovement','NrGraphics','NrDraw','NrPortrait','NrWeapons','NrInjury','NrLegacyInjuryStatus','NrDeathStart','NrDeath','NrVisible','NrHead','NrBody','NrAdder','NrBox','NrSide')
    entries=[W.address(bundle,n)for n in names]
    callers=[0xa0e6,0xa147,0xa1a8,0xa209,0xa26a,0xa2cb,0xa353,0xa3b4,0xa415,0xa476,0xa4d7,0xa5d7,0xa64c,0xa6af,0xaadf]
    assert len(set(callers))==len(set(table))==15
    for row,pc in enumerate(callers):
     assert raw[off(252,pc):off(252,pc)+3]==bytes.fromhex('20cca1')
     assert table[row]==(((pc+2)&255)+((pc+2)>>8)+1)&255
    protocol_pairs=0;proto_cost=Counter()
    def proto(code,row,owner,p=0x69,flags=0,base=161,mapc=221):
     m=Q.seed(code,bundle);N.put(m,SelectedCharacter=owner,CurrentBank=base,CurrentBankC=mapc)
     m.raw_page(1,base);m.raw_page(2,mapc);m[0x5fe5]=flags
     m[0x16a]=owner;m[0x16c:0x16e]=entries[row].to_bytes(2,'little')
     c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=252,71,37,p,224;c.stPushWord(0x5aff)
     callback=None
     for _ in range(1000):
      if(c.pc,c.sp)==(0x5b00,224):break
      tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
      if(tag,c.pc)==(252,0xa509):
       assert(m[0x101+c.sp]|m[0x102+c.sp]<<8)==callers[row]+2
       assert(m[0x105+c.sp]|m[0x106+c.sp]<<8)==0x16d
       assert m[0x107+c.sp]==base
      if(tag,c.pc)==(207,0xb600+16*row):
       assert callback is None
       callback=((c.a,c.x,c.y,c.p),c.sp,bytes(m[0x101+c.sp:0x200]),tuple(m.rawtags))
       # Explicit unchanged callback fixture: preserve the original rows/owner
       # selection, exercise real transport return with nontrivial AXYP output.
       c.a,c.x,c.y,c.p=0xa7,0x54,0xa5,(p^0xc5)|0x30
       c.pc=(c.stPopWord()+1)&65535;c.processorCycles+=6
      else:
       assert m[c.pc],('protoBRK',row,owner,hex(c.pc));c.step()
     else:raise AssertionError(('proto bound',row,owner,hex(c.pc)))
     assert callback is not None,('no public callback',row,owner,hex(c.pc))
     return dict(callback=callback,regs=(c.a,c.x,c.y,c.p,c.sp),live=bytes(m[0x101+c.sp:0x200]),state=Q.state(m),smc=bytes(m[0x15a:0x17b]),cycles=c.processorCycles)
    owners=[2,9,10,22,24,25]+[x for x in range(27,256)if x!=41]
    for row in range(15):
     for owner in owners:
      for p in(0x20,0x69,0xed):
       flags=32 if owner==9 else 0
       a=proto(raw,row,owner,p,flags);z=proto(image,row,owner,p,flags)
       assert a['callback'][0]==z['callback'][0]and a['callback'][3]==z['callback'][3]
       assert z['callback'][1]==a['callback'][1]+3
       assert a['callback'][2][:3]==bytes.fromhex('6d01fc')and a['callback'][2][3:]==z['callback'][2]
       for k in('regs','live','state','smc'):assert a[k]==z[k],('protocol',k,row,owner,p)
       assert z['cycles']-a['cycles']==-30
       protocol_pairs+=1
    print('ALL15_PROTOCOL',protocol_pairs,flush=True)
    maps=[0,1,2,3]+list(range(128,256))
    for base in maps:
     for row in(0,12,13,14):
      for owner in(2,22,29,43):
       a=proto(raw,row,owner,base=base,mapc=base);z=proto(image,row,owner,base=base,mapc=base)
       for k in('regs','live','state','smc'):assert a[k]==z[k],('maps',k,base,row,owner)
       protocol_pairs+=1
    print('ALL_MAPS_PROTOCOL',protocol_pairs,flush=True)
    from unittest.mock import patch
    class Watch(N.Bus):
     def __getitem__(self,at):
      if isinstance(at,int)and at==0x16c and getattr(self,'watch',False):self.dead_reads.append(self.tracepc)
      return super().__getitem__(at)
    def reset_live(code,owner,variant,p=0x69):
     with patch.object(N,'Bus',Watch):m=Q.seed(code,bundle)
     N.put(m,SelectedCharacter=owner,MarioVariant=variant,CurrentBank=161)
     m.raw_page(1,161);m[0x16a]=85;m[0x16c:0x16e]=(0xa532+(code is image)).to_bytes(2,'little')
     c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=252,71,37,p,224;c.stPushWord(0x5aff)
     armed=False
     for _ in range(3000):
      tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
      if(tag,c.pc)in((252,0xa563),(252,0xa404))and not armed:
       m.watch=True;m.dead_reads=[];armed=True;m.writes.clear()
      m.tracepc=(tag,c.pc)
      assert m[c.pc],('resetliveBRK',owner,hex(c.pc));c.step()
      if armed and any(w[0]==0x16c for w in m.writes):
       m.watch=False
       assert not m.dead_reads,('live entry pointer',owner,m.dead_reads)
       return((c.pc,c.a,c.x,c.y,c.p,c.sp),bytes(m[0x101+c.sp:0x200]),bytes(m[0x15a:0x17b]),Q.state(m))
     raise AssertionError(('resetlive bound',owner,hex(c.pc)))
    reset_pairs=0
    for owner in range(256):
     for variant in(0,1,4):
      assert reset_live(raw,owner,variant)==reset_live(image,owner,variant),('Resetlive',owner,variant)
      reset_pairs+=1
    print('RESET_POINTER_LIVENESS',reset_pairs,flush=True)
    import profile_sonic_empty_cpu_1110 as O
    from unittest.mock import patch
    class MainTrace:
     def __init__(self,m):self.m=m;self.collapsed=0
     def run(self,c,stop):
      m=self.m
      for _ in range(500000):
       if(c.pc,c.sp)==stop:return
       tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
       if(tag,c.pc)==(252,0xa509):
        assert (m[0x105+c.sp]|m[0x106+c.sp]<<8)==0x16d,('actual Main unsafe frame',hex(c.pc),c.sp)
        self.collapsed+=1
       assert m[c.pc],('MainBRK',hex(c.pc),m.rawtags);c.step()
      raise AssertionError('Main bound')
    class LongBoot:
     def __init__(self,m):self.m=m
     def run(self,c,stop):
      for _ in range(4000000):
       if(c.pc,c.sp)==stop:return
       assert self.m[c.pc],('bootBRK',hex(c.pc));c.step()
      raise AssertionError(('long boot bound',hex(c.pc)))
    def boot(code,slot,select):
     with patch.object(N,'Bus',W.ControllerBus):m=O.UI.seed(dict(bundle,raw=code),slot)
     for _ in range(select):O.UI.key(m,32)
     ident=(N.get(m,'SelectedCharacter'),O.UI.menu_name(m)[0])
     start=O.UI.key(m,16)
     N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=start['A'],x=start['X'],y=start['Y'],p=start['P'])
     N.invoke(m,'PauseRoutine',a=0)
     for _ in range(400):
      if tuple(N.get(m,f)for f in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176):break
      O.main_step(m,0,LongBoot(m))
     else:raise AssertionError(('boot bound',ident))
     for _ in range(4):O.main_step(m,0)
     return m,ident
    openings=[]
    for slot,select in((0,0),(9,0),(2,0),(9,2),(21,0),(21,1),(21,2),(21,3),(28,0),(26,0),(15,0),(15,1),(15,2),(25,3),(29,1),(30,0),(31,0)):
     a,ident=boot(raw,slot,select);z,ident2=boot(image,slot,select);assert ident==ident2
     deltas=[];collapsed=0
     for pad in(0,)*4+(1,)*4+(129,)+(1,)*4+(64,)+(0,)*2:
      ta,tz=MainTrace(a),MainTrace(z)
      ca,na=O.main_step(a,pad,ta);cz,nz=O.main_step(z,pad,tz)
      assert Q.state(a)==Q.state(z)and bytes(a[0x15a:0x17b])==bytes(z[0x15a:0x17b]),('cold Main application',ident,pad)
      assert na==nz,('cold Main NMI',ident,pad)
      deltas.append(cz-ca);collapsed+=tz.collapsed
     row=dict(identity=ident,slot=slot,select=select,Main=len(deltas),deltas=deltas,collapsed=collapsed)
     openings.append(row);print('COLD_MAIN',json.dumps(row,separators=(',',':')),flush=True)
    
    
    proof=dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),canonical_inverse_exact=C.inverse(image)==raw,
     source_CPU_only=True,Mesen=False,installed=False,outputs=2,
     extents=[dict(file=at,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new))for at,old,new in C.static_extents()],
     ownership=allocation,finite=dict(Side_pairs=cases,all256_selectors=True,all256_status_on14_owners=True,
     Side_flags=[0,32,64,255],paused_cold_foreign_fallbacks=True,Reset_boundary_pairs=resetpairs,
     all15_row_nested_transport_pairs=protocol_pairs,all132_legal_maps=True,Reset_pointer_liveness_pairs=reset_pairs),
     ISR=isrs,cold_openings=openings,cold_Main=sum(x['Main']for x in openings),
     preserved='Returned AXYP/SP/livepage1/all33SMC including0162 and0179, native data, all WRAM, mapper and ordered PPU state',
     callback_fixture='All15-row primitive stops at unchanged CF public callback; returns declared nontrivial AXYP through real SFC epilogue. Actual owning services execute in Side/cold-Main cohorts.',
     stack_contract='Known15 selector JSR return +savedY/P +016D return +savedcallerbank. Only completed [016D,FC] frame removed; each actual cold Main checks016D before collapse.',
     Source_scope='All selector/alternate and owning service bytes unchanged; no trust stamp or header bypass introduced.',
     performance_unit='30 CPUcycles per admitted callback; source full-Main totals recorded separately. Native physical cadence requires root Mesen.',
     source_SHA256={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,Q,Shared,Asm)})
    proof['source_SHA256'][Path(__file__).name]=H(Path(__file__).read_bytes())
    return image,proof

def reader_qualification(raw,image,floor_path):
    import prince_private_first_1129 as Legacy
    import compose_prince_floor_current_1130 as Floor
    floor=floor_path.read_bytes()
    assert C.H(raw)==C.PARENT and C.H(floor)==Floor.CANDIDATE
    assert C.Header.extract(raw)==Legacy.extract(raw)
    before=C.Header.extract(floor)
    mounted=C.compose(floor)
    assert C.inverse(mounted,expected_parent=Floor.CANDIDATE)==floor
    assert C.inverse(image,expected_parent=C.PARENT)==raw
    assert C.Header.extract(mounted)==before
    assert mounted[1048592:]==floor[1048592:]
    # Apply the exact retained, independently qualified floor delta in the
    # opposite order. This proves commutation without expanding/repacking
    # any private carrier or changing historical format constants.
    native_extents=C.static_extents()
    opposite=bytearray(image);floor_delta=0
    for at,(old,new)in enumerate(zip(raw,floor,strict=True)):
        if old!=new:
            assert not any(start<=at<start+len(pre)for start,pre,_ in native_extents)
            opposite[at]=new;floor_delta+=1
    assert bytes(opposite)==mounted
    allowed=set(at for start,old,_ in native_extents for at in range(start,start+len(old)))
    assert all(a==b or at in allowed for at,(a,b)in enumerate(zip(floor,mounted,strict=True)))
    return dict(passed=True,old_f7_SHA256=C.H(raw),compact_floor_SHA256=C.H(floor),
        mounted_floor_SHA256=C.H(mounted),candidate_f7_unchanged=C.H(image),
        old_reader_and_direct_reader_exact_on_f7=True,direct_compact_reader_ownership=True,
        compact_floor_roundtrip_exact=True,old_f7_roundtrip_exact=True,
        only_four_native_extents=True,all_CHR_and_decoded_parts_unchanged=True,
        exact_retained_floor_delta_bytes=floor_delta,compose_orders_commute=True,
        no_historical_constants_patched_or_inverse_expansion=True,
        ownership_floor=C.ownership(floor))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path,default=Path('build/shared-ff-validation-1130/candidate.nes'))
    ap.add_argument('--output',type=Path)
    ap.add_argument('--floor',type=Path,default=Path('build/prince-floor-current-1130/candidate.nes'))
    ap.add_argument('--boundary-recheck',action='store_true')
    args=ap.parse_args()
    raw=args.parent.read_bytes()
    if args.boundary_recheck:
        assert args.output is not None
        image=(args.output/'candidate.nes').read_bytes()
        proof=json.loads((args.output/'receipt.json').read_text())
        assert proof['passed']and C.compose(raw)==image and C.inverse(image)==raw
        assert proof['candidate_SHA256']==C.H(image)and proof['parent_SHA256']==C.H(raw)
        proof.pop('runtime_qualification_source_SHA256',None)
        proof['reader_only_adaptation_runtime_bytes_unchanged']=True
    else:image,proof=qualify(raw)
    proof['ownership']=C.ownership(raw)
    proof['reader_compatibility']=reader_qualification(raw,image,args.floor)
    import compose_prince_floor_current_1130 as Floor
    for module in(C,C.Header,Floor):
        proof['source_SHA256'][Path(module.__file__).name]=C.H(Path(module.__file__).read_bytes())
    proof['source_SHA256'][Path(__file__).name]=C.H(Path(__file__).read_bytes())
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        target=args.output/'candidate.nes'
        if target.exists():assert target.read_bytes()==image,'Frozen Nr candidate differs'
        else:target.write_bytes(image)
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    else:proof['outputs']=0
    print('NR_TAIL_RESULT '+json.dumps({k:v for k,v in proof.items()if k not in('cold_openings','source_SHA256')},separators=(',',':')),flush=True)

if __name__=='__main__':main()
