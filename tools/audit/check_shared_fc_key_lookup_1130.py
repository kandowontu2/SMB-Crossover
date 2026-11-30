"""Reproduce the current FC checksum lookup, owned funding and interrupt proof.

Fixtures and candidates stay in memory. The only persistent output is the
aggregate receipt requested by root. This is source-CPU qualification; it
does not claim native cadence, occupied-stage timing or a complete playthrough.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_fc_key_lookup_1130 as C
import compose_shared_nr_public_tail_1130 as Nr
import check_shared_a1_admission_1130 as Q
import check_shared_side_prefix_1130 as Prefix
import prince_cold_header_compact_1130 as Header
import check_shared_tail_residency_1130 as Residency

A1 = C.A1
N, W = Q.N, Q.W
COHORTS = ('HULK HOGAN', 'FF FIGHTER', 'PRINCE PERSIA', 'SUNNY', 'CELESTE MARIO')


def _models(raw, image):
    bundle = W.Symbols.bundle()
    return [Prefix.Q.seed(code, bundle) for code in (raw, image)]


def callback_matrix(raw, image):
    p = C.program()
    models = _models(raw, image)
    def one(m,row,owner,flags,seed,emap=255):
     arg,status,x,y=seed
     N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156,CrossoverBehaviorVersion=1)
     m.raw_page(1,129);m.raw_page(2,156);m.raw_page(3,emap)
     m[0x5fe5]=flags
     entry=Nr.CALLERS[row]-6
     if row in (12,13):entry=0xa62e if row==12 else 0xa691
     # Terrain wrappers include an exact-ID CMP before their A1CC ingress.
     arg=owner if row in(12,13)else arg
     m[0x16a]=arg;m[0x16c:0x16e]=entry.to_bytes(2,'little')
     Q.Shared.clear(m)
     c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xfc,x,y,status,224;c.stPushWord(0x5aff)
     seen=0;reads=[]
     for _ in range(2000):
      if c.pc==0x16b:
       seen+=1
       if seen==2:return c,reads
      if m.rawtags[1]==0xfc and c.pc==p['symbols']['LoadEncoded']:
       # Effective table base is9B before data, but admitted X is9..31.
       at=p['symbols']['HashMap']-9+c.x
       assert p['symbols']['HashMap']<=at<p['symbols']['HashMap']+23
       reads.append(at)
      assert m[c.pc],('BRK',row,owner,hex(c.pc))
      c.step()
     raise AssertionError(('target bound',row,owner,hex(c.pc)))
    cost=Counter();cases=0;keyrows=Counter()
    for row in range(15):
     for owner in range(256):
      for arg,status,x,y,ff in Prefix.SEEDS:
       pair=[one(m,row,owner,ff,(arg,status,x,y))for m in models]
       a,z=pair[0][0],pair[1][0]
       assert Prefix._state(a)==Prefix._state(z),('callback state',row,owner,status,[i for i,(x,y)in enumerate(zip(Prefix._state(a),Prefix._state(z)))if x!=y])
       cost[row,z.processorCycles-a.processorCycles]+=1;cases+=1
    aliases=0
    for row in range(15):
     for owner in (2,9,29,38,41):
      for emap in (247,248,253,255):
       for arg,status,x,y,ff in Prefix.SEEDS:
        a,z=[one(m,row,owner,ff,(arg,status,x,y),emap)[0]for m in models]
        assert Prefix._state(a)==Prefix._state(z),('E alias callback',row,owner,emap,status)
        aliases+=1
    return dict(passed=True,cases=cases,deltas=[dict(row=r,delta=d,cases=n)for(r,d),n in cost.items()],raw41_and_all_owning_or_fallback_targets_exact=True,E_alias_cases=aliases,all4_E_aliases=True)


def exact_membership(raw, image):
    p = C.program()
    from py65.devices.mpu6502 import MPU
    flat=[]
    for r in(raw,image):
     m=[0]*65536;m[0xa000:0xc000]=r[A1.off(0xfc,0xa000):A1.off(0xfc,0xa000)+8192];flat.append(m)
    rejects=0;valid=0
    for key in range(256):
     for status in range(256):
      if not status&32:continue
      pair=[]
      for gen,m in enumerate(flat):
       c=MPU(memory=m,pc=0xa4fb if not gen else p['symbols']['FindFast'])
       c.a,c.x,c.y,c.p,c.sp=key,87,37,status,224;c.stPushWord(0x5aff)
       for _ in range(1000):
        if c.pc==0xa716 or m[c.pc]==0:break
        c.step()
       else:raise AssertionError('key guard bound')
       pair.append((c,m[c.pc]==0))
      a,z=pair[0][0],pair[1][0]
      assert pair[0][1]==pair[1][1],('key acceptance',key,status)
      if not pair[0][1]:
       # A716's unchanged first LDA dominates every valid consumer and kills N/Z.
       assert bytes(flat[0][0xa716:0xa719])==bytes(flat[1][0xa716:0xa719])==bytes.fromhex('ad0260')
       flat[0][0x6002]=flat[1][0x6002]=29
       a.step();z.step()
      assert (a.a,a.x,a.y,a.p,a.sp)==(z.a,z.x,z.y,z.p,z.sp),('key guard state',key,status,(a.a,a.x,a.y,a.p,a.sp),(z.a,z.x,z.y,z.p,z.sp))
      assert bytes(flat[0][0x101+a.sp:0x200])==bytes(flat[1][0x101+z.sp:0x200])
      if pair[0][1]:rejects+=1
      else:valid+=1
    return dict(passed=True,cases=valid+rejects,valid=valid,BRK=rejects,all_rejected_BRK_AXYP_SP_live_stack_exact=True,valid_post_dominating_LDA_AXYP_SP_exact=True,trap_PC_relocated=True)


def funder_protocols(raw, image):
    models = _models(raw, image)
    funders = C.FUNDERS
    fundcases=0
    for start,low,hi,shared in funders:
     for shape in('near','far'):
      for status in range(256):
       for arg,x,y in((0,0,0),(85,71,37),(255,255,255)):
        pair=[]
        for gen,m in enumerate(models):
         N.put(m,SelectedCharacter=23,CurrentBank=0xfc,CurrentBankC=156)
         m.raw_page(1,0xfc);m.raw_page(2,156);m.raw_page(3,255)
         m[0x16a]=arg;m[0x16c:0x16e]=start.to_bytes(2,'little')
         Q.Shared.clear(m)
         c=N.NesMPU(memory=m,pc=start if shape=='near'else 0x15a)
         c.a,c.x,c.y,c.p,c.sp=0x37 if shape=='near'else 0xfc,x,y,status,224;c.stPushWord(0x5aff)
         seen=0
         for _ in range(300):
          if c.pc==0x16b:
           seen+=1
           if seen==(1 if shape=='near'else 2):break
          c.step()
         else:raise AssertionError('funder bound')
         pair.append(c)
        a,z=pair
        assert Prefix._state(a)==Prefix._state(z),('funder state',hex(start),shape,status)
        assert z.processorCycles-a.processorCycles==3
        fundcases+=1
    return dict(passed=True,cases=fundcases,owning_taken_routes_extra_cycles=3)


def full_funder_domains(raw, image):
    models = _models(raw, image)
    def one(m,start,owner,variant,seed,gen):
     arg,status,x,y=seed
     N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156,CrossoverBehaviorVersion=1,MarioVariant=variant,RlVariant=variant)
     m.raw_page(1,129);m.raw_page(2,156);m.raw_page(3,255)
     m[0x5fe5]=variant
     # Reset entry itself moved, while every other public entry stays fixed.
     entry=(0xa542 if gen else 0xa533)if start==0xa533 else start
     m[0x16a]=arg;m[0x16c:0x16e]=entry.to_bytes(2,'little')
     Q.Shared.clear(m)
     z=N.NesMPU(memory=m,pc=0x15a);z.a,z.x,z.y,z.p,z.sp=0xfc,x,y,status,224;z.stPushWord(0x5aff)
     seen=0
     for _ in range(3000):
      if (z.pc,z.sp)==(0x5b00,224):return z
      if z.pc==0x16b:
       seen+=1
       if seen==2:return z
      assert m[z.pc],('BRK',hex(start),owner,variant,hex(z.pc))
      z.step()
     raise AssertionError(('function bound',hex(start),owner,variant,hex(z.pc)))
    seeds=((0,0x20,0,0),(0x55,0x69,7,14),(255,0xe1,255,255),(0x81,0x25,5,9))
    costs=Counter();cases=0
    for start in (0xa88d,0xa924,0xaa6c,0xad27,0xad58,0xa533):
     for owner in range(256):
      for variant in (0,4):
       for seed in seeds:
        pair=[one(m,start,owner,variant,seed,g)for g,m in enumerate(models)]
        assert Prefix._state(pair[0])==Prefix._state(pair[1]),('full funder state',hex(start),owner,variant,seed)
        costs[hex(start),pair[1].processorCycles-pair[0].processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,costs=[dict(entry=k[0],delta=k[1],cases=n)for k,n in sorted(costs.items())],all256_SelectedCharacter_two_Mario_Roll_variants_four_AXYP_seeds=True)


def interrupts(raw, image):
    from unittest.mock import patch
    class Capture:
     def __init__(self,name):self.name=name;self.cuts=[]
     def run(self,z,stop):
      seen=set()
      def watch(q):
       if Q.point(q)==(0xfc,0xa555):
        # Authentic key is still computed from the real linked near return.
        key=(list.__getitem__(q.memory,0x101+q.sp)+list.__getitem__(q.memory,0x102+q.sp)+1)&255
        if key not in seen:
         seen.add(key);snap=Q.Shared.clone(q);snap.memory.a1_full_main_stop=stop
         self.cuts.append((key,snap))
      Q.run(z,stop,watch)
    snapshots=[]
    for name in('HULK HOGAN','FF FIGHTER','PRINCE PERSIA','DONKEY KONG JR'):
     m=Q.P.start(raw,name);t=Capture(name);Q.B.main_step(m,0,t)
     snapshots.extend((name,key,snap)for key,snap in t.cuts)
     print('FIND_REAL_SNAPSHOTS',name,[key for key,snap in t.cuts],flush=True)
    assert snapshots
    owned=lambda q:q.memory.rawtags[1]==0xfc and any(lo<=q.pc<hi for lo,hi in((0xa4fb,0xa563),(0xa824,0xa82e),(0xa9c6,0xa9d0),(0xaacf,0xaad9),(0xad4e,0xad58),(0xad91,0xad9b),(0xa8a5,0xa8af)))
    def next_call(z):
     for _ in range(2000):
      if z.pc==0x16b:return
      assert z.memory[z.pc],('resumed BRK',Q.point(z))
      z.step()
     raise AssertionError(('next owning boundary',Q.point(z)))
    
    def saved_p_proof(snapshot):
     m=snapshot.memory
     assert Q.W.address(m.bundle,'WfAudioSavedP')==0xbffd
     pause=Q.W.address(m.bundle,'GamePauseStatus')
     reader=bytes.fromhex('adfdbf4828ad')+pause.to_bytes(2,'little')
     assert bytes(m.ram[1]).count(reader)==1
     write=bytes.fromhex('bd04018dfdbf')
     assert bytes(m.ram[3]).count(write)==1
     reads=[]
     ops={0xad,0xae,0xac,0x2c,0x6d,0x2d,0x0d,0x4d,0xed,0xcd,0xec,0xcc}
     for bank,chunk in enumerate(m.ram):
      for i in range(len(chunk)-2):
       if chunk[i]in ops and int.from_bytes(chunk[i+1:i+3],'little')in(0xbffd,0xdffd):reads.append((bank,i,chunk[i:i+3].hex()))
     at=bytes(m.ram[1]).index(reader)
     assert reads==[(1,at,'adfdbf')],reads
     return dict(passed=True,field=[1,0x1ffd],writer=[3,0xc000+bytes(m.ram[3]).index(write)+3],sole_reader=[1,0xa000+at],reader_bytes=reader.hex(),NZ_killed_before_native_audio_instruction=True,live_CVDI_matched=True)
    FIELDS=tuple(Q.BACKUP_OFFSETS)+(0x1ffd,)
    def equal_saved(a,b,label):
     left,right=Q.state(a),Q.state(b)
     diffs=[(bank,i)for bank in range(len(a.ram))for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
     assert set(diffs)<={(1,i)for i in FIELDS},(label,'unexpected private differences',diffs[:20])
     if diffs:
      assert Q.N.get(a,'SelectedCharacter')==Q.N.get(b,'SelectedCharacter')==29
      assert not((a.ram[1][0x1ffd]^b.ram[1][0x1ffd])&~0x82),(label,'SavedP live bits')
      l=[bytearray(q)for q in left[3]];r=[bytearray(q)for q in right[3]]
      for i in FIELDS:l[1][i]=r[1][i]=0
      left=left[:3]+(tuple(map(bytes,l)),)+left[4:]
      right=right[:3]+(tuple(map(bytes,r)),)+right[4:]
     assert left==right,(label,'non-backup state')
     return bool(diffs)
    def footer_continue(a,z):
     kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__;models=(a.memory,z.memory)
     for m in models:m.fc_footer_events=[];m.fc_footer_written=set()
     def hit(m,key):
      return any(m is q for q in models)and isinstance(key,int)and 0x8000<=key<0x10000 and(key&8191)in FIELDS and m.rawtags[(key-0x8000)//8192]==1
     def read(m,key):
      if hit(m,key):
       m.fc_footer_events.append(('read',key&8191))
       assert key&8191 in m.fc_footer_written,'Saved field read before next overwrite'
      return get(m,key)
     def write(m,key,value):
      if hit(m,key):m.fc_footer_events.append(('write',key&8191));m.fc_footer_written.add(key&8191)
      return put(m,key,value)
     with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
      for q in(a,z):
       pc,sp=q.pc,q.sp;q.p&=~4;q.irq();Q.run(q,(pc,sp))
       assert not q.memory.fc_footer_events,'IRQ must not consume saved field'
       Q.run(q,q.memory.a1_full_main_stop)
       assert not q.memory.fc_footer_events,'Remaining Main must not consume saved field'
      equal_saved(a.memory,z.memory,'Full Main after NMI')
      for m in models:Q.B.main_step(m,0,Q.Trace())
      for m in models:
       for i in FIELDS:
        events=[kind for kind,off in m.fc_footer_events if off==i]
        assert events and events[0]=='write'and'read'in events,('overwrite-before-read',hex(i),events)
     Q.equal(a.memory,z.memory,'Next NMI and complete Main exact')
     return True
    
    dedup=set();counts=Counter();footer=0;minimum_sp=255;matchedP=0;savedproof=None;smcproof=None
    for name,key,snap in snapshots:
     oldstates=[]
     oldcursor=Q.Shared.clone(snap)
     for oldage in range(2000):
      if oldcursor.pc==0x16b:break
      oldstates.append(Q.Shared.clone(oldcursor))
      assert oldcursor.memory[oldcursor.pc]
      oldcursor.step()
     else:raise AssertionError('old query path bound')
     z=Q.Shared.clone(snap,image);z.pc=0xa4fb
     captures=[]
     for _ in range(2000):
      if z.pc==0x16b:break
      minimum_sp=min(minimum_sp,z.sp)
      point=Q.point(z)
      signature=(name,point,z.p&0xc5)
      if owned(z)and signature not in dedup:
       dedup.add(signature);captures.append(Q.Shared.clone(z))
      assert z.memory[z.pc],('cut BRK',name,key,point)
      z.step()
     else:raise AssertionError('cut collection bound')
     for cut in captures:
      for kind in('irq','nmi'):
       matched=[old for old in oldstates if old.p&0x69==cut.p&0x69]
       assert matched,('No reached old matching interrupted P',name,key,Q.point(cut),cut.p,[old.p for old in oldstates])
       a=Q.Shared.clone(matched[0]);v=Q.Shared.clone(cut)
       for q in(a,v):
        Q.N.put(q.memory,NmiDisable=255)
        q.p&=~4
        Q.Shared.clear(q.memory)
        before=(q.a,q.x,q.y,q.p&0xef,q.sp,q.pc),bytes(q.memory[0x101+q.sp:0x200]),bytes(q.memory[0x15a:0x17b]),tuple(q.memory.rawtags)
        pc,sp=q.pc,q.sp
        getattr(q,kind)();Q.run(q,(pc,sp))
        after=(q.a,q.x,q.y,q.p&0xef,q.sp,q.pc),bytes(q.memory[0x101+q.sp:0x200]),bytes(q.memory[0x15a:0x17b]),tuple(q.memory.rawtags)
        assert before==after,('lookup ISR ABI',name,key,Q.point(cut),kind)
       assert [(at,val)for at,val in a.memory.writes if 0x2000<=at<0x5c00]==[(at,val)for at,val in v.memory.writes if 0x2000<=at<0x5c00],('ISR ordered audio/PPU',name,key,Q.point(cut),kind)
       assert [(bank,off,val)for bank,off,val in a.memory.ram_writes if (bank,off)not in {(1,i)for i in FIELDS}]==[(bank,off,val)for bank,off,val in v.memory.ram_writes if (bank,off)not in {(1,i)for i in FIELDS}],('ISR ordered private writes',name,key,Q.point(cut),kind)
       next_call(a);next_call(v)
       assert(a.a,a.x,a.y,a.p&0xef,a.sp,a.pc)==(v.a,v.x,v.y,v.p&0xef,v.sp,v.pc),('ISR callback regs',name,key,Q.point(cut),kind)
       assert bytes(a.memory[0x101+a.sp:0x200])==bytes(v.memory[0x101+v.sp:0x200])
       if kind=='nmi'and equal_saved(a.memory,v.memory,('lookup ISR callback',name,key,Q.point(cut))):
        smcproof=Q.audio_backup_proof(snap)
        savedproof=saved_p_proof(snap)
        footer_continue(a,v);footer+=1
       else:Q.equal(a.memory,v.memory,('lookup ISR callback',name,key,Q.point(cut),kind))
       counts[kind]+=1
     print('FIND_ISR_KEY',name,key,len(captures),flush=True)
    return dict(passed=True,real_snapshot_keys=len(snapshots),cuts=len(dedup),vectors=dict(counts),minimum_source_fixture_SP=minimum_sp,temporary_stack_bytes=2,proved_WWF_footer_continuations=footer,SavedP_proof=savedproof,SMC_proof=smcproof,old_cut_live_CVDI_equal=True,ordered_audio_PPU_and_nonfooter_private_writes_exact=True,scope='Reached source-CPU Main/query boundaries, not a universal stack-depth or native cadence claim.')


def ownership(raw, image):
    assert C.inverse(image) == raw
    spans = ((0xa4fb,0xa563),(0xa824,0xa82e),
             *((pc,pc+15) for pc,*_ in C.FUNDERS))
    inside = lambda target:any(lo <= target < hi for lo,hi in spans)
    near,relative,far,literals,data_aliases = [],[],[],[],[]
    for bank in range(128):
        data = raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target = int.from_bytes(data[i+1:i+3],'little')
            if bank in (124,126,127) and data[i] in (0x20,0x4c) and inside(target):
                near.append((bank,0xa000+i,target))
            if data[i+2] == 252 and inside(int.from_bytes(data[i:i+2],'little')):
                literals.append((bank,0xa000+i,int.from_bytes(data[i:i+2],'little')))
            if bank == 124 and data[i] in (0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                target = 0xa000+i+2+int.from_bytes(data[i+1:i+2],'little',signed=True)
                if inside(target):relative.append((0xa000+i,target))
            if bank in (124,126,127) and data[i] in (0xad,0xae,0xac,0xbd,0xb9,0xbc,0xbe,0x6c,0x8d,0x9d,0x99) and inside(int.from_bytes(data[i+1:i+3],'little')):
                data_aliases.append((bank,0xa000+i,data[i],int.from_bytes(data[i+1:i+3],'little')))
        for i in range(8180):
            if (data[i] == data[i+5] == data[i+10] == 0xa9
                and data[i+2:i+5] == bytes.fromhex('8d6c01')
                and data[i+7:i+10] == bytes.fromhex('8d6d01') and data[i+11] == 252):
                target=data[i+1]|data[i+6]<<8
                if inside(target):far.append((bank,0xa000+i,target))
    assert near == [(124,0xa1e2,0xa555),(124,0xa55e,0xa4fb),
                    (124,0xa71d,0xa824),(124,0xa827,0xa509),
                    (124,0xa8d2,0xa824),(127,0xa203,0xa560)],near
    assert relative == [(0xa500,0xa506),(0xa503,0xa4fd),
                        (0xa529,0xa524),(0xa538,0xa541)],relative
    assert far == [(93,0xa095,0xa533)],far
    assert literals == [(54,0xaa5f,0xa501),(54,0xaa84,0xa557)],literals
    assert data_aliases == [(124,0xa42e,0x99,0xa8a5)],data_aliases
    assert raw[C.off(127,0xe202):C.off(127,0xe202)+5] == bytes.fromhex('c92060a5bd')
    assert raw[C.off(0xdd,0xa095):C.off(0xdd,0xa095)+15] == bytes.fromhex('a9338d6c01a9a58d6d01a9fc205a01')
    assert raw[C.off(0xfc,0xa4fa)] == image[C.off(0xfc,0xa4fa)] == 0x98
    assert raw[C.off(0xfc,0xa8c7):C.off(0xfc,0xa8ca)] == bytes.fromhex('bd5ea9')
    bundle = W.Symbols.bundle()
    expected_functions = {'NrUi':(0xa88d,151), 'NrStatusName':(0xa924,172),
                          'NrFullPower':(0xaa6c,109),
                          'NrNativePowerupDispatch':(0xad27,49),
                          'NrObjectWeaponTail':(0xad58,67)}
    for name,(pc,size) in expected_functions.items():
        symbol = bundle['syms'][name]
        assert int(symbol['val'],0) == pc and int(symbol['size']) == size
    segment = next(row for row in bundle['segs'].values() if row.get('name') == '"XG_MUSIC_36"')
    assert int(segment['ooffs'],0) == 16+54*8192 and int(segment['size'],0) == 8192
    # Only the frozen Nr native stage is reversed; unrelated current stages
    # and the compact private header remain current.
    prior_proof = Nr.ownership(Nr.transform(raw,reverse=True))
    public = raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for row in range(144):
        ix=public[0x1975+row]
        target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not(public[0x1a33+ix] == 252 and inside(target))
    chunks = Header.extract(raw)[0]
    private_call_count = 0
    for data in (raw[1048592:],*chunks):
        for i in range(len(data)-11):
            if (data[i] == data[i+5] == data[i+10] == 0xa9
                and data[i+2:i+5] == bytes.fromhex('8d6c01')
                and data[i+7:i+10] == bytes.fromhex('8d6d01') and data[i+11] == 252):
                private_call_count += 1
                assert not inside(data[i+1]|data[i+6]<<8)
    changed = [(at+i-16)//8192 for at,before,after in C.static_extents()
               for i,(a,b) in enumerate(zip(before,after)) if a != b]
    changed_bytes = [( (at+i-16)//8192, (at+i-16)&8191 )
                     for at,before,after in C.static_extents()
                     for i,(a,b) in enumerate(zip(before,after)) if a != b]
    descriptors = [(kind,i,raw[bo+i]&127,raw[ho+i])
                   for kind,count,bo,ho in Residency.RDA_TABLES for i in range(count)]
    overlaps = [(bank,byte,kind,i,high) for bank,byte in changed_bytes
                for kind,i,dbank,high in descriptors
                if bank == dbank and byte>>8 == high&31]
    assert not overlaps
    # The new A829 naked tail uses the existing worker in every admitted E
    # alias. Current mapper writers and decoded payloads retain the frozen
    # global residency proof's admitted domains.
    worker = bytes.fromhex('8d620168684c6101')
    for bank in (119,120,125,127):
        assert raw[C.off(bank,0xfe2c):C.off(bank,0xfe2c)+8] == worker
    direct, indexed = [], []
    for bank in range(128):
        data = raw[16+bank*8192:16+(bank+1)*8192]
        direct.extend((bank,i) for i in range(8190)
                      if data[i] in (0x8d,0x8e,0x8c)
                      and data[i+1:i+3] == bytes.fromhex('1751'))
        indexed.extend((bank,i,int.from_bytes(data[i+1:i+3],'little'),data[i])
                       for i in range(8190) if data[i] in (0x9d,0x99)
                       and 0x5018 <= int.from_bytes(data[i+1:i+3],'little') <= 0x5117)
    assert direct == Residency.E_STORES
    assert indexed == Residency.INDEXED_ALIASES
    for chunk in chunks:
        for i in range(len(chunk)-2):
            address=int.from_bytes(chunk[i+1:i+3],'little')
            assert not(chunk[i] in (0x8d,0x8e,0x8c) and address == 0x5117)
            assert not(chunk[i] in (0x9d,0x99) and 0x5018 <= address <= 0x5117)
    residency_receipt = Path('build/shared-tail-residency-1130/receipt.json')
    residency = json.loads(residency_receipt.read_text())
    assert residency['passed'] and residency['CPU']['nonzero_request_masks'] == 255
    assert residency['admitted_E_physical_banks'] == [119,120,125,127]
    # This is the retained source of the checksums and defensive BRK. It is
    # an ordinary linked-closure guard, not an owner authentication cache.
    original = Path('build/karnov-host-resource-base-1101-v1/new_roster_dispatch.s')
    text = original.read_text()
    assert 'BRK' in text.upper() and text.count('Rare gate caller collision') == 105
    return dict(passed=True,extents=9,changed_bytes=len(changed_bytes),
        changed_physical_banks=sorted(set(changed)),near=near,relative=relative,
        manual_far=far,no_external_funder_suffix_entry=True,
        false_fixed_alias='E203 is the E202 immediate/RTS/LDA operand',
        false_relative_alias='A529 is an immutable checksum table byte',
        false_store_alias='A42E is inside the three five-element NrDeath pointer tables',
        music_literal_aliases=literals,music_asset_physical_bank=54,
        original_linked_closure_source=str(original),original_source_SHA256=C.H(original.read_bytes()),
        current_function_extents=expected_functions,prior_Nr_ownership=prior_proof,
        all144_public_targets_exclude_changed_interiors=True,
        CHR_and_four_decoded_chunks_manual_far_calls_checked=private_call_count,
        decoded_chunk_SHA256=[C.H(part)for part in chunks],
        RDA_descriptors=224,all175_changed_bytes_RDA_excluded=True,RDA_overlaps=overlaps,
        indexed_domains=dict(ordinary_class_Y=[0,4],rare_owner41_X=[0,14],native_name_Y=[0,6],
                             new_hash_index=[9,31],new_hash_table_bytes=23),
        indexed_reader_limits='Classifier returns0..4 or tail-transfers through the exact-key route; owner41 row is0..14; native name loop is6..0. The all256-owner callback/function matrices exercise these current domains.',
        existing_E_worker=[0xfe2c,8],admitted_E_physical_banks=[119,120,125,127],
        current_direct_E_writers_equal_frozen_census=True,
        current_indexed_E_aliases_equal_frozen_census=True,
        decoded_chunks_no_direct_or_indexed_E_writer=True,
        residency_receipt_SHA256=C.H(residency_receipt.read_bytes()),
        limits=['Declared current source pointer and initialized mapper domains, not arbitrary indirect corruption.',
                'Literal scans plus known public/private tables are not a proof for future dynamically synthesized pointers.',
                'Two extra stack bytes are qualified at the declared source query/ISR contexts; native cadence and a universal maximum call depth are not claimed.'])


def qualify(raw):
    assert C.H(raw) == C.PARENT
    image = C.compose(raw)
    assert C.H(image) == C.CANDIDATE and C.inverse(image) == raw
    result = dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image))
    result['ownership'] = ownership(raw,image)
    result['callback_matrix'] = callback_matrix(raw,image)
    print('FC_CALLBACK_PASS',flush=True)
    result['exact_membership'] = exact_membership(raw,image)
    result['funder_protocols'] = funder_protocols(raw,image)
    result['full_funder_domains'] = full_funder_domains(raw,image)
    print('FC_MEMBERSHIP_FUNDING_PASS',flush=True)
    result['actual_cold_Main'],_ = Q.profiles(raw,image,names=COHORTS,frames=2)
    roster = Q.P.Current.Cadence.Previous.roster(raw)
    result['owning_cost_identity'] = {name:roster[name] for name in ('SUNNY','CELESTE MARIO','RASH')}
    assert result['owning_cost_identity']['SUNNY']['raw'] == 23
    assert result['owning_cost_identity']['RASH']['raw'] == 33
    result['interrupts'] = interrupts(raw,image)
    result['source_SHA256'] = {str(Path(path).as_posix()):C.H(Path(path).read_bytes()) for path in (
        __file__,C.__file__,Nr.__file__,Q.__file__,Prefix.__file__,
        Header.__file__,Residency.__file__,
        'tools/reference/wwf_roster_native_support_v1.s',
        'tools/audit/compose_shared_naked_tail_1130.py')}
    result.update(passed=True,no_ROM_copy=True,Mesen=False,output_files=1,
        no_new_RAM_CHR_or_ROM_capacity=True,exact_canonical_inverse=True,
        owning_penalty='Sunny status/full-power/pickup/weapon tails and Celeste Mario UI each add3 cycles per taken call. Opening costs3/Main for each owner.',
        late_row_tradeoff='Rare standard row10/11/12/13 add8/20/32/44 cycles; row14 adds3. Hot sampled rows save220/Main, or208 for FF Fighter. Dense/occupied native timing is not yet qualified.',
        membership_guard='All256 keys retain the original accepted set. Rejected keys restore trap AXYP/live stack, then BRK at the relocated trap PC.',
        scope='Source CPU and declared peripherals. No native cadence, occupied-stage performance or complete-stage claim.')
    return result


proof = qualify


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve()
    assert out == Path('build/shared-fc-key-lookup-1130').resolve()
    assert not out.exists() or not list(out.iterdir())
    installed=args.parent.read_bytes()
    raw=installed
    if C.H(raw) != C.PARENT:
        import compose_shared_pointer_delta_1130 as Renderer
        raw=Renderer.inverse(raw)
    assert C.H(raw) == C.PARENT
    result=qualify(raw)
    if installed != raw:
        current=C.compose(installed)
        assert C.inverse(current) == installed
        assert Renderer.compose(C.compose(raw),fast=True) == current
        result['current_renderer_commutation']=dict(passed=True,
            parent_SHA256=C.H(installed),candidate_SHA256=C.H(current),
            exact_inverse=True,both_orders_exact=True,
            renderer_source_SHA256=C.H(Path(Renderer.__file__).read_bytes()))
    out.mkdir(parents=True,exist_ok=True)
    receipt=out/'receipt.json'
    receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('FC_KEY_QUALIFIED '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],
        candidate=result['candidate_SHA256'],receipt_SHA256=C.H(receipt.read_bytes()),
        source_SHA256=result['source_SHA256'],interrupts=result['interrupts'],
        current_renderer_commutation=result.get('current_renderer_commutation'))),flush=True)


if __name__ == '__main__':
    main()

