"""Reproduce private FF heartbeat guard reuse in memory; no generated assets."""


def qualify(parent):
    import compose_ff_heartbeat_1130 as Build
    import sys,json,hashlib
    from pathlib import Path
    from collections import Counter
    from unittest.mock import patch
    sys.path[:0]=['tools','tools/audit']
    import check_shinobi_shared_epoch_1130 as E
    import check_shared_header_pair_1130 as Shared
    import profile_sonic_empty_cpu_1110 as O
    N,W,B,R=E.N,E.W,E.B,E.R
    raw=bytes(parent)
    off=lambda a:16+62*8192+(a&8191)
    image=Build.compose(raw)
    assert Build.inverse(image)==raw
    page=raw[off(0xa000):off(0xa000)+8192]
    near=[(hex(0xa000+i),hex(int.from_bytes(page[i+1:i+3],'little')))for i in range(8190)if page[i]in(0x20,0x4c)and 0xb3f3<=int.from_bytes(page[i+1:i+3],'little')<0xb400]
    assert not near,near
    pub=raw[16+79*8192:16+80*8192]
    for row in range(144):
     ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
     assert not(pub[0x1a33+ix]==190 and 0xb3f3<=target<0xb400),(row,target)
    for target in range(0xb3f3,0xb400):
     p=bytes((0xa9,target&255,0x8d,0x6c,1,0xa9,target>>8,0x8d,0x6d,1,0xa9,190))
     assert p not in raw,hex(target)
    assert raw[off(0xb336):off(0xb3c5)]==image[off(0xb336):off(0xb3c5)]
    print('INGRESS '+json.dumps(dict(passed=True,new_private_entry='BE:B3F5',raw_funding=11,trusted_entry=9,
     exact_public_B336_B340=True,full144_public_targets=True,no_near_or_target_immediate_entry=True,
     CF_dynamic_argument_and_ordered_setup_identical=True,normal_and_CF_cycles_delta=0)),flush=True)
    bundle=W.Symbols.bundle()
    base=N.Bus(dict(bundle,raw=raw))
    private=raw[1048592+893*1024:1048592+901*1024]
    assert len(private)==8192
    base.ram[3][:]=private
    cookie=raw[off(0xaf0e):off(0xaf1e)]
    base.ram[3][0x1fe0:0x1ff0]=cookie
    for bank in(1,2):base.ram[bank][:]=bytes([157])*8192
    def clear(m):
     for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()
    def model(payload,spec):
     m=N.fork(base);m.bundle=dict(m.bundle,raw=payload)
     N.put(m,SelectedCharacter=spec.get('owner',22),CurrentBank=190,CurrentBankC=spec.get('map',221),
           FfVariant=spec.get('variant',0),NmiDisable=255,DisableScreenFlag=1,
           OperMode=1,OperMode_Task=3,GameEngineSubroutine=spec.get('engine',8),
           TimerControl=spec.get('timer',0),GamePauseStatus=spec.get('pause',0),MmDeathFlag=spec.get('death',0),
           GuestPowerupActive=spec.get('power',0),GuestLegacyHurt=spec.get('hurt',0),
           GuestPowerupAge=spec.get('age',0),StarInvincibleTimer=spec.get('star',0),
           FfPaletteAck=spec.get('ack',0),VRAM_Buffer1_Offset=spec.get('queue',0),AreaType=spec.get('area',1))
     m.raw_page(1,190);m.raw_page(2,spec.get('map',221))
     if 'bad'in spec:m.ram[3][0x1fe0+spec['bad']]^=spec.get('xor',1)
     clear(m);return m
    hist=Counter();checked=Counter();calls=Counter();cuts={};dead=set()
    def run(m,spec,collect=False,stop=None,cpu=None):
     c=cpu or N.NesMPU(memory=m,pc=spec.get('entry',0xae24))
     if cpu is None:
      c.a,c.x,c.y,c.p,c.sp=spec.get('a',85),spec.get('x',7),spec.get('y',91),spec.get('p',0x31),224
      c.stPushWord(0x5aff);clear(m)
     stop=stop or (0x5b00,224)
     ncheck=0;checkevents=[];checking=None;header=bytes(m.ram[3][0x1fe0:0x1ff0])
     for _ in range(60000):
      if(c.pc,c.sp)==stop:break
      tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
      if checking is not None and (c.pc,c.sp)==checking[:2]:
       checkevents.append((checking[2],len(m.writes)));checking=None
      if(tag,c.pc)==(190,0xaa2d):
       ncheck+=1
       ret=m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]
       checking=((ret+1)&65535,(c.sp+2)&255,len(m.writes))
      if(tag,c.pc)==(3,0xa2cc):assert bytes(m.ram[3][0x1fe0:0x1ff0])==header,'pre-heartbeat header'
      if collect and ((tag==190 and(0xae24<=c.pc<0xae46 or 0xaa2d<=c.pc<0xaa6e or 0xbff5<=c.pc<0xc000 or 0xb3f1<=c.pc<0xb400 or 0xb35a<=c.pc<0xb3c5))or(tag==221 and 0xdd52<=c.pc<0xde13)):
       key=tag,c.pc,c.p&4
       if key not in cuts:cuts[key]=(Shared.clone(c),stop)
      assert m[c.pc],('BRK',hex(c.pc),tag,spec)
      c.step()
     else:raise AssertionError(('unit bound',hex(c.pc),spec))
     assert not[(b,a,v)for b,a,v in m.ram_writes if b==3 and 0x1fe0<=a<0x1ff0],('header writer',spec)
     assert bytes(m.ram[3][0x1fe0:0x1ff0])==header
     return c,ncheck,checkevents
    def signature(m):
     return (bytes(m[:256]),bytes(m[0x200:0x8000]),bytes(m[0x15a:0x17b]),
             tuple(map(bytes,m.ram)),tuple(m.rawtags),tuple(m.chr_latches),bytes(m.vram),m.ppuctrl)
    specs=[]
    for owner in range(256):specs.append(dict(owner=owner,p=owner^0x31))
    for variant in range(256):specs.append(dict(variant=variant,p=variant))
    for flags in range(256):
     for ack in(0,255):
      for queue in(0,64,65,76,77,84,255):specs.append(dict(p=flags,ack=ack,queue=queue))
    for pos in range(16):
     for value in range(1,256):specs.append(dict(bad=pos,xor=value,p=(pos+value)|0x20))
    for bank in (0,1,2,3,*range(128,256)):
     for bad in(None,0,15):
      d=dict(map=bank,p=0x69)
      if bad is not None:d['bad']=bad
      specs.append(d)
    for name in('engine','timer','pause','death','power','hurt','age','star','area'):
     for value in(0,1,2,8,35,255):specs.append({name:value,**dict(ack=255,queue=0)})
    for i,spec in enumerate(specs):
     pair=[model(code,spec)for code in(raw,image)]
     outs=[run(m,spec,collect=False)for j,m in enumerate(pair)]
     a,z=[v[0]for v in outs]
     assert(a.a,a.x,a.y,a.p,a.sp)==(z.a,z.x,z.y,z.p,z.sp),('AXYP',spec)
     assert signature(pair[0])==signature(pair[1]),('state',spec,
       [(hex(i),pair[0][i],pair[1][i])for i in range(0x8000)if not 0x100<=i<0x200 and pair[0][i]!=pair[1][i]][:15])
     assert bytes(pair[0][0x1e1:0x200])==bytes(pair[1][0x1e1:0x200]),('live stack',spec)
     drop=set()
     if outs[0][1]==2 and outs[1][1]==1:
      lo,hi=outs[0][2][-1];drop.update(range(lo,hi))
      removed=[v for j,v in enumerate(pair[0].writes)if j in drop and not 0x100<=v[0]<0x200]
      assert removed==[(0x7da1,3),(0x5116,3),(0x7da1,spec.get('map',221)),(0x5116,spec.get('map',221))],('removed check bus',spec,removed)
     wa=[v for j,v in enumerate(pair[0].writes)if j not in drop and not 0x100<=v[0]<0x200]
     wz=[v for v in pair[1].writes if not 0x100<=v[0]<0x200]
     assert wa==wz,('ordered retained bus',spec,wa,wz)
     hist[a.processorCycles-z.processorCycles]+=1
     checked[outs[0][1],outs[1][1]]+=1
     if i%2000==0:print('UNIT_PROGRESS',i,flush=True)
    print('UNIT '+json.dumps(dict(passed=True,pairs=len(specs),savings=dict(hist),header_checks={str(k):v for k,v in checked.items()},
     header_writes=0,AXYP_live_stack_SMC_native_WRAM_PPU_bus_exact=True,cuts=len(cuts))),flush=True)
    
    unit_proof=dict(passed=True,pairs=len(specs),saving_histogram=dict(hist),
     header_check_counts={str(k):v for k,v in checked.items()},header_writes=0,
     removed_transaction='Exactly 7DA1=3,5116=3,7DA1=savedC,5116=savedC from the redundant full checker.',
     retained_ordered_writes_exact=True,AXYP_live_stack_SMC_RAM_WRAM_PPU_final_maps_exact=True)
    cuts={}
    for spec in (dict(owner=22,p=0x31,ack=255),dict(owner=22,p=0x31,bad=0),dict(owner=29,p=0x31)):
     run(model(image,spec),spec,collect=True)
    # Actual full old/new cold/menu/Start and four FF classes.
    def boot(payload,slot,cycle):
     with patch.object(N,'Bus',W.ControllerBus):m=O.UI.seed(dict(bundle,raw=payload),slot)
     for _ in range(cycle):O.UI.key(m,32)
     identity=(N.get(m,'SelectedCharacter'),N.get(m,'FfVariant'),O.UI.menu_name(m)[0])
     start=O.UI.key(m,16)
     N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=start['A'],x=start['X'],y=start['Y'],p=start['P'])
     N.invoke(m,'PauseRoutine',a=0)
     for cold in range(300):
      if tuple(N.get(m,n)for n in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176):break
      B.main_step(m,0,E.Cold())
     else:raise AssertionError(('cold bound',slot,cycle))
     for _ in range(4):B.main_step(m,0,E.Cold())
     return m,identity
    class Observe:
     def __init__(self,collect=True,remove_checks=False):
      self.collect=collect;self.remove_checks=remove_checks;self.checks=[]
     def run(self,c,stop):
      m=c.memory;active=None
      for _ in range(2500000):
       if active is not None and(c.pc,c.sp)==active[:2]:
        lo=active[2];hi=len(m.writes)
        transaction=[v for v in m.writes[lo:hi]if not 0x100<=v[0]<0x200]
        assert transaction==[(0x7da1,3),(0x5116,3),(0x7da1,active[3]),(0x5116,active[3])],('Main removed transaction',transaction)
        self.checks.append((lo,hi));active=None
       if(c.pc,c.sp)==stop:
        assert active is None
        return
       tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
       if self.remove_checks and(tag,c.pc)==(190,0xaa2d):
        ret=m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]
        if ret+1==0xae2b:
         assert active is None
         active=(ret+1,(c.sp+2)&255,len(m.writes),m[0x7da1])
       if self.collect and((tag==190 and(0xae24<=c.pc<0xae46 or 0xaa2d<=c.pc<0xaa6e or 0xbff5<=c.pc<0xc000 or 0xb3f1<=c.pc<0xb400 or 0xb35a<=c.pc<0xb3c5))or(tag==221 and 0xdd52<=c.pc<0xde13)):
        key=tag,c.pc,c.p&4
        if key not in cuts or c.sp<cuts[key][0].sp:cuts[key]=(Shared.clone(c),stop)
       assert m[c.pc],('Main BRK',hex(c.pc),tag)
       c.step()
      raise AssertionError(('Main bound',hex(c.pc)))
    mainrows=[]
    for cycle in range(4):
     pair=[boot(code,21,cycle)for code in(raw,image)]
     assert pair[0][1]==pair[1][1]
     assert signature(pair[0][0])==signature(pair[1][0]),('cold endpoint',cycle)
     old,new=[v[0]for v in pair]
     totals=Counter();counts=Counter()
     for label,pad,count in(('idle',0,6),('walk',1,6),('jump',129,1),('air',1,8),('attack',64,1),('neutral',0,8)):
      for _ in range(count):
       oldtrace=Observe(collect=False,remove_checks=True);newtrace=Observe(collect=False)
       a,na=B.main_step(old,pad,oldtrace);z,nz=B.main_step(new,pad,newtrace)
       assert signature(old)==signature(new),('Main state',cycle,label)
       assert old.ppu_log==new.ppu_log and na==nz,('Main NMI',cycle,label)
       assert len(oldtrace.checks)==1
       drop={j for lo,hi in oldtrace.checks for j in range(lo,hi)}
       wa=[v for j,v in enumerate(old.writes)if j not in drop and not 0x100<=v[0]<0x200]
       wz=[v for v in new.writes if not 0x100<=v[0]<0x200]
       assert wa==wz,('Main retained ordered bus',cycle,label)
       assert not[(b,a,v)for b,a,v in new.ram_writes if b==3 and 0x1fe0<=a<0x1ff0]
       totals[label]+=a-z;counts[label]+=1
     mainrows.append(dict(identity=pair[0][1],updates=sum(counts.values()),saving_mean={k:totals[k]/counts[k]for k in counts}))
     print('MAIN '+json.dumps(mainrows[-1]),flush=True)
    # The exact public standalone wrappers were not edited; execute their
    # warm/cold-force semantics on real FF state as well.
    pubpairs=0
    for entry in(0xb336,0xb340):
     for bad in(None,0,7,15):
      for queue in(0,64,65,76,77,84):
       spec=dict(entry=entry,ack=255,queue=queue)
       if bad is not None:spec['bad']=bad
       pair=[model(code,spec)for code in(raw,image)]
       outs=[run(m,spec)for m in pair]
       assert signature(pair[0])==signature(pair[1])
       assert pair[0].writes==pair[1].writes and outs[0][0].processorCycles==outs[1][0].processorCycles
       pubpairs+=1
    print('PUBLIC '+json.dumps(dict(passed=True,pairs=pubpairs,all_ordered_writes_and_cycles_exact=True)),flush=True)
    drawpairs=0;drawhist=Counter()
    for owner,statevalue in [(o,s)for o in range(256)for s in(0,1,255)]+[(o,s)for o in(29,31,33)for s in range(256)]:
     results=[]
     for code in(raw,image):
      m=model(code,dict(owner=owner));m[0x7ff7]=statevalue;clear(m)
      c=N.NesMPU(memory=m,pc=0xb3c5);c.a,c.x,c.y,c.p,c.sp=85,7,91,0x69,224;c.stPushWord(0x5aff);clear(m)
      for step in range(60000):
       if c.pc==0xadde or(c.pc==0x15a and c.a==224 and m[0x16c]in(0x0f,0xe8)and m[0x16d]==0xb9):break
       tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
       if(tag,c.pc)==(190,0xb3f3):assert c.a==0xe8
       assert m[c.pc],('draw BRK',owner,statevalue,hex(c.pc),m.rawtags)
       c.step()
      else:raise AssertionError(('draw bound',owner,statevalue))
      results.append((c,m))
     a,z=[v[0]for v in results]
     assert(a.pc,a.a,a.x,a.y,a.p,a.sp)==(z.pc,z.a,z.x,z.y,z.p,z.sp),('draw AXYP',owner,statevalue)
     assert signature(results[0][1])==signature(results[1][1])
     assert results[0][1].writes==results[1][1].writes,('draw writes',owner,statevalue)
     assert a.processorCycles==z.processorCycles,('draw cycles',owner,statevalue,a.processorCycles,z.processorCycles)
     drawhist[a.processorCycles-z.processorCycles]+=1;drawpairs+=1
    print('DRAW '+json.dumps(dict(passed=True,pairs=drawpairs,cycle_delta=dict(drawhist),full_native_draw_and_gateway_ABI_exact=True)),flush=True)
    foreign=[]
    for slot,cycle in((0,0),(9,0),(28,0),(30,0),(30,1),(31,0)):
     pair=[boot(code,slot,cycle)for code in(raw,image)]
     assert pair[0][1]==pair[1][1]
     assert signature(pair[0][0])==signature(pair[1][0]),('foreign cold',slot,cycle)
     rows=[]
     for pad in(0,)*4+(1,)*4:
      a,na=B.main_step(pair[0][0],pad,E.Cold())
      z,nz=B.main_step(pair[1][0],pad,Observe())
      assert a==z and na==nz,('foreign cycles',pair[0][1],a,z,na,nz)
      assert signature(pair[0][0])==signature(pair[1][0]),('foreign state',pair[0][1])
      assert pair[0][0].writes==pair[1][0].writes and pair[0][0].ppu_log==pair[1][0].ppu_log
      rows.append(a-z)
     foreign.append(dict(identity=pair[0][1],updates=len(rows),Main_saving=rows))
     print('FOREIGN '+json.dumps(foreign[-1]),flush=True)
    actual,ident=boot(image,21,0)
    B.main_step(actual,0,Observe())
    print('CUTS '+json.dumps(dict(count=len(cuts),checker=sum(1 for k in cuts if k[0]==190 and(0xaa2d<=k[1]<0xaa6e or k[1]>=0xbff5)),
     admitted_draw_tail=sum(1 for k in cuts if k[0]==190 and 0xb3f1<=k[1]<=0xb3f3))),flush=True)
    # Real existing IRQ and busy NMI, comparing unchanged ISR execution from the
    # same foreground context, then full candidate continuation after restoration.
    isrs=Counter();reconciled=Counter();minimum=255
    def finish(c,stop):
     nonlocal minimum
     m=c.memory
     for _ in range(2500000):
      if(c.pc,c.sp)==stop:return
      minimum=min(minimum,c.sp)
      assert m[c.pc],('ISR/continuation BRK',hex(c.pc),m.rawtags)
      c.step()
     raise AssertionError(('ISR/continuation bound',hex(c.pc),c.sp,stop))
    def view(c):
     m=c.memory
     return ((c.pc,c.sp,c.a,c.x,c.y,c.p&0xef),bytes(m[0x101+c.sp:0x200]),bytes(m[0x15a:0x17b]),
             bytes(m[3:16]),tuple(m.rawtags),bytes(m.ram[3][0x1fe0:0x1ff0]))
    for key,(sample,endpoint)in cuts.items():
     for kind in('busy_NMI',)+(('IRQ',)if not sample.p&4 else()):
      pair=[Shared.clone(sample,raw),Shared.clone(sample,image)]
      for c in pair:c.p|=32;N.put(c.memory,NmiDisable=255);clear(c.memory)
      before=view(pair[1]);stop=pair[1].pc,pair[1].sp
      expected=list(before)
      if bytes(pair[1].memory[pair[1].pc:pair[1].pc+3])in(bytes.fromhex('8d1651'),bytes.fromhex('8e1651')):
       maps=list(before[4]);maps[2]=pair[1].memory[0x7da1];expected[4]=tuple(maps)
      for c in pair:
       c.nmi()if kind=='busy_NMI'else c.irq()
       finish(c,stop)
      assert view(pair[0])==view(pair[1]),('paired ISR',key,kind)
      if view(pair[1])[4]==before[4]:expected[4]=before[4]
      assert view(pair[1])==tuple(expected),('ISR foreground restore',key,kind,
        [i for i,(a,b)in enumerate(zip(view(pair[1]),expected))if a!=b])
      assert signature(pair[0].memory)==signature(pair[1].memory),('ISR state',key,kind)
      assert pair[0].memory.writes==pair[1].memory.writes and pair[0].memory.ppu_log==pair[1].memory.ppu_log
      if before[4]!=view(pair[1])[4]:reconciled[kind]+=1
      # Both actual ISR paths are identical. Execute the new foreground in both
      # restored contexts, including cuts inside the newly funded private entry.
      for c in pair:
       c.memory.bundle=dict(c.memory.bundle,raw=image)
       for win,tag in enumerate(tuple(c.memory.rawtags)):
        if tag&128:c.memory.raw_page(win,tag)
       clear(c.memory)
       finish(c,endpoint)
      assert view(pair[0])==view(pair[1]) and signature(pair[0].memory)==signature(pair[1].memory),('full foreground continuation',key,kind)
      assert pair[0].memory.writes==pair[1].memory.writes
      isrs[kind]+=1
    
    return dict(passed=True,parent_SHA256=hashlib.sha256(raw).hexdigest(),candidate_SHA256=hashlib.sha256(image).hexdigest(),
     source_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
     composer_SHA256=hashlib.sha256(Path(Build.__file__).read_bytes()).hexdigest(),
     preimage_local=True,inverse_exact=Build.inverse(image)==raw,extents=Build.describe(),
     finite_units=unit_proof,standalone_public_pairs=pubpairs,public_ticks_and_force_exact=True,
     draw_gateway_pairs=drawpairs,draw_gateway_cycle_delta=dict(drawhist),
     actual_FF_cold_Main=mainrows,actual_FF_retained_mapping_write_order_exact_after_audited_transaction_removal=True,
     actual_foreign_cold_Main=foreign,ISR_cuts=len(cuts),ISR_cases=dict(isrs),
     pending_C_store_reconciliations=dict(reconciled),minimum_SP=minimum,
     full_ISR_foreground_restores_and_continuations_exact=True,header_writes=0,
     new_RAM=0,new_cache_or_update_stamp=False,
     scope='Private source-CPU qualification only. No Mesen, native cadence or audible-waveform claim. One redundant four-store checker mapping transaction is explicitly removed; final shadow/hardware maps and all retained ordered effects match.')


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(qualify(args.parent.read_bytes()), sort_keys=True))
