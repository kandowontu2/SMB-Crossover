"""In-memory BF Main-end3-byte funder and two real predicate callers.

No runtime address is allocated: NewLease is an intercepted Python property
atFFFF. Only the exact45-byte native envelope and one retained JSR operand
are changed in fixture memory; no full cartridge candidate is created.
"""
import argparse
from collections import Counter
from pathlib import Path
import json

import study_shared_ff_scoped_check_1203 as Primitive
import check_shared_ff_lease_boundaries_1203 as Boundaries
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header

ROOT=Primitive.ROOT;H=Primitive.H
PARENT=Primitive.PARENT
START,END,LEASE=0xB41B,0xB448,0xFFFF
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'


def program():
    source='''NewLease=$ffff
.segment "END"
End:
 jsr IsActive
 bcc Foreign
 inc $5fff
 bcs Ready
Foreign:
 lda #0
 sta $5fff
Ready:
 pla
 plp
 sta NewLease
 sta $0139
 rts
IsActive:
 lda $0771
 beq No
 lda $6002
 cmp #2
 bne No
 lda $5fee
 lsr
 bne No
 rts
No:
 clc
 rts
'''
    p=Primitive.Frozen.assemble(source,{'END':(START,END-START)})
    assert p['used']['END']==45 and p['symbols']['IsActive']==0xB433
    assert p['symbols']['No']==0xB446
    return p


def ingress(raw):
    get=lambda bank,pc,n:raw[16+(bank&127)*8192+(pc&8191):16+(bank&127)*8192+(pc&8191)+n]
    code=get(63,0xA000,8192)
    near=[];rel=[];readers=[];indexed=[]
    for i in range(8190):
        pc=0xA000+i;op=code[i];value=int.from_bytes(code[i+1:i+3],'little')
        if op in(0x20,0x4C)and START<=value<END:near.append((pc,op,value))
        if op in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            dest=pc+2+int.from_bytes(code[i+1:i+2],'little',signed=True)
            if START<=dest<END:rel.append((pc,op,dest))
        if op in(0xAD,0xAE,0xAC,0xBD,0xB9,0xDD,0xD9,0x8D,0x9D,0x99)and START<=value<END:
            readers.append((pc,op,value))
    assert near==[(0xB41B,0x20,0xB431),(0xB423,0x4C,0xB42B),(0xB453,0x20,0xB431)]
    external=[q for q in rel if not START<=q[0]<END]
    assert external==[(0xB402,0xF0,0xB41B)]
    assert not readers
    fixed=[];far=[];tagged=[]
    for k in range(128):
        q=get(k,0xA000,8192)
        for i in range(8190):
            dest=int.from_bytes(q[i+1:i+3],'little')
            if k in(63,119,120,125,126,127)and q[i]in(0xBD,0xB9,0xBE,0xBC,0x1D,0x19,0x3D,0x39,0x5D,0x59,0x7D,0x79,0xDD,0xD9,0xFD,0xF9,0x9D,0x99,0x1E,0x3E,0x5E,0x7E,0xDE,0xFE)and dest<END and dest+255>=START:
                indexed.append((k,0xA000+i,q[i],dest))
            if k in(119,120,125,126,127)and q[i]in(0x20,0x4C)and START<=dest<END:
                fixed.append((k,0xA000+i,q[i],dest))
            if q[i+2]==0xBF and START<=int.from_bytes(q[i:i+2],'little')<END:
                tagged.append((k,0xA000+i))
        for pc in range(START,END):
            needle=bytes((0xA9,pc&255,0x8D,0x6C,1,0xA9,pc>>8,0x8D,0x6D,1,0xA9,0xBF))
            if needle in q:far.append((k,pc))
    assert not fixed and not far and not indexed
    assert tagged==[(119,0xB0BB),(120,0xB0BB),(125,0xB0BB),(127,0xB0C6)]
    for k,p in tagged:
        assert get(k,p,3)==bytes.fromhex('20b4bf') # JSR BFB4, not data pointer BF:B420.
        assert get(k,p-5,5)==bytes.fromhex('a9878d1551')
    public=get(79,0xA000,8192);public_hits=[]
    for row in range(144):
        i=public[0x1975+row]
        target=public[0x18E5+row]|public[0x1A05+i]<<8;bank=public[0x1A33+i]
        if bank==0xBF and START<=target<END:public_hits.append((row,bank,target))
    assert not public_hits
    parts=Header.extract(raw)[0];private=[]
    for j,q in enumerate(parts):
        for pc in range(START,END):
            marker=pc.to_bytes(2,'little')+b'\xBF'
            setup=bytes((0xA9,pc&255,0x8D,0x6C,1,0xA9,pc>>8,0x8D,0x6D,1,0xA9,0xBF))
            if marker in q or setup in q:private.append((j,pc))
    assert not private
    rda=[]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]&127==63 and(raw[ho+i]&31)==0x14:rda.append((kind,i))
    assert not rda
    return dict(passed=True,same_BF_near_entries=near,external_relative=external,
        same_BF_literal_readers=readers,fixed_cross_A_near_entries=fixed,
        same_BF_and_fixed_all255_indexed_reader_patterns=indexed,
        canonical_native_SFC_entries=far,public144_entries=public_hits,
        decoded_private4_tagged_or_canonical_entries=private,RDA224_page14_reads=rda,
        tagged_raw_patterns=tagged,tagged_classification='Allfour are actual JSRBFB4 following A-map87, not BF:B420 pointers.',
        C_E_alias_scope='The actual scheduler source executes at A=BF. Numeric D4xx/F4xx calls belonging to other bank windows are not incoming BF entries; this does not grant arbitrary C=BF or raw private/interior APIs.',
        source_local_IsActive_calls=2,scope='Current canonical source entries/valid frames, actual two same-owner calls, fixed/public/decodedPrince4/RDA exclusions. No arbitrary synthesized pointer theorem.')


