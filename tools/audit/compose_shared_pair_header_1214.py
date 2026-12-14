"""Normal-producer paired-header admission for the C1 owners.

The real constructor retains every payload copy/readback and both full16-byte
header commits. A valid initialized pair is identified by each bank's first
four bytes. Arbitrary corruption of immutable header tails is outside scope.
No state, storage lease, emulator, ROM writer, or installation API is added.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

PARENT='5de928e2aa2ef4737eee1b2c3e13873a7aec9788501a084c6fa96dd8d43aa9c9'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
ROOT=Path(__file__).resolve().parents[2]
START,END,CHANGE=0xaf23,0xaf4f,0xaf30
OLD=bytes.fromhex('ada17d48a2038ea17d8e1651a00fb9e0dfd108d01288b9e0dfd108d00a8810eecae001d0e1b00118684cc280')
H=lambda data:sha256(data).hexdigest()
off=lambda pc,bank=65:16+bank*8192+(pc&8191)


def guards(raw,reverse=False):
    assert len(raw)==2097168
    expected=bytearray(OLD)
    if reverse:expected[CHANGE-START]=3
    assert raw[off(START):off(END)]==expected,'Whole paired-header implementation'
    for pc in(0xae64,0xaef6,0xaf56):
        assert raw[off(pc):off(pc)+3]==bytes.fromhex('2023af'),'Actual cold/warm/retire roots'
    assert raw[off(0x80c2,126):off(0x80c2,126)+7]==bytes.fromhex('8da17d8d165160')


def transform(raw,reverse=False):
    raw=bytes(raw);guards(raw,reverse)
    at=off(CHANGE)
    return raw[:at]+bytes((15 if reverse else 3,))+raw[at+1:]


def compose(raw):
    assert H(raw)==PARENT
    return transform(raw)


def inverse(image):
    raw=transform(image,True)
    assert H(raw)==PARENT and compose(raw)==bytes(image)
    return raw


def cookies(raw):
    result={}
    def read(pc,n):
        bank=126 if 0x8000<=pc<0xa000 else 65
        assert 0x8000<=pc<0xc000
        at=off(pc,bank);return raw[at:at+n]
    for index in range(8):
        ptr=read(0xabaf+index,1)[0]|read(0xabb7+index,1)[0]<<8
        owner=36 if index==7 else 37+index
        header=read(ptr,16)
        assert header[:2]==bytes((0xa7,owner)),(index,hex(ptr),header.hex())
        result[owner]=dict(index=index,pointer=ptr,header=header.hex(),prefix=header[:4].hex())
    # Jay/Steve have one separately stack-typed shared packet. Their genuine
    # A696 wrapper supplies this descriptor only at its A6AA return word.
    ptr=0xa728;header=read(ptr,16)
    assert header[:4]==bytes.fromhex('aa10200e')
    result['jay_steve']=dict(pointer=ptr,header=header.hex(),prefix=header[:4].hex(),raw=16,alternates=[32,64])
    assert len({row['prefix']for row in result.values()})==9,'All nine retained packet prefixes are distinct'
    return result


def classes():
    import check_ff_white_mushroom_current_1110 as W
    import check_hogan_current_bounded_v1 as N
    class Watch(N.Bus):
        def __init__(self,b):
            self.monitor=False;self.violations=[];self.invalidated=set()
            super().__init__(b)
        def __setitem__(self,at,value):
            if self.monitor and isinstance(at,int)and at>=0x8000:
                bank=self.rawtags[(at-0x8000)//8192];offset=at&8191
                if bank in(2,3):
                    valid=self.ram[bank][0x1fe0]in(0xa7,0xaa)
                    if offset==0x1fe0 and value not in(0xa7,0xaa):self.invalidated.add(bank)
                    if valid and 0x1fe1<=offset<0x1ff0 and self.ram[bank][offset]!=(value&255):
                        self.violations.append((bank,hex(at),value))
            return super().__setitem__(at,value)
    return W,N,Watch


def fields(m,owner):
    W,N,_=classes()
    N.put(m,SelectedCharacter=owner,OperMode=1,OperMode_Task=3,GameEngineSubroutine=8,
          NmiDisable=255,FamilyMainCommit=1,DisableScreenFlag=1,CurrentBankC=2,
          TimerControl=0,GamePauseStatus=0,FrameCounter=1,Player_X_Position=48,
          Player_PageLoc=0,Player_Y_Position=176,Player_Y_HighPos=1,NumberofLives=2,
          Mirror_PPUMASK=0,Mirror_PPUCTRL=160,ReloadCHRBank=0)
    m.ppuctrl=160;m.raw_page(2,2)


def invoke(m,target,a=83,x=71,y=109,p=0x71):
    W,N,_=classes()
    m[0x16a]=a;m[0x16c]=target&255;m[0x16d]=target>>8
    c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xc1,x,y,p,224;c.stPushWord(0x5aff)
    for _ in range(5000000):
        if(c.pc,c.sp)==(0x5b00,224):break
        op=m[c.pc];assert op and c.disassemble[op][0]!='???',('Pair opcode',hex(target),hex(c.pc),c.sp,op,m.rawtags)
        c.step()
    else:raise AssertionError(('Pair bound',hex(target),hex(c.pc),c.sp,m.rawtags))
    return c,dict(A=c.a,X=c.x,Y=c.y,P=c.p,SP=c.sp,CPU=c.processorCycles)


def clear(m):
    for attr in('writes','ram_writes','ppu_log','blocked'):getattr(m,attr).clear()


def equal(a,b,ca,cb,label):
    assert(ca.a,ca.x,ca.y,ca.p,ca.sp)==(cb.a,cb.x,cb.y,cb.p,cb.sp),(label,'AXYP/SP')
    for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000)):
        # Inspection must not read device registers such as PPUDATA.
        assert bytes(list.__getitem__(a,slice(lo,hi)))==bytes(list.__getitem__(b,slice(lo,hi))),(label,'native/SMC/liveframe',hex(lo))
    assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches,(label,'WRAM/maps/CHR')
    assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads and a.vram==b.vram,(label,'PPU')
    assert a.ram_writes==b.ram_writes,(label,'ordered private writes')
    assert not a.blocked and not b.blocked


def cold_models(raw,image):
    W,N,Watch=classes();bundle=W.Symbols.bundle();known=cookies(raw)
    models={};rows=[]
    specs=[(owner,owner,None)for owner in range(36,44)]+[('Jay',16,32),('Steve',16,64)]
    for key,owner,variant in specs:
        pair=[];outs=[]
        for code in(raw,image):
            m=Watch(dict(bundle,raw=code))
            for bank in(2,3):m.ram[bank][:]=bytes([0x9d])*8192
            fields(m,owner)
            if variant is not None:m[0x730b]=variant
            m.monitor=True;clear(m)
            target=0xa696 if variant is not None else 0xa87f if owner==36 else 0xae00
            c,out=invoke(m,target)
            assert c.p&1,(owner,'Cold rejected',out)
            expected=bytes.fromhex(known['jay_steve'if variant is not None else owner]['header'])
            assert all(bytes(m.ram[bank][0x1fe0:0x1ff0])==expected for bank in(2,3)),(key,'Full committed pair',
                [bytes(m.ram[bank][0x1fe0:0x1ff0]).hex()for bank in(2,3)])
            assert m.invalidated=={2,3}and not m.violations,(owner,'Header invalidation',m.invalidated,m.violations)
            assert m.ppu_reads>1000,(owner,'Actual cold PPU transport')
            pair.append(m);outs.append((c,out))
        equal(*pair,outs[0][0],outs[1][0],('actual cold',key))
        models[key]=pair
        rows.append(dict(owner=owner,identity=key,alternate=variant,target=target,CPU=[o[1]['CPU']for o in outs],
                         buffered_reads=pair[0].ppu_reads,full_committed_header=expected.hex(),
                         both_invalidated_before_tail_writes=True))
        for m in pair:clear(m)
    return models,rows


def matrix(raw,image):
    from collections import Counter
    W,N,_=classes();models,cold_rows=cold_models(raw,image)
    known=cookies(raw);counts=Counter();costs=Counter();rows=[]
    def paired(pair,target,label,**kw):
        outputs=[]
        for m in pair:
            clear(m);outputs.append(invoke(m,target,**kw))
        equal(*pair,outputs[0][0],outputs[1][0],label)
        counts[label[0]]+=1;costs[label[0],outputs[0][1]['CPU']-outputs[1][1]['CPU']]+=1
        return outputs
    for owner in range(36,44):
        target=0xa800 if owner==36 else 0xaee2
        for flags in range(256):
            pair=[N.fork(m)for m in models[owner]]
            out=paired(pair,target,('valid_header_allP',owner,flags),a=flags^83,x=flags^71,y=flags^109,p=flags)
            assert out[1][0].p&1
        pair=[N.fork(m)for m in models[owner]]
        cold_target=0xa87f if owner==36 else 0xae00
        reads=[m.ppu_reads for m in pair]
        out=paired(pair,cold_target,('genuine_warm_constructor',owner))
        assert out[1][0].p&1 and [m.ppu_reads-r for m,r in zip(pair,reads)]==[0,0],(owner,out[0][1],out[1][1],reads,[m.ppu_reads for m in pair])
        # Header validity may have been retired while its immutable tail is
        # retained. Invoke the real public release, then the next owner's
        # actual forced-blank constructor; no synthetic invalidation.
        destination=36+(owner-35)%8
        pair=[N.fork(m)for m in models[owner]]
        for m in pair:fields(m,destination);m.invalidated=set();m.violations=[]
        out=paired(pair,0xae0a,('real_owner_retire',owner,destination))
        assert all(m.ram[b][0x1fe0]==0 for m in pair for b in(2,3))
        assert all(not m.violations and m.invalidated=={2,3}for m in pair)
        out=paired(pair,0xa87f if destination==36 else 0xae00,('real_owner_transition',owner,destination))
        expected=bytes.fromhex(known[destination]['header'])
        assert out[1][0].p&1 and all(bytes(m.ram[b][0x1fe0:0x1ff0])==expected for m in pair for b in(2,3))
        rows.append(dict(old_owner=owner,new_owner=destination,both_full_headers_committed=expected.hex()))
        # Coherent genuinely produced foreign pairs and partial old/new pairs
        # model actual temporal borrowers, not arbitrary corrupt payloads.
        for foreign in range(36,44):
            if foreign==owner:continue
            for layout in('both_foreign','bank2_foreign','bank3_foreign'):
                pair=[N.fork(m)for m in models[owner]]
                for i,m in enumerate(pair):
                    for bank in(2,3):
                        if layout=='both_foreign'or layout=='bank'+str(bank)+'_foreign':
                            m.ram[bank][:]=models[foreign][i].ram[bank]
                # The leaf checker promises carry, not rejection-Y. The real
                # public row restores caller Y from its actual protected frame.
                public=0xaa88 if owner==36 else 0xb08c
                out=paired(pair,public,('coherent_owner_pair',owner,foreign,layout))
                assert not out[1][0].p&1
    for key in('Jay','Steve'):
        for flags in(0x31,0x71,0xb1,0xf1):
            pair=[N.fork(m)for m in models[key]]
            out=paired(pair,0xa696,('typed_Jay_Steve_warm',key,flags),p=flags)
            assert out[1][0].p&1
    return dict(passed=True,actual_cold=cold_rows,counts=dict(counts),
        savings=[dict(group=g,cycles=s,count=n)for(g,s),n in sorted(costs.items())],
        actual_registered_transitions=rows,
        complete_AXYP_native_ZP_SMC_WRAM_maps_CHR_live_stack_PPU_and_ordered_private_writes_exact=True,
        source_scope='Actual ten producer constructors for nine packet prefixes, all256P on eight raw-owner warm predicates, stack-typed Jay/Steve warm wrappers, real retirement/ring transitions, coherent foreign/partial pairs through real public rows. No arbitrary corruption or native timing claim.')


def extra_transitions(raw,image):
    """Actual AA Jay/Steve acquisition across the paired A7 manager family."""
    W,N,_=classes();models,cold_rows=cold_models(raw,image);known=cookies(raw)
    rows=[]
    for key,variant in(('Jay',32),('Steve',64)):
        for old,new in((key,38),(38,key)):
            pair=[N.fork(m)for m in models[old]];outputs=[]
            for m in pair:
                fields(m,16 if isinstance(new,str)else new)
                if isinstance(new,str):m[0x730b]=variant
                m.invalidated=set();m.violations=[];clear(m)
                outputs.append(invoke(m,0xa696 if isinstance(new,str)else 0xae00))
            equal(*pair,outputs[0][0],outputs[1][0],('AA/A7 real transition',old,new))
            expected=bytes.fromhex(known['jay_steve'if isinstance(new,str)else new]['header'])
            assert all(o[0].p&1 for o in outputs)
            assert all(m.invalidated=={2,3}and not m.violations for m in pair)
            assert all(bytes(m.ram[b][0x1fe0:0x1ff0])==expected for m in pair for b in(2,3))
            rows.append(dict(old=old,new=new,alternate=variant,
                source_retire_and_both_invalidations_before_new_header_tail_writes=True,
                full_committed_pair=expected.hex(),CPU=[o[1]['CPU']for o in outputs]))
    # A coherent AA pair cannot satisfy an A7 owner. Compare the actual public
    # protected frame rather than the private checker's dead rejection-Y.
    rejects=0
    for owner in range(36,44):
        for key in('Jay','Steve'):
            for layout in('both','bank2','bank3'):
                pair=[N.fork(m)for m in models[owner]];outputs=[]
                for i,m in enumerate(pair):
                    for bank in(2,3):
                        if layout=='both'or layout=='bank'+str(bank):m.ram[bank][:]=models[key][i].ram[bank]
                    clear(m);outputs.append(invoke(m,0xaa88 if owner==36 else 0xb08c))
                equal(*pair,outputs[0][0],outputs[1][0],('AA rejected by A7 public row',owner,key,layout))
                assert all(not o[0].p&1 for o in outputs);rejects+=1
    return dict(passed=True,actual_cold_producer_fixtures=len(cold_rows),
        real_typed_AA_A7_transitions=rows,real_protected_row_rejections=rejects,
        full_AXYP_native_SMC_WRAM_maps_CHR_PPU_live_stack_and_ordered_private_writes_exact=True,
        source_scope='Genuinely constructed Jay/Steve/Prince pairs, actual cold wrapper and manager transitions, and coherent AA partial pairs at actual public A7 rows. No synthetic invalidation or arbitrary corruption.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--stage',choices=('layout','cold','matrix','extra-transitions'),default='layout');args=ap.parse_args()
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    result=dict(passed=True,qualified=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),cookies=cookies(raw),
        changed_byte=dict(physical_PRG=65,CPU=CHANGE,old=15,new=3),
        source_domain='Normal initialized coherent cache pairs, immutable header tails and real invalidation/constructors. Arbitrary damaged tails/old savestates excluded.',
        full_payload_constructor_readback_and_full_header_commits_unchanged=True)
    if args.stage=='cold':
        _,result['actual_cold']=cold_models(raw,image)
    elif args.stage=='matrix':result['matrix']=matrix(raw,image)
    elif args.stage=='extra-transitions':result['extra_transitions']=extra_transitions(raw,image)
    args.output.mkdir(parents=True,exist_ok=True);path=args.output/'receipt.json'
    aggregate=json.loads(path.read_text())if path.exists()else dict(stages={})
    section=aggregate.setdefault('paired_header_1214',dict(stages={}))
    if section['stages']:
        prior=next(iter(section['stages'].values()))['parent_SHA256']
        if prior!=PARENT:
            section.setdefault('previous_builds',{})[prior]=section['stages'];section['stages']={}
    section['stages'][args.stage]=result
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(stage=args.stage,candidate_SHA256=H(image),receipt=str(path),
                         receipt_SHA256=H(path.read_bytes()))),flush=True)


if __name__=='__main__':main()
