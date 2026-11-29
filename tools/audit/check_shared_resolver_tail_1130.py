"""Actual mapped shared caller/header pairs and real IRQ/busy-NMI cuts."""
import argparse
from collections import Counter
from pathlib import Path
import json
import re

import compose_shared_resolver_tail_1130 as Build
import check_hogan_current_bounded_v1 as N
from check_ff_stdout_controller_source_1110 import W


def clone(cpu,raw=None):
    mem=N.fork(cpu.memory)
    if raw is not None:
        mem.bundle=dict(mem.bundle,raw=raw)
        for win,tag in enumerate(tuple(mem.rawtags)):
            if tag&128:mem.raw_page(win,tag)
    out=N.NesMPU(memory=mem,pc=cpu.pc)
    out.a,out.x,out.y,out.p,out.sp=cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp
    out.processorCycles=cpu.processorCycles
    return out


def ingress(raw):
    rows=[];near=[]
    for bank in range(128):
        data=raw[16+8192*bank:16+8192*(bank+1)]
        for at in range(8192-14):
            if(data[at]==data[at+5]==data[at+10]==0xA9 and
                data[at+2:at+5]==bytes.fromhex('8d6c01')and data[at+7:at+10]==bytes.fromhex('8d6d01')and
                data[at+12]in(0x20,0x4C)and data[at+13:at+15]==bytes.fromhex('5a01')):
                target=data[at+1]+256*data[at+6]
                if data[at+11]==224 and Build.BASE<=target<Build.BASE+67:
                    rows.append(dict(bank=bank,PC=0xA000+at,target=target,call=data[at+12]))
        for op in (0x20,0x4C):
            for at in range(8190):
                if data[at]==op and Build.BASE<=data[at+1]+256*data[at+2]<Build.BASE+67:
                    near.append(dict(bank=bank,PC=0xA000+at,target=data[at+1]+256*data[at+2]))
    assert len(rows)==1 and rows[0]['bank']==87 and rows[0]['target']==Build.BASE,rows
    assert all(r['bank']not in(96,126,127)for r in near),near
    assert raw[Build.FILE-1]==0x60
    table=raw[Build.FILE+67:Build.FILE+175]
    assert not any(table[i+2]==224 and Build.BASE<=int.from_bytes(table[i:i+2],'little')<Build.BASE+67 for i in range(0,108,3))
    return dict(actual_SFC_macros=rows,near_other_bank_aliases=near,
        predecessor_RTS=True,target_table_cannot_enter_helper=True,
        mandatory_return_word=0x16D,mandatory_outer_bank=215)


def seed(raw,bundle):
    m=N.Bus(dict(bundle,raw=raw))
    carrier=raw[1048592+935*1024:1048592+959*1024]
    assert len(carrier)==24576
    for tag in (1,2,3):m.ram[tag][:]=carrier[(tag-1)*8192:tag*8192]
    N.put(m,OperMode=1,OperMode_Task=3,GameEngineSubroutine=8,NmiDisable=255,
        DisableScreenFlag=1,CurrentBank=215,CurrentBankC=2)
    m.raw_page(1,215);m.raw_page(2,2)
    assert bytes(m[0x15A:0x17B])==raw[8208:8241]
    return m