class Memory(bytearray):
    rawtags=(0xFE,0xBF,0x9C,0xFF)
    INITIAL=bytes((37*i+11)&255 for i in range(65536))
    def __init__(self,bank):
        super().__init__(self.INITIAL)
        bytearray.__setitem__(self,slice(0xA000,0xC000),bank)
        self.lease=0x80;self.log=[]
    def __getitem__(self,key):
        if key==LEASE:return self.lease
        return bytearray.__getitem__(self,key)
    def __setitem__(self,key,value):
        if isinstance(key,int):
            value&=255;self.log.append((key,value))
            if key==LEASE:self.lease=value;return
        return bytearray.__setitem__(self,key,value)


def run(c,stop):
    for _ in range(150):
        if stop(c):return c
        assert c.memory[c.pc]and c.memory[c.pc]not in Primitive.J.Strict.KIL
        assert c.disassemble[c.memory[c.pc]][0]!='???'
        c.step()
    raise AssertionError(('frame end caller bound',hex(c.pc),c.sp))


def pair(banks,case,kind,menu=0):
    cpus=[];stats=[]
    owner,mode,flag,status,commit=case
    active=mode!=0 and owner==2 and flag==1 and(kind=='end'or menu!=8)
    for which,bank in enumerate(banks):
        m=Memory(bank)
        for at,value in((0x6002,owner),(0x771,mode),(0x5FEE,flag),(0x5FFF,commit),
                       (0x7307,menu),(0x72DA,0x82 if flag&0x80 else 0)):
            bytearray.__setitem__(m,at,value)
        m.lease=status
        c=Primitive.J.Strict.Strict(memory=m,pc=0xB400 if kind=='end'else 0xB448)
        c.a,c.x,c.y,c.p,c.sp=0,0x62,0xB1,status,0xD0
        if kind=='end':
            # Genuine native LDA0 publication guaranteesZ1; all other saved
            # status bits remain variable. The real PHP/PHA are executed.
            c.p|=2;c.stPushWord(0x5AFF)
            stop=lambda z:(z.pc,z.sp)==(0x5B00,0xD0)
        else:
            # Actual B448 is reached by JMP, with oldA-map atop the caller
            # frame. It saves ONLY P, never A. No fabricated near JSR frame.
            bytearray.__setitem__(m,0x1D1,0x94)
            stop=lambda z:z.pc in(0xB464,0xF06F,0xF0D8)
        m.log=[];begin=c.processorCycles
        run(c,stop);cpus.append(c);stats.append(c.processorCycles-begin)
    a,b=cpus;ma,mb=a.memory,b.memory
    assert (a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc),(kind,case,'registers')
    # Normalize only the two declared immutable instruction extents. ALL
    # stack cells/native0100..017A/runtime data and all writes stay literal.
    left=bytes(ma);right=bytearray(mb)
    right[START:END]=left[START:END]
    right[0xB453:0xB456]=left[0xB453:0xB456]
    assert left==right,(kind,case,'fullmemory')
    oldlog=ma.log;newlog=[q for q in mb.log if q[0]!=LEASE]
    assert oldlog==newlog,(kind,case,'ordered writes')
    if kind=='end':
        assert mb.lease==0 and ma.lease==status
        indices=[i for i,q in enumerate(mb.log)if q[0]in(LEASE,0x139)]
        assert [mb.log[i]for i in indices]==[(LEASE,0),(0x139,0)]
        assert ma[0x5FFF]==((commit+1)&255 if active else 0)
    else:
        assert mb.lease==ma.lease==status
        assert a.pc==(0xB464 if active else(0xF0D8 if mode==0 or owner in(0,8,43,23,28)else 0xF06F))
    return stats,a.pc


