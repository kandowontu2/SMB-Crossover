"""Reproduce WWF pose reuse qualification with in-memory source fixtures only."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_wwf_pose_reuse_1130 as C
import check_shinobi_shared_epoch_1130 as E
import check_wwf_role_palette_1110 as Packet
from prepare_wwf_roster_package_bounded_v1 import decode

R,N,W,B=E.R,E.N,E.W,E.B
OWNERS={'HULK HOGAN':(28,0),'TED DIBIASE':(28,1),'BAM BAM BIGELOW':(28,2),
        'HONKY TONK MAN':(28,3),'RANDY SAVAGE':(28,4),'ANDRE THE GIANT':(28,5)}
KEY=(0x1d71,0x1d70,0x1d72,0x1d75)
FIELDS=(*range(0x1d2a,0x1d6f),*range(0x1d70,0x1d76))
cuts={}
minimum=255


def digest(x):return sha256(x).hexdigest()


def pair_call(models,name,p=0x31,capture=False):
    base=N.NesMPU
    class Capture(base):
        def step(self):
            global minimum
            m=self.memory;minimum=min(minimum,self.sp)
            tag=m.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else -1
            if (self.pc,self.sp)==getattr(self,'pose_return',None):self.pose_return=None
            if tag==224 and self.pc in(C.START,C.NEW_MAP)and not getattr(self,'pose_return',None):
                ret=m[0x100+((self.sp+1)&255)]+256*m[0x100+((self.sp+2)&255)]+1
                self.pose_return=(ret,(self.sp+2)&255)
            watched=(tag==224 and C.START<=self.pc<C.END)or(
                getattr(self,'pose_return',None)and(
                    0x15a<=self.pc<0x17b or(tag==190 and 0xa275<=self.pc<0xa2c0)))
            if watched:
                key=tag,self.pc,self.p&4
                if key not in cuts or self.sp<cuts[key][0].sp:
                    assert len(cuts)<450
                    cuts[key]=(E.Shared.clone(self),(0x5b00,224))
            return super().step()
    results=[]
    for i,m in enumerate(models):
        E.Shared.clear(m)
        with patch.object(N,'NesMPU',Capture if capture and i else base):
            results.append(N.invoke(m,name,p=p))
    assert all(results[0][n]==results[1][n]for n in('A','X','Y','P')),(name,'regs',results)
    E.equal(*models,(name,p))
    return results[0]['CPU']-results[1]['CPU']


def cold_main(raw,image,bundle):
    orig=B.main_step;seeds={};rows=[]
    def startup(m,pad,trace=None):return orig(m,pad,trace or E.Cold())
    with patch.object(B,'main_step',startup),patch.dict(R.ROSTER,OWNERS):
        for name in OWNERS:
            models=[R.start(blob,bundle,name)for blob in(raw,image)]
            E.equal(*models,(name,'actual cold menu/Start/settle'))
            seeds[name]=[N.fork(m)for m in models]
            savings=[]
            pads=([0]*4+[1]*12+[129]*8+[0]*8+[2]*10+[64]*4+[0]*8)
            for age,pad in enumerate(pads):
                for m in models:E.Shared.clear(m)
                costs=[orig(m,pad,E.Cold())[0]for m in models]
                E.equal(*models,(name,'actual Main',age,pad))
                savings.append(costs[0]-costs[1])
            rows.append(dict(name=name,updates=len(savings),minimum_saved=min(savings),
                             maximum_saved=max(savings),mean_saved=sum(savings)/len(savings),
                             saved_histogram=dict(Counter(savings))))
            print('WWF_POSE_MAIN '+json.dumps(rows[-1]),flush=True)
    return seeds,dict(passed=True,real_cold_Start=True,rows=rows)


def metadata_proof(raw,bundle):
    a1,c2,a3,offsets,blob,art=Packet.private_images(raw,bundle)
    classes=defaultdict(set);metas=[];pages=set();poses=0;maxcells=0
    assert not any(c2[i]for i in FIELDS)
    for role,at in enumerate(offsets):
        meta=blob[at:at+1687];metas.append(meta)
        assert 1<=meta[0]<=20 and meta[1]<64
        for group in range(meta[0]):
            start=meta[2+2*group];end=meta[4+2*group]if group+1<meta[0]else meta[1]
            for frame in range(end-start):
                width,cells=decode(meta,group,frame)
                assert 0<width<128 and 0<len(cells)<32
                page=cells[0][4];assert all(x[4]==page for x in cells)
                pages.add(page);maxcells=max(maxcells,len(cells));poses+=1
                for face in(0,1):
                    output=bytes([4*len(cells)]+[q for t,r,x,y,p in cells
                        for q in(t,r|face*64,y&255,(width-x if face else x)&255)])
                    classes[start+frame,page,width,face].add(output)
    assert poses==195 and len(classes)==390 and all(len(v)==1 for v in classes.values())
    assert min(pages)==0 and max(pages)==83
    return metas,dict(passed=True,poses=poses,facings=390,key_classes=len(classes),
        key_offsets=[hex(0xc000+i)for i in KEY],every_key_unique=True,
        cold_fields_all_zero=True,minimum_width=min(k[2]for k in classes),
        maximum_width=max(k[2]for k in classes),owned_page_domain=[min(pages),max(pages)],
        maximum_cells=maxcells,metadata_SHA256=digest(blob),art_SHA256=digest(art),
        A1_SHA256=digest(a1),C2_SHA256=digest(c2),A3_SHA256=digest(a3))


def poses(seeds,metas):
    cases=0;invalidations=0;costs=Counter();cold=0
    for (name,_),meta in zip(OWNERS.items(),metas):
        models=[N.fork(m)for m in seeds[name]]
        for m in models:N.put(m,FamilyMainCommit=1)
        # Standalone DrawBody must build from the actual zeroed cold fields.
        for m in models:
            for at in FIELDS:m.ram[2][at]=0
        pair_call(models,'WfDrawBody',capture=True);cold+=1
        for group in range(meta[0]+1):
            g=group if group<meta[0]else 0
            start=meta[2+2*g];end=meta[4+2*g]if g+1<meta[0]else meta[1]
            for frame in range(end-start+1):
                for face in(0,1):
                    for m in models:
                        m.ram[2][0x32]=group;m.ram[2][0x34]=frame;m.ram[2][0x3a]=face
                    # DrawBody first: no Graphics or producer-dominance assumption.
                    costs[pair_call(models,'WfDrawBody',capture=cases<4)]+=1
                    costs[pair_call(models,'WfGraphics',capture=cases<4)]+=1
                    costs[pair_call(models,'WfDrawBody',capture=cases<4)]+=1
                    cases+=1
        # Every existing key field independently stale; restore via the real
        # decoder. Input changes between public calls were exercised above.
        for at in KEY:
            for m in models:m.ram[2][at]^=1
            pair_call(models,'WfDrawBody',capture=True);invalidations+=1
        # Full original Ready fallback must reject every corrupted cookie byte.
        for i in range(16):
            for m in models:m.ram[2][0x1fe0+i]^=1
            pair_call(models,'WfGraphics');pair_call(models,'WfDrawBody')
            for m in models:m.ram[2][0x1fe0+i]^=1
            invalidations+=1
        for p in(0,4,0x31,0x35,0xff):
            pair_call(models,'WfGraphics',p,capture=True)
            pair_call(models,'WfDrawBody',p,capture=True)
        print('WWF_POSE_DOMAIN '+json.dumps(dict(name=name,completed_cases=cases)),flush=True)
    return dict(passed=True,pose_and_clamp_states=cases,worker_pairs=3*cases,
        independent_key_and_cookie_invalidations=invalidations,
        standalone_cold_DrawBody=cold,interposed_source_group_frame_and_facing_changes=True,
        all_buffers_native_maps_ordered_PPU_exact=True,
        saved_cycles_histogram=dict(costs))


def constructor_domain(seeds):
    rows=[]
    for name in OWNERS:
        models=[N.fork(m)for m in seeds[name]]
        for m in models:
            m.raw_page(2,2)
            N.put(m,FamilyMainCommit=1,CurrentBankC=2,DisableScreenFlag=1,
                  Mirror_PPUMASK=0,NmiDisable=255)
            m.ram[2][0x1d29]=0
        pair_call(models,'WfConstructCore')
        assert all(not any(m.ram[2][i]for i in FIELDS)for m in models)
        saved=pair_call(models,'WfDrawBody',capture=True)
        rows.append(dict(name=name,real_constructor_cleared_all_cache_fields=True,
                         standalone_cold_DrawBody_saved=saved))
    return dict(passed=True,cases=len(rows),rows=rows)


def mapper_domain(seed,raw,image):
    """The only two mapper producers supply authenticated pages0..83."""
    dummy=N.NesMPU(memory=seed,pc=0x5b00)
    models=[E.Shared.clone(dummy,blob).memory for blob in(raw,image)]
    count=0;savings=Counter()
    for page in range(84):
        for p in range(256):
            out=[]
            for m,entry in zip(models,(C.OLD_MAP,C.NEW_MAP)):
                m.raw_page(1,224);N.put(m,CurrentBank=224)
                E.Shared.clear(m)
                c=N.NesMPU(memory=m,pc=entry)
                c.a,c.x,c.y,c.p,c.sp=page,7,91,p,224;c.stPushWord(0x5aff)
                for _ in range(10000):
                    if(c.pc,c.sp)==(0x5b00,224):break
                    assert m[c.pc];c.step()
                else:raise AssertionError(('map bound',page,p,hex(c.pc)))
                out.append(c)
            a,b=out
            assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(page,p,'map regs')
            E.equal(*models,('map',page,p));count+=1
            savings[a.processorCycles-b.processorCycles]+=1
    return dict(passed=True,cases=count,all84_owned_pages=True,all256_P=True,
        actual_CHR_publication_AXYP_SP_native_SMC_WRAM_maps_PPU_exact=True,
        cycles_saved_histogram=dict(savings))


def ingress(raw,bundle):
    near=[]
    blob=raw[C.off(0xa000):C.off(0xc000-1)+1]
    for at in range(8190):
        if blob[at]in(0x20,0x4c):
            dest=int.from_bytes(blob[at+1:at+3],'little')
            if C.START<=dest<C.END and not C.START<=0xa000+at<C.END:
                near.append((0xa000+at,blob[at],dest))
    assert near==[(0xb428,0x20,C.START),(0xb57e,0x20,C.START),(0xbfb7,0x20,C.OLD_MAP)],near
    table=W.location(bundle,'WfResolveTargets')
    targets=[(int.from_bytes(raw[table+i:table+i+2],'little'),raw[table+i+2])for i in range(0,108,3)]
    assert all(bank!=224 or not C.START<=pc<C.END for pc,bank in targets),targets
    far=[]
    for bank in range(128):
        code=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8192-12):
            if(code[i]==0xa9 and code[i+2:i+6]==bytes.fromhex('8d6c01a9')and
               code[i+7:i+12]==bytes.fromhex('8d6d01a9e0')):
                dest=code[i+1]+256*code[i+6]
                if C.START<=dest<C.END:far.append((bank,i,dest))
    assert not far,far
    # Actual source-owned alias/cold caller must load a page from the exact
    # six-byte idle-page table. It is separate from unrelated B513 aliases.
    idle=W.location(bundle,'WfIdlePages');idlepages=list(raw[idle:idle+6])
    assert all(0<=x<=83 for x in idlepages),idlepages
    assert raw[C.off(0xbfb4):C.off(0xbfba)]==bytes.fromhex('bdaadb2013b5')
    assert raw[C.off(0xaa8a):C.off(0xaa94)]==bytes.fromhex('a900a2529d2addca10fa')
    a1,c2,a3,*_=Packet.private_images(raw,bundle)
    fields=set(0xc000+i for i in FIELDS)
    write_ops={0x8d,0x8e,0x8c,0x9d,0x99,0x0e,0x1e,0x4e,0x5e,
               0x2e,0x3e,0x6e,0x7e,0xce,0xde,0xee,0xfe}
    writers=[0xa000+i for i in range(8190)if blob[i]in write_ops and
             int.from_bytes(blob[i+1:i+3],'little')in fields]
    assert all(pc==0xaa8e or C.START<=pc<C.END for pc in writers),writers
    for name,private in(('A1',a1),('C2',c2),('A3',a3)):
        assert not any(private[i]in write_ops and
            int.from_bytes(private[i+1:i+3],'little')in fields
            for i in range(8190)),('private direct pose writer',name)
    indexed={0x9d,0x99,0x1e,0x5e,0x3e,0x7e,0xde,0xfe}
    broad=[0xa000+i for i in range(8190)if blob[i]in indexed and
           0xdc2b<=int.from_bytes(blob[i+1:i+3],'little')<=0xdd75]
    assert broad==[0xaa8e,0xb4cc,0xb4da,0xb4f0,0xb4fa],broad
    for name,private in(('A1',a1),('C2',c2),('A3',a3)):
        assert not any(private[i]in indexed and
            0xdc2b<=int.from_bytes(private[i+1:i+3],'little')<=0xdd75
            for i in range(8190)),('private indexed pose writer',name)
    return dict(passed=True,native96_external_near_calls=[list(x)for x in near],
        resolver_rows=len(targets),no_public_target_to_interior=True,
        all128_native_literal_farcall_ingress_census=far,
        direct_BuildPose_callers=['GraphicsB428','DrawBodyB57E'],
        only_external_map_call='ColdBodyBFB7',idle_pages=idlepages,
        direct_native96_pose_writer_PCs=[hex(pc)for pc in writers],
        cold_clear='AA8A: A900 A252 9D2ADD CA 10FA zeros DD2A..DD7C',
        no_direct_pose_writer_in_A1_C2_A3=True,
        full256_index_reach_writer_PCs=[hex(pc)for pc in broad],
        unrelated_B513_native_alias_banks=[69,95],
        original_source=['tools/reference/wwf_hogan_runtime_v13.s',
                         'tools/reference/wwf_roster_pose_decoder_v1.s',
                         'tools/audit/join_wwf_roster_bounded_v1.py'],
        ownership='The69-byte buffer and6 pose fields are cold-zeroed C2 state. '
        'BuildPose and the complete constructor clear are the direct packet writers; source movement '
        'writes separate PreviousInputDD6F. Metadata cold copying occurs under invalid '
        'Ready and reloads the complete C2 template before selected-role metadata. '
        'P1 attributes/packets are DE9C..DEBF, not this packet.')


def interrupts(raw,image):
    counts=Counter();effects=Counter();minimum_sp=255;deep={}
    def view(c):
        m=c.memory
        return ((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15a:0x17b]),bytes(m[3:13]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
    def until(c,stop,nested=False):
        nonlocal minimum_sp
        for _ in range(600000):
            if(c.pc,c.sp)==stop:return
            minimum_sp=min(minimum_sp,c.sp)
            tag=c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
            if nested and not c.p&4:
                key=tag,c.pc
                if key not in deep and len(deep)<32:deep[key]=E.Shared.clone(c)
            assert c.memory[c.pc],('ISR BRK',tag,hex(c.pc));c.step()
        raise AssertionError(('ISR/continuation bound',hex(c.pc)))
    for original,stop in cuts.values():
        for kind in('NMI','IRQ'):
            if kind=='IRQ'and original.p&4:continue
            c=E.Shared.clone(original);parent=E.Shared.clone(original,raw);reference=E.Shared.clone(original)
            for z in(c,parent,reference):N.put(z.memory,NmiDisable=255);E.Shared.clear(z.memory)
            before=view(c);point=c.pc,c.sp;expected=list(before)
            for z in(c,parent):
                z.nmi()if kind=='NMI'else z.irq();until(z,point,nested=z is c and kind=='NMI')
            # At an interrupted shadow/mapper store boundary, NMI's real
            # audio bank restoration may complete a pending bank store;
            # IRQ need not touch that mapper. Derive only from actual parent
            # port writes, never from a hypothetical restoration policy.
            maps=list(expected[4])
            for at,value in parent.memory.writes:
                if at in(0x5115,0x5116):maps[1 if at==0x5115 else 2]=value
            expected[4]=tuple(maps)
            assert view(c)==view(parent),(kind,hex(original.pc),'paired foreground')
            assert view(c)[:5]==tuple(expected)[:5],(kind,hex(original.pc),'foreground registers/stack/ZP/SMC/maps',
                [(i,a,b)for i,(a,b)in enumerate(zip(view(c)[:5],tuple(expected)[:5]))if a!=b])
            # Genuine WWF music owns A1 scratch/saved-frame bytes and C2's
            # original500..5BF sound state. It runs during these busy NMIs.
            # All actual writes must match the unchanged parent ISR, and none
            # may touch actor/pose/private gameplay state.
            allowed=lambda bank,at:(bank==1 and(0x1fa7<=at<0x1fb1 or 0x1ff8<=at<0x1ffe))or(bank==2 and 0x500<=at<0x5c0)
            for bank in range(len(c.memory.ram)):
                for at,(a,b)in enumerate(zip(before[5][bank],c.memory.ram[bank])):
                    if a!=b:assert allowed(bank,at),(kind,'non-audio private effect',bank,hex(at))
            assert all(allowed(bank,at)for bank,at,val in c.memory.ram_writes),(kind,'non-audio private writer',c.memory.ram_writes)
            assert not any(bank==2 and(at in FIELDS or 0xa42<=at<0xa42+1687)
                           for bank,at,val in c.memory.ram_writes),(kind,'ISR pose/metadata writer')
            E.equal(c.memory,parent.memory,(kind,hex(original.pc),'pairedISR'))
            assert c.memory.writes==parent.memory.writes and c.memory.ram_writes==parent.memory.ram_writes
            # Copy only proven ISR-owned effects, then compare the entire worker.
            for at in(*range(0x17b),*range(0x200,0x800),*range(0x5c00,0x8000)):
                if c.memory[at]!=reference.memory[at]:
                    reference.memory[at]=c.memory[at];effects[kind,at]+=1
            reference.memory.ppuctrl=c.memory.ppuctrl
            assert c.memory.ram_writes==parent.memory.ram_writes
            for bank,at,val in parent.memory.ram_writes:
                reference.memory.ram[bank][at]=val
            for win,tag in enumerate(tuple(reference.memory.rawtags)):
                if not tag&128:reference.memory.raw_page(win,tag)
            E.Shared.clear(c.memory);E.Shared.clear(reference.memory)
            until(c,stop);until(reference,stop)
            assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==(reference.a,reference.x,reference.y,reference.p,reference.sp,reference.pc)
            E.equal(c.memory,reference.memory,(kind,hex(original.pc),'whole worker continuation'))
            counts[kind]+=1
    for sample in deep.values():
        c=E.Shared.clone(sample);parent=E.Shared.clone(sample,raw)
        point=c.pc,c.sp;before=view(c)
        for z in(c,parent):E.Shared.clear(z.memory);z.irq();until(z,point)
        assert view(c)==view(parent)==before,('nestedIRQ',point)
        E.equal(c.memory,parent.memory,('nestedIRQ',point));counts['nestedIRQ']+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),minimum_ISR_SP=minimum_sp,
        foreground_live_stack_SMC_ZP_physical_WRAM_and_continuation_exact=True,
        actual_parent_matched_ISR_effects=[(k,hex(at),n)for(k,at),n in sorted(effects.items())])


def qualify(raw):
    assert digest(raw)==C.BASE_SHA256,digest(raw)
    image=C.compose(raw);assert C.inverse(image)==raw
    bundle=W.Symbols.bundle();metas,metadata=metadata_proof(raw,bundle)
    proof=dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=digest(raw),
        candidate_SHA256=digest(image),runtime_SHA256=digest(C.program()[0]),
        extents=C.extents(),metadata=metadata,ingress=ingress(raw,bundle))
    seeds,proof['cold_and_Main']=cold_main(raw,image,bundle)
    proof['public_standalone_and_invalidation']=poses(seeds,metas)
    proof['constructor_domain']=constructor_domain(seeds)
    proof['mapper_domain']=mapper_domain(next(iter(seeds.values()))[0],raw,image)
    proof['interrupts']=interrupts(raw,image)
    assert C.inverse(image)==raw
    owned={i for at,old,new,label in C.changes()for i in range(at,at+len(old))}
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(raw,image)))
    proof['all_unowned_native_CHR_packets_cookies_assets_exact']=True
    proof['bindings']={str(p):digest(p.read_bytes())for p in(
        Path(C.__file__),Path(__file__),Path(E.__file__),
        Path('tools/reference/wwf_hogan_runtime_v13.s'),
        Path('tools/reference/wwf_roster_pose_decoder_v1.s'),
        Path('tools/audit/join_wwf_roster_bounded_v1.py'))}
    return proof


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent',type=Path,default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    ap.add_argument('--receipt',type=Path)
    args=ap.parse_args();proof=qualify(args.parent.read_bytes())
    if args.receipt:
        assert args.receipt.resolve().parent==Path('build/shared-wwf-pose-1130').resolve()
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
    print('WWF_POSE_PASS '+json.dumps(proof,separators=(',',':')),flush=True)