def run(parent,image,full=False,bt_neutral=False):
    b=W.Symbols.bundle();pair=[seed(raw,b)for raw in(parent,image)]
    router=parent[16+87*8192+0x1020:16+87*8192+0x1100]
    needle=bytes.fromhex('8d620168a868aa688d6a01')
    assert router.count(needle)==1
    target_PC=0xB020+router.index(needle)
    cf_at=W.location(b,'CfExternalCookie');bt_at=W.location(b,'BtCookie')
    cf_cookie=parent[cf_at:cf_at+16];bt_cookie=parent[bt_at:bt_at+16]
    assert len(cf_cookie)==len(bt_cookie)==16 and cf_cookie[0]==bt_cookie[0]==167
    bw_pc=W.address(b,'BwCheck');bw_tag=((W.location(b,'BwCheck')-16)//8192)|128
    cases=0;costs=Counter();checks=Counter();cuts=[];cut_keys=set();minimum=255
    def one(owner,slot,p=0x69,group=0,bad=None,mode=(1,3),capture=False):
        nonlocal cases,minimum
        outs=[]
        for gen,m in enumerate(pair):
            m.writes.clear();m.ram_writes.clear();m.ppu_log.clear()
            m.raw_page(1,215);m.raw_page(2,2)
            N.put(m,CurrentBank=215,CurrentBankC=2,SelectedCharacter=owner,FmGroups=group,
                OperMode=mode[0],OperMode_Task=mode[1],NmiDisable=255)
            m.ram[2][0x1FE0:0x1FF0]=cf_cookie;m.ram[2][0x1FE2]=(group>>3)&3
            m.ram[3][0x1FE0:0x1FF0]=bt_cookie
            if bad is not None:m.ram[2 if owner==31 else 3][0x1FE0+bad]^=1
            m[0x16A]=85;m[0x16C:0x16E]=(0xB020+3*slot).to_bytes(2,'little')
            c=N.NesMPU(memory=m,pc=0x15A);c.a,c.x,c.y,c.p,c.sp=215,71,37,p,224;c.stPushWord(0x5AFF)
            armed=None;worker=None;gets=[];seen=Counter()
            for step in range(15000):
                if(c.pc,c.sp)==(0x5B00,224):break
                tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
                if(tag,c.pc)==(224,Build.BASE-2*bool(gen and bt_neutral)):
                    assert m[0x101+c.sp]+256*m[0x102+c.sp]==0x16D and m[0x103+c.sp]==215
                    gets.append((c.a,c.x,c.y,c.p,c.sp))
                if(tag,c.pc)==(215,target_PC):armed=(c.a,m[0x16C]+256*m[0x16D])
                if(tag,c.pc)in((197,0xBF47),(221,0xADC0),(2,0xBE6E)):
                    seen[tag,c.pc]+=1
                if gen and capture and((tag==224 and Build.BASE-2*bt_neutral<=c.pc<Build.BASE+67)or(c.pc in range(0x15A,0x17B)and gets)):
                    key=(tag,c.pc,c.sp,owner,bad is not None)
                    if key not in cut_keys:cut_keys.add(key);cuts.append(clone(c))
                fixture=False
                if(tag,c.pc)==(bw_tag,bw_pc):
                    seen['unchanged_Bowser_header_fixture']+=1
                    c.p=(c.p&254)|(bad is None);fixture=True
                elif armed and((armed[0]==2 and(tag,c.pc)==(2,0xCA0B))or(armed[0]!=2 and(tag,c.pc)==armed)):
                    assert worker is None
                    worker=(armed,(c.a,c.x,c.y,c.p,c.sp),bytes(m[0x101+c.sp:0x200]),tuple(m.rawtags))
                    c.a,c.x,c.y,c.p=85^167,84,37^128,(p^197)|32;fixture=True
                minimum=min(minimum,c.sp)
                if fixture:c.pc=(c.stPopWord()+1)&65535;c.processorCycles+=6
                else:
                    assert m[c.pc],('Actual shared caller BRK',owner,slot,bad,hex(c.pc),m.rawtags,armed)
                    c.step()
            else:raise AssertionError(('Shared caller bound',owner,slot,bad,hex(c.pc),m.rawtags))
            outs.append(dict(regs=(c.a,c.x,c.y,c.p&0xEF,c.sp),callback=worker,gets=gets,
                maps=tuple(m.rawtags),smc=bytes(m[0x15A:0x17B]),page1_protocol=bytes(m[0x100:0x17B]),
                checks=dict(seen),cycles=c.processorCycles))
        a,z=outs
        for key in('regs','callback','gets','maps','smc','page1_protocol','checks'):
            assert a[key]==z[key],('Shared actual caller difference',key,owner,slot,group,bad,a[key],z[key])
        assert pair[0].ram==pair[1].ram,('Physical WRAM',owner,slot,bad)
        assert bytes(pair[0][0x101+224:0x200])==bytes(pair[1][0x101+224:0x200])
        assert list.__getitem__(pair[0],slice(0,0x100))==list.__getitem__(pair[1],slice(0,0x100))
        assert list.__getitem__(pair[0],slice(0x200,0x8000))==list.__getitem__(pair[1],slice(0x200,0x8000)),('Native data',owner,slot,bad)
        costs[owner,a['cycles']-z['cycles']]+=1
        for key,count in a['checks'].items():checks[str(key)]+=count
        cases+=1
    statuses=tuple(p for p in range(256)if p&32)if full else(32,49,105,229)
    for owner in(27,29,31,33):
        for slot in range(36):
            for p in statuses:one(owner,slot,p,capture=p==105 and slot==34)
        print('SHARED_PROGRESS '+json.dumps(dict(owner=owner,cases=cases)),flush=True)
    for owner in range(256):
        if owner not in(27,29,31,33):
            for slot in(0,4,12,13,29,34,35):one(owner,slot)
    for owner in(27,29,31,33):
        for group in(1,5,6,7,32,255):
            for mode in((0,0),(1,1)):
                for slot in(0,12,13,34,35):one(owner,slot,group=group,mode=mode)
    for owner in(31,33):
        for bad in range(16):
            for slot in(0,12,13,34,35):one(owner,slot,bad=bad,capture=bad==0 and slot==34)
    irq=interrupts(parent,cuts)
    return dict(passed=True,cases=cases,minimum_SP=minimum,all256_selectors=True,bt_neutral=bt_neutral,
        actual_R87_SFC_Wf_Bw_CF_BT_guard_code=True,explicit_unchanged_callback_and_Bowser_header_fixtures=True,
        exact_AXYP_SP_callback_live_stack_all33SMC_native_data_all_WRAM_maps=True,
        cycle_savings=[dict(owner=o,cycles=d,cases=n)for(o,d),n in sorted(costs.items())],
        guard_entry_counts=dict(checks),interrupts=irq,full_status_matrix=full)


def retired_status(raw):
    root=Path('build/wwf-roster-native-1101-v1')
    pins={'runtime.s':'758271c1a91286e4217b346138a3aa7cbe1ef5180b5c4994c09bb53c3ddcb2ed',
        'candidate.dbg':'582ed31688b4f0aefa685872274741f46106f68af030540922b4fdd96af8537f'}
    content={name:(root/name).read_bytes()for name in pins}
    assert all(Build.H(content[name])==pin for name,pin in pins.items())
    text=content['runtime.s'].decode();debug=content['candidate.dbg'].decode()
    mentions=[line.strip()for line in text.splitlines()if'WfOneLifeStatus'in line]
    assert len(mentions)==2 and'WfOneLifeStatus:lda #0'in mentions[0]and mentions[1]=='Target WfOneLifeStatus'
    assert not any('WfOneLifeStatus'in line for line in text.splitlines()if line.startswith('.export'))
    symbol=next(line for line in debug.splitlines()if line.startswith('sym\t')and'name="WfOneLifeStatus"'in line)
    assert 'val=0xB796,'in symbol and'ref=316187+316187+316187,'in symbol
    assert raw[Build.FILE-4:Build.FILE]==bytes.fromhex('60a90060')
    table=raw[Build.FILE+67:Build.FILE+175]
    assert table[18:21]==bytes.fromhex('dba686')
    assert not any(table[i+2]==224 and int.from_bytes(table[i:i+2],'little')==0xB796 for i in range(0,108,3))
    for bank in(96,126,127):assert bytes.fromhex('96b7')not in raw[16+bank*8192:16+(bank+1)*8192]
    branches=[];page=raw[16+96*8192:16+97*8192]
    # The old listing was pruned.  A stronger conservative byte census over
    # the actual whole bank also finds no possible relative branch into it.
    for i in range(8191):
        pc=0xA000+i
        if page[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=pc+2+(page[i+1]if page[i+1]<128 else page[i+1]-256)
            if 0xB796<=target<0xB799:branches.append((pc,target))
    assert not branches
    hu=raw[16+79*8192:16+80*8192]
    assert not any(hu[0x1A33+hu[0x1975+i]]==224 and hu[0x18E5+i]+256*hu[0x1A05+hu[0x1975+i]]==0xB796 for i in range(144))
    return dict(passed=True,retained_source_PINS=pins,local_not_exported=True,source_consumers=mentions,
        debug_symbol=symbol,all_bank96_byte_offsets_checked_for_relative_branch=True,
        former_single_descriptor_replaced_by_P1Late=(134,0xA6DB),source_relative_branch_inbounds=branches,
        all36_Wf_144_Hu_targets_exclude_status=True,resource=(0xB796,0xB799),used=(0xB797,0xB799))


def interrupts(parent,cuts):
    counts=Counter();reconciled=Counter();minimum=255
    def view(c):
        m=c.memory
        return ((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15A:0x17B]),bytes(m[3:11]),tuple(m.rawtags),tuple(bytes(r)for r in m.ram))
    def finish(c,stop):
        nonlocal minimum
        for count in range(100000):
            if(c.pc,c.sp)==stop:return
            minimum=min(minimum,c.sp)
            assert c.memory[c.pc],('Actual shared ISR BRK',hex(c.pc),c.memory.rawtags)
            c.step()
        raise AssertionError(('Actual ISR bound',hex(c.pc),c.sp))
    for sample in cuts:
        for kind in('busy_NMI',)+(('IRQ',)if not sample.p&4 else()):
            c=clone(sample);ref=clone(sample,parent)
            for z in(c,ref):
                z.memory.writes.clear();z.memory.ram_writes.clear();z.memory.ppu_log.clear()
            before=view(c);stop=c.pc,c.sp
            expected=list(before)
            # The unchanged SFC stores its shadow immediately before5115.
            # An interrupt at that pending store may restore the shadow early;
            # the resumed STA writes exactly the same bank again.
            if 0x15A<=c.pc<0x17B and bytes(c.memory[c.pc:c.pc+3])==bytes.fromhex('8d1551'):
                assert c.a==c.memory[0x145]
                mapping=list(before[4]);mapping[1]=c.memory[0x145]
                expected[4]=tuple(mapping)
            if kind=='busy_NMI':c.nmi();ref.nmi()
            else:c.irq();ref.irq()
            finish(c,stop);finish(ref,stop)
            assert view(c)==view(ref),('Paired original ISR',kind,hex(sample.pc))
            if view(c)[4]!=before[4]:reconciled[kind,sample.pc]+=1
            else:expected[4]=before[4]
            assert view(c)==tuple(expected),('Foreground restore',kind,hex(sample.pc),
                [(i,str(a)[:150],str(z)[:150])for i,(a,z)in enumerate(zip(before,view(c)))if a!=z],
                [(bank,hex(at),u,v)for bank in range(4)for at,(u,v)in enumerate(zip(before[5][bank],view(c)[5][bank]))if u!=v][:12])
            assert c.memory.writes==ref.memory.writes and c.memory.ram_writes==ref.memory.ram_writes and c.memory.ppu_log==ref.memory.ppu_log
            counts[kind]+=1
    return dict(passed=True,captured_contexts=len(cuts),vectors=dict(counts),minimum_SP=minimum,
        existing_pending_mapper_store_reconciliations=[dict(kind=k,PC=p,count=n)for(k,p),n in sorted(reconciled.items())],
        actual_unchanged_vectors=True,paired_full_native_data_and_ordered_bus_writes=True,
        source_foreground_AXYP_SP_live_stack_all33SMC_maps_and_WRAM_preserved=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--rom',type=Path,default=Path('build/prince-ground-bank-grab-1129/candidate.nes'))
    ap.add_argument('--full',action='store_true');ap.add_argument('--bt-neutral',action='store_true');args=ap.parse_args()
    raw=args.rom.read_bytes();image=Build.compose(raw,bt_neutral=args.bt_neutral)
    proof=dict(parent_SHA256=Build.H(raw),candidate_SHA256=Build.H(image),
        source_SHA256=Build.H(Path(Build.__file__).read_bytes()),checker_SHA256=Build.H(Path(__file__).read_bytes()),
        inverse_exact=Build.inverse(image)==raw,changed_span=(Build.FILE-2*args.bt_neutral,Build.FILE+Build.SIZE),
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),all108_table_bytes_exact=True,
        ingress=ingress(raw),retired_status=retired_status(raw)if args.bt_neutral else None,
        CPU=run(raw,image,args.full,args.bt_neutral),Mesen=False,installed=False)
    proof['passed']=True
    args.output.mkdir(exist_ok=True)
    candidate=args.output/'candidate.nes'
    if candidate.exists():assert candidate.read_bytes()==image,'Preserve the frozen candidate bytes'
    else:candidate.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_RESULT '+json.dumps({k:v for k,v in proof.items()if k not in('ingress','CPU','retired_status')}|
        dict(cases=proof['CPU']['cases'],interrupts=proof['CPU']['interrupts'],
             owning_savings=[r for r in proof['CPU']['cycle_savings']if r['owner']in(27,29,31,33)])),flush=True)


if __name__=='__main__':main()