def qualify(raw):
    assert H(raw)==PARENT
    original=raw[16+63*8192:16+64*8192]
    assert original[START&8191:END&8191]==bytes.fromhex('2031b49006eeff5f4c2bb4a9008dff5f68288d390160ad7107f010ad0260c902d009adee5fc901d00238601860')
    assert original[0x1453:0x1456]==bytes.fromhex('2031b4')
    p=program();modified=bytearray(original)
    modified[START&8191:END&8191]=p['images']['END']
    modified[0x1453:0x1456]=bytes.fromhex('2033b4')
    assert len(modified)==len(original)
    tables=ingress(raw);hist=Counter();counts=Counter();ends=Counter()
    with Primitive.J.strict_context():
        for kind in('end','NMI'):
            # Factor the branch domains: allflags withallP, allowners and
            # all modes separately; the unchanged prefix proves independence.
            cases=[(2,1,flag,status,(flag+status)&255)for flag in range(256)for status in range(256)]
            cases += [(owner,1,1,owner^0xA5,owner)for owner in range(256)]
            cases += [(2,mode,1,mode^0x69,mode)for mode in range(256)]
            for case in cases:
                cost,endpoint=pair((original,bytes(modified)),case,kind)
                counts[kind]+=1;hist[kind,cost[0],cost[1]]+=1;ends[kind,endpoint]+=1
        for status in range(256):
            cost,endpoint=pair((original,bytes(modified)),(2,1,1,status,status),'NMI',menu=8)
            counts['NMI_menu8_bypass']+=1;hist['NMI_menu8_bypass',cost[0],cost[1]]+=1
            ends['NMI_menu8_bypass',endpoint]+=1
    source=(ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s').read_text()
    assert source.count('jsr IsActive')==2
    assert 'inc RdsCommit             ; atomic odd->even completed activeRogueMain\n jmp EndReady'in source
    # These actual unchanged continuations prove A/NZ are killed before any
    # use even though the old predicate A differs. P is saved byPHP only.
    continuations={}
    for pc,value in((0xB448,'08ad0773c908d0034c3bb5'),(0xB45B,'28a9bf8d4501ad6201'),
                   (0xB53B,'adff5f29018dff5fadda72c982'),(0xB55A,'2868ad7107')):
        data=bytes.fromhex(value);assert original[pc&8191:(pc&8191)+len(data)]==data
        continuations[hex(pc)]=value
    paths=[Path(__file__),Path(Primitive.__file__),Path(Primitive.J.__file__),
      Path(Primitive.J.Strict.__file__),Path(Primitive.Frozen.__file__),Path(Residency.__file__),
      Path(Header.__file__),ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s',ROOT/'src/game.s',
      Path(Boundaries.__file__)]
    return dict(passed=True,source_CPU_only=True,input_SHA256=H(raw),runtime_candidate=False,
      RAM_allocated=False,NewLease=dict(fixture_address=LEASE,storage='intercepted Python property; not a runtime address'),
      program=dict(bytes=len(p['images']['END']),hex=p['images']['END'].hex(),symbols=p['symbols'],source=p['source'],
        native_bank=63,owned_half_open=[START,END],additional_JSR_patch=dict(PC=0xB453,old='2031b4',new='2033b4')),
      ingress=tables,cases=dict(counts),costs=[dict(caller=k,old=a,new=b,cases=n,delta=b-a)for(k,a,b),n in sorted(hist.items())],
      endpoints=[dict(caller=k,PC=pc,cases=n)for(k,pc),n in sorted(ends.items())],
      exact_all_AXYP_PC_SP_page1_native_0100_017A_all_RAM_and_ordered_writes=True,
      no_retired_stack_or_flag_masks=True,changed_immutable_code_only_normalized=True,
      actual_unchanged_NMI_continuation_bytes=continuations,
      flag_rule='Unchanged OperMode!=0/Selected2 prefix. Forflag0 LSR returnsC0/Z1 directly; flag1 returnsC1; flags2..255 takeNo/CLC. INC5FFF preserves returnedC1, so takenBCS replaces the old unconditionalJMP without using INC-producedNZ.',
      caller_lifetime='Main end executes realPHP/PHA and restoresA0/P before newSTAlease andSTA139. NMI callerB448 savesP only. ActiveB45B PLP restoresP andLDABF overwritesA/NZ beforestore; rejectionB53B LDA5FFF overwritesA/NZ beforebranch. V/D/I and returnedC alreadymatch. Thus changed predicateA/NZ cannot leak into either unchanged continuation.',
      coverage_scope='SourceAPI flat native-frame fixtures, not Mesen or captured hardwareNMI. End executes genuineB400 prologue withA0/Z1 andallotherstatusbits; NMI model uses its realJMP-entry oldA-map frame. ActiveNMI equality is established atB464 before unchanged owning processing; rejectedNMI is continued throughfullfallback tofixedF06F/F0D8.',
      remaining_integration='Actual lease address/funding/mount and changed-cutIRQ/NMI qualification remain Root integration gates. This local proof does not claim a whole owning Rogue decoder execution or arbitrary raw/interior entry.',
      source_SHA256={str(q.relative_to(ROOT)):H(q.read_bytes())for q in paths})


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);a=ap.parse_args()
    proof=qualify(Primitive.ROM.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=proof['passed'],source_SHA256=H(Path(__file__).read_bytes()),
      receipt_SHA256=H(a.output.read_bytes()),cases=proof['cases'],program=proof['program']['hex'],costs=proof['costs']),separators=(',',':')),flush=True)
