"""Original FF1 music driver component; one aggregate, no host/ROM mount.

Recover instructions and all data directly from the retained exact USA ROM.
The documented bank0D disassembly guides addresses only. Static control flow
is decoded from bytes, all original score loops remain executable, and every
APU intent is compared in order with the original program. No replay codec.
Fixture addresses are NOT current PRG/RAM allocations.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

H=lambda b:sha256(b).hexdigest()
SOURCE=Path('C:/NES/Final Fantasy (USA).nes')
SOURCE_SHA='2f5d5ff2e22fb31c64d92dc783af443f94340b365595cd6b8d77e8c9b3a54820'
START,STOP=0xb000,0xb2f3
DATA_STOP=0xb5c9
SCORE_STOP=0x9da0
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
ROLES=dict(normal=0x44,water=0x45,underground=0x4b,castle=0x48,bonus=0x4f,
           intro=0x41,star=0x46,die=0x52,game_over=0x52,win=0x53,win_castle=0x54,hurry=0x50)
IDENTITIES=['FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF']
STATE_KEYS=tuple(range(0xb0,0xf0))+tuple(range(0x4b,0x4e))+(0x7e,)+tuple(range(0,0x20))


def ranges(values):
    out=[]
    for at in sorted(values):
        if out and out[-1][1]==at:out[-1][1]+=1
        else:out.append([at,at+1])
    return out


def original():
    raw=SOURCE.read_bytes();assert H(raw)==SOURCE_SHA and len(raw)==262160
    assert raw[4]==16 and raw[5]==0 and(raw[6]>>4|raw[7]&0xf0)==1
    bank=raw[16+13*16384:16+14*16384]
    assert bank[0x3000:0x3003]==bytes.fromhex('4c99b0')
    assert bank[0x3099:0x309d]==bytes.fromhex('a54b1012')
    return raw,bank


def decode(bank):
    byte=lambda a:bank[a-0x8000]
    word=lambda a:byte(a)|byte(a+1)<<8
    todo=[START];code={}
    while todo:
        pc=todo.pop()
        if pc in code:continue
        assert START<=pc<STOP,('Original control left music engine',hex(pc))
        op=byte(pc);name,mode=MPU.disassemble[op];assert name not in ('???','BRK')
        n=SIZES[mode];value=byte(pc+1) if n==2 else word(pc+1) if n==3 else None
        if mode=='rel':value=(pc+2+(value if value<128 else value-256))&65535
        code[pc]=dict(name=name,mode=mode,bytes=n,value=value,opcode=op)
        if name in BRANCH:todo.extend((value,pc+n))
        elif name=='JSR':todo.extend((value,pc+n))
        elif name=='JMP':assert mode=='abs';todo.append(value)
        elif name not in ('RTS','RTI'):todo.append(pc+n)
    occupied={a:pc for pc,q in code.items() for a in range(pc,pc+q['bytes'])}
    assert len(occupied)==sum(q['bytes'] for q in code.values()), 'Overlapping source instructions'
    assert set(range(START,STOP))-set(occupied)==set(range(0xb091,0xb099))
    assert all(q['mode']!='ind' for q in code.values())
    assert {q['value'] for q in code.values() if q['mode']=='iny'}=={0x10,0x18}
    assert all(q['name']=='LDA' for q in code.values() if q['mode']=='iny')
    assert not {q['name'] for q in code.values()}&{'TSX','TXS','PHA','PLA','PHP','PLP','RTI'},'Source stack holds return addresses only'
    return code


def private(at,indexed=False):
    if indexed:
        assert 0<=at<=15
        return 0x7400-0xb0+at
    if 0xb0<=at<=0xef:return 0x7400+at-0xb0
    if 0x4b<=at<=0x4d:return 0x7440+at-0x4b
    if at==0x7e:return 0x7443
    if 0<=at<=0x1f:return 0x7444+at
    raise AssertionError(('Unclassified source RAM',hex(at)))


def program(bank):
    code=decode(bank);writes=sorted({q['value'] for q in code.values() if q['name']=='STA' and q['mode']=='abs' and 0x4000<=q['value']<=0x4017})
    lines=['.setcpu "6502"','.segment "FF_CORE"']
    for pc in sorted(code):
        q=code[pc];name,mode,value=q['name'],q['mode'],q['value'];lines.append(f'FfP{pc:04X}:')
        if name in ('JSR','JMP') or mode=='rel':text=name.lower()+f' FfP{value:04X}'
        elif name=='STA' and mode=='abs' and value in writes:text=f'jsr FfWrite{value:04X}'
        elif mode in ('imp','acc'):text=name.lower()+(' a' if mode=='acc' else '')
        elif mode=='imm':text=name.lower()+f' #${value:02x}'
        elif mode=='iny':text=f'jsr FfRead{value:02X}'
        elif mode in ('zpg','zpx','zpy'):
            assert mode!='zpy'
            text=name.lower()+f' ${private(value,mode=="zpx"):04x}'+(',x' if mode=='zpx' else '')
        else:
            assert mode in ('abs','abx','aby'),q
            if value<256:value=private(value,mode=='abx')
            elif value<0x8000:raise AssertionError(('Unclassified low absolute operand',q))
            elif 0x8000<=value<SCORE_STOP:value+=0x4000
            else:assert START<=value<DATA_STOP,('Unclassified original ROM data',q)
            text=name.lower()+f' ${value:04x}'+(',x' if mode=='abx' else ',y' if mode=='aby' else '')
        lines.append(' '+text+f' ; source{pc:04X}')
    # Source pointers remain literal virtual8000..9D9F orB091/B2F3..B5C8.
    # C000 contains the exact score. Original table addresses stay literal.
    # Fixture ZP03/04 are borrowed together and stack-restored before return.
    for ptr in (0x10,0x18):
        lo=private(ptr);hi=private(ptr+1)
        lines.extend([f'FfRead{ptr:02X}:',' php',' lda $0003',' pha',' lda $0004',' pha',
                      f' lda ${lo:04x}',' sta $0003',f' lda ${hi:04x}',f' bne FfReadRom{ptr:02X}',
                      ' lda $0003',' clc',' adc #$44',' sta $0003',' lda #$74',
                      f' jmp FfReadMapped{ptr:02X}',f'FfReadRom{ptr:02X}:',' cmp #$a0',
                      f' bcs FfReadMapped{ptr:02X}',' clc',' adc #$40',f'FfReadMapped{ptr:02X}:',
                      ' sta $0004',' lda ($03),y',' sta $7464',' pla',' sta $0004',' pla',' sta $0003',
                      ' plp',' lda $7464',' rts'])
    for address in writes:
        i=address-0x4000
        lines.extend([f'FfWrite{address:04X}:',f' sta ${0x7500+i:04x}',' php',' pha',' lda #1',
                      f' sta ${0x7520+i:04x}',' pla',' plp',' rts'])
    # Standalone lifecycle fixture. These addresses do not allocate host RAM.
    # Cold/request/stop are exact operations on the source driver contract.
    # Tick pauses and refuses a released owner before entering the core.
    lines.extend(['FfCold:',' pha',' lda #0',' ldx #100','FfColdState:',
                  ' sta $7400,x',' dex',' bpl FfColdState',' ldx #23','FfColdApu:',
                  ' sta $7500,x',' sta $7520,x',' dex',' bpl FfColdApu',
                  ' pla','FfRequest:',' sta $7440',' rts',
                  'FfStop:',' lda #$80',' sta $7440',' jmp FfPB000',
                  'FfRelease:',' jsr FfStop',' lda #0',' sta $7471',' rts',
                  'FfTick:',' lda $7470',' bne FfTickDone',' lda $7471',
                  ' beq FfTickDone',' jmp FfPB000','FfTickDone:',' rts'])
    source='\n'.join(lines)+'\n'
    # Branches grow only when actual rebased instruction lengths require it.
    for _ in range(20):
        try:p=assemble(source,{'FF_CORE':(0xa000,0x1000)});break
        except AssertionError as error:
            item,delta=error.args[0] if len(error.args)==1 and isinstance(error.args[0],tuple) and len(error.args[0])==2 else (None,None)
            if not isinstance(item,dict) or item.get('op') not in BRANCH:raise
            line=item['line'];ls=source.splitlines();original_line=ls[line-1]
            op=item['op'];opposite=dict(BCC='bcs',BCS='bcc',BEQ='bne',BNE='beq',BMI='bpl',BPL='bmi',BVC='bvs',BVS='bvc')[op]
            target=item['operand'];skip=f'FfLong{line}'
            ls[line-1]=f' {opposite} {skip}\n jmp {target}\n{skip}:';source='\n'.join(ls)+'\n'
    else:raise AssertionError('Bounded source branch expansion')
    assert len(p['images']['FF_CORE'])<0x1000
    p.update(source=source,code=code,APU_store_targets=writes)
    return p


class Memory(list):
    def __init__(self,bank,p=None):
        super().__init__([0]*65536);self.port=p is not None;self.events=[];self.reads=set();self.writes=set();self.io_reads=[]
        if p is None:list.__setitem__(self,slice(0x8000,0xc000),bank)
        else:
            code=p['images']['FF_CORE'];list.__setitem__(self,slice(0xa000,0xa000+len(code)),code)
            list.__setitem__(self,slice(0xb091,0xb099),bank[0x3091:0x3099])
            list.__setitem__(self,slice(0xb2f3,DATA_STOP),bank[0x32f3:DATA_STOP-0x8000])
            list.__setitem__(self,slice(0xc000,0xc000+SCORE_STOP-0x8000),bank[:SCORE_STOP-0x8000])
    def __getitem__(self,at):
        if isinstance(at,int):
            self.reads.add(at)
            if at<0x100:
                assert at in ((3,4) if self.port else STATE_KEYS),('Unowned zero-page read',hex(at))
            if 0x2000<=at<0x6000:
                self.io_reads.append(at)
                assert not self.port,('Port IO read',hex(at),hex(self.current_pc),[(hex(q),list.__getitem__(self,private(q))) for q in (0x10,0x11,0x18,0x19)])
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if isinstance(at,int):
            value&=255;self.writes.add(at)
            if self.port:
                assert at in (3,4,0x7470,0x7471) or 0x100<=at<0x200 or 0x7400<=at<0x7465 or 0x7500<=at<0x7538,('Unowned port write',hex(at))
                if 0x7500<=at<0x7518:self.events.append((0x4000+at-0x7500,value))
            else:
                assert at in STATE_KEYS or 0x100<=at<0x200 or 0x4000<=at<=0x4017,('Original outside music state',hex(at))
                if 0x4000<=at<=0x4017:self.events.append((at,value))
        return super().__setitem__(at,value)


def call(m,pc,p=0x24,a=0,x=0,y=0):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[];minimum=c.sp;heads=set()
    for _ in range(50000):
        if c.pc==0x7f00:break
        assert m[c.pc]!=0 and MPU.disassemble[m[c.pc]][0]!='???',('Source opcode',hex(c.pc))
        if m[c.pc]==0xb1:
            # Original pointer readers have only score/table or null-envelope
            # dependencies. Null envelopes index the isolated virtual00..1F.
            zp=m[c.pc+1];pointer=m[zp]|m[(zp+1)&255]<<8;at=(pointer+c.y)&65535
            valid=(0xc000<=at<0xc000+SCORE_STOP-0x8000 or 0x7444<=at<0x7464) if m.port else (0x8000<=at<SCORE_STOP or pointer==0 and c.y<32)
            assert valid or 0xb2f3<=at<DATA_STOP,('Reader domain',hex(c.pc),hex(pointer),c.y)
        minimum=min(minimum,c.sp);heads.add(c.pc);m.current_pc=c.pc;c.step()
    else:raise AssertionError(('Music call bound',hex(c.pc)))
    assert c.sp==0xff and not m.io_reads,('Return/IO',hex(pc),hex(c.sp),m.io_reads[:16])
    return c,minimum,heads


def projected(m,port):
    return bytes(list.__getitem__(m,private(a) if port else a) for a in STATE_KEYS)


def paired(bank,p,request,calls):
    pair=[Memory(bank),Memory(bank,p)];pair[0][0x4b]=request;pair[1][private(0x4b)]=request
    pair[1][3],pair[1][4]=0xa7,0x59
    costs=[[],[]];stores=0;heads=[set(),set()];minimum=255;digest=sha256();seen={};repeat=None;peak_stores=duplicates=0
    for frame in range(calls):
        rows=[]
        for i,m in enumerate(pair):
            c,low,executed=call(m,START if i==0 else p['symbols']['FfPB000'])
            rows.append(c);costs[i].append(c.processorCycles);heads[i].update(executed);minimum=min(minimum,low)
        a,z=rows
        assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp),('Original AXYP/SP',hex(request),frame,(a.a,a.x,a.y,a.p),(z.a,z.x,z.y,z.p))
        assert projected(pair[0],False)==projected(pair[1],True),('Original numeric RAM',hex(request),frame)
        assert pair[0].events==pair[1].events,('Ordered source APU',hex(request),frame,pair[0].events,pair[1].events)
        assert (pair[1][3],pair[1][4])==(0xa7,0x59),'Native R0/R1 restored'
        assert not any(a==0x4015 and v&16 for a,v in pair[0].events)
        for address,value in pair[0].events:digest.update(bytes((address-0x4000,value)))
        stores+=len(pair[0].events)
        peak_stores=max(peak_stores,len(pair[0].events));duplicates+=len({a for a,v in pair[0].events})<len(pair[0].events)
        key=bytes(list.__getitem__(pair[0],slice(0,0x800)))+bytes(list.__getitem__(pair[0],slice(0x4000,0x4018)))
        if repeat is None and key in seen:repeat=dict(first=seen[key],period=frame-seen[key],full_RAM_stack_APU_repeat_observed=True)
        seen.setdefault(key,frame)
    return dict(passed=True,request=request,calls=calls,ordered_APU_stores=stores,trace_SHA256=digest.hexdigest(),
                source_mean_cycles=sum(costs[0])/calls,source_peak_cycles=max(costs[0]),
                port_mean_cycles=sum(costs[1])/calls,port_peak_cycles=max(costs[1]),minimum_SP=minimum,
                physical_AXY_CZIDVN_SP_and_all100_source_state_bytes_exact=True,borrowed_ZP03_04_restored=True,
                peak_APU_stores_per_tick=peak_stores,ticks_with_duplicate_APU_targets=duplicates,
                source_executed_heads=len(heads[0]),port_executed_heads=len(heads[1]),
                original_RAM_reads=ranges({a for a in pair[0].reads if a<0x100}),
                original_RAM_writes=ranges({a for a in pair[0].writes if a<0x100}),
                original_ROM_reads=ranges({a for a in pair[0].reads if a>=0x8000}),
                bounded_full_state_repeat=repeat,repeat_not_used_to_truncate_driver=True)


def lifecycle(bank,p):
    original_m,port=Memory(bank),Memory(bank,p)
    port[3],port[4]=0xa7,0x59
    # Dirty poisoned prior ownership is cleared by the actual Cold entry.
    for at in range(0x7400,0x7465):port[at]=0xa5
    for at in list(range(0x7500,0x7518))+list(range(0x7520,0x7538)):port[at]=0x5a
    call(port,p['symbols']['FfCold'],a=ROLES['normal'])
    original_m[0x4b]=ROLES['normal']
    assert projected(original_m,False)==projected(port,True)
    assert not any(port[0x7500:0x7518]+port[0x7520:0x7538])
    port[0x7471]=1
    checks=stores=0;trace=sha256();peak=0
    def tick(source=True,entry='FfTick',flags=0x24):
        nonlocal checks,stores,peak
        if source:call(original_m,START,p=flags)
        z,_,_=call(port,p['symbols'][entry],p=flags);peak=max(peak,z.processorCycles)
        assert projected(original_m,False)==projected(port,True),('Lifecycle numeric RAM',checks,entry)
        assert original_m.events==port.events,('Lifecycle ordered APU',checks,entry)
        assert(port[3],port[4])==(0xa7,0x59)
        for address,value in port.events:trace.update(bytes((address-0x4000,value)))
        stores+=len(port.events);checks+=1
    for first in sorted(set(ROLES.values())):
        for second in sorted(set(ROLES.values())):
            for request in (first,second):
                original_m[0x4b]=request;call(port,p['symbols']['FfRequest'],a=request)
                for frame in range(8):tick(flags=(frame*31)&255)
            # Pause prevents all music state, dirty-buffer, and APU changes.
            port[0x7470]=1;before=bytes(port[0x7400:0x7465]+port[0x7500:0x7538])
            for _ in range(3):
                original_m.events=[];tick(source=False)
                assert before==bytes(port[0x7400:0x7465]+port[0x7500:0x7538])
            port[0x7470]=0;tick()
    # Exact source $80 silencing then $81 no-output semantics; release stays inert.
    original_m[0x4b]=0x80;tick(entry='FfRelease');assert port[0x7471]==0
    original_m.events=[];before=projected(port,True)
    for _ in range(64):
        tick(source=False);assert projected(port,True)==before and not port.events
    port[0x7471]=1;tick()
    for frame in range(64):tick(flags=frame*4)
    return dict(passed=True,ordered_role_pairs=len(set(ROLES.values()))**2,checks=checks,
                ordered_APU_stores=stores,trace_SHA256=trace.hexdigest(),peak_adapter_cycles=peak,
                poisoned_cold_state_and_buffers_cleared=True,pause_frozen=True,
                source_80_81_stop_exact=True,released_owner_inert=True,
                note='Standalone fixture ABI only; host queues, mixer and owner adapter not mounted or qualified.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--calls',type=int,default=1024);ap.add_argument('--requests',type=lambda x:int(x,0),nargs='+')
    args=ap.parse_args();assert 1<=args.calls<=4096
    assert args.output.resolve().is_relative_to((ROOT/'build/ff-original-music-1211').resolve())
    raw,bank=original();p=program(bank);code=p['images']['FF_CORE']
    requests=args.requests or sorted(set(ROLES.values()));assert set(requests)<=set(range(0x41,0x59))
    result=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,host_integration_qualified=False,
                identities=IDENTITIES,original_ROM_SHA256=H(raw),original_source_bank=13,
                original_driver_span=[START,STOP],original_score_span=[0x8000,SCORE_STOP],original_table_span=[0xb2f3,DATA_STOP],
                role_plan=ROLES,role_plan_status='New explicit crossover adaptation, not an inherited prototype/NSF playlist.',
                guide='https://github.com/Entroper/FF1Disassembly/blob/master/Final%20Fantasy%20Disassembly/bank_0D.asm',
                original_virtual_score_pointers_preserved=True,original_D0_D7_loops_and_FF_termination_retained=True,
                fixture_layout=dict(code=[0xa000,0xa000+len(code)],primer=[0xb091,0xb099],tables=[0xb2f3,DATA_STOP],
                                    score=[0xc000,0xc000+SCORE_STOP-0x8000],source_state=[0x7400,0x7464],reader_temporary=0x7464,
                                    buffered_APU=[0x7500,0x7518],dirty=[0x7520,0x7538],borrowed_ZP=[3,4],pause_owner_controls=[0x7470,0x7472]),
                budget=dict(original_code=STOP-START,score=SCORE_STOP-0x8000,tables=DATA_STOP-0xb2f3,
                            port_code=len(code),primer_data=8,total_port_bytes=len(code)+8+DATA_STOP-0xb2f3+SCORE_STOP-0x8000,
                            private_source_state=100,read_temporary=1,APU_and_dirty=48,fixture_pause_owner=2,total_fixture_RAM=151,
                            no_DMC=True,no_PRG_RAM_grant=True),
                static_original_instruction_heads=len(p['code']),all_original_code_or_primer_bytes_classified=True,
                source_stack_return_addresses_only=True,source_all_zero_page_reads_and_writes_owned=True,
                APU_store_targets=p['APU_store_targets'],assembly=p['source'],symbols=p['symbols'],
                source_instruction_map=[dict(PC=at,bytes=bank[at-0x8000:at-0x8000+q['bytes']].hex(),
                    port_PC=p['symbols'][f'FfP{at:04X}']) for at,q in sorted(p['code'].items())],
                source_data_SHA256=dict(score=H(bank[:SCORE_STOP-0x8000]),primer=H(bank[0x3091:0x3099]),tables=H(bank[0x32f3:DATA_STOP-0x8000])),
                null_envelope_dependency='Source may read virtual $0000 before the first envelope command. All virtual $00..1F bytes have private storage; no caller RAM is substituted.',
                port_code=dict(bytes=len(code),SHA256=H(code),data=code.hex()),stages={},
                bindings={q.resolve().as_posix():H(q.read_bytes()) for q in (Path(__file__),SOURCE,ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py',ROOT/'tools/audit/verify_native_relocation.py')})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for request in requests:
        row=paired(bank,p,request,args.calls);result['stages'][str(request)]=row
        args.output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
        print('FF_ORIGINAL_MUSIC '+json.dumps({k:row[k] for k in ('passed','request','calls','ordered_APU_stores','port_mean_cycles','port_peak_cycles')},separators=(',',':')),flush=True)
    result['lifecycle']=lifecycle(bank,p)
    result['bindings_unchanged_at_end']=all(H(Path(q).read_bytes())==digest for q,digest in result['bindings'].items())
    assert result['bindings_unchanged_at_end']
    result['passed']=set(result['stages'])>=set(map(str,set(ROLES.values()))) and result['lifecycle']['passed']
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print('FF_ORIGINAL_COMPONENT '+json.dumps(dict(passed=result['passed'],budget=result['budget'],
          SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size),separators=(',',':')),flush=True)


if __name__=='__main__':main()
