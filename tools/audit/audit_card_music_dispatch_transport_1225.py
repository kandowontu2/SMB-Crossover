"""Batch Mario Task11/12 Y and JumpEngine transport provenance.

Frozen first-delta and predecessor sources stay literal. No global scratch
mask, CPU repair, otheractor/title route, native run or ROM output.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import observe_card_music_bpl_mario_1225 as Prior

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_dispatch_transport_1225'
PRIOR_SHA='1e1a195d6a3d843c67d698d6e604c561823a0baeaf8509c8b0e8b59c2fa402d8'
H=lambda b:sha256(b).hexdigest()
T,Route,Y=Prior.T,Prior.Route,Prior.Y


class PointerOrigin:
    """One typed target-low origin, including all register/live-stack copies."""
    def __init__(self,runner):
        self.r=runner;self.active=False;self.started=False;self.a=self.x=self.y=self.nz=False
        self.mem={};self.events=[];self.dispatches=[];self.authorized_jump=False;self.dead=None;self.consumer=None
        self.current=None;self.carry_origin=False
    def ea(self,c,mode):
        m=c.memory;pc=c.pc
        b=lambda i:m[i&65535]
        if mode in('zpg','zpx','zpy'):
            v=b(pc+1);return(v+(c.x if mode=='zpx'else c.y if mode=='zpy'else 0))&255
        if mode in('abs','abx','aby','ind'):
            v=b(pc+1)+256*b(pc+2);return(v+(c.x if mode=='abx'else c.y if mode=='aby'else 0))&65535
        if mode in('inx','iny'):
            z=(b(pc+1)+(c.x if mode=='inx'else 0))&255
            return(b(z)+256*b((z+1)&255)+(c.y if mode=='iny'else 0))&65535
        return None
    def log(self,kind,**kw):
        self.events.append(dict(kind=kind,phase=self.r.phase,point=Y.point(self.r.c),registers=Y.regs(self.r.c),**kw))
    def fail(self,kind,**kw):
        self.consumer=dict(kind=kind,phase=self.r.phase,point=Y.point(self.r.c),registers=Y.regs(self.r.c),**kw)
        raise Prior.Stop(dict(kind='Typed pointer semantic consumer',label=self.r.label,consumer=self.consumer))
    def before(self,c):
        m=c.memory;bank,pc=Y.point(c);op=m[pc];mn,mode=c.disassemble[op];address=self.ea(c,mode);sp=c.sp
        if(bank,pc)==(126,0x8a14)and(m[7]+256*m[8])==0xb223 and c.y in(23,25):
            table=0xb223+c.y;target=m[table]+256*m[table+1]
            row=dict(phase=self.r.phase,table_PC=f'{table:04X}',read_site='126:8A12 LDA($07),Y',
                write_site='126:8A14 STA$09',map_A=m.rawtags[1],Y=c.y,A=c.a,P=c.p,
                target=f'{target:04X}',scratch_before={f'{i:02X}':m[i]for i in range(7,11)})
            self.dispatches.append(row)
            assert m.rawtags[1]==0x83 and c.a==target&255
            if c.y==25:
                assert self.r.phase=='Main-Task12'and not self.started
                expected=0xb63b if self.r.label=='baseline'else 0xb63c
                assert target==expected and table==0xb23c
                self.started=self.active=True;self.a=self.nz=True
                self.log('origin_from_typed_table',source_table='3:B23C',target=f'{target:04X}',field='R6low/$0009')
        self.current=dict(mn=mn,mode=mode,address=address,sp=sp,op=op,pc=(bank,pc),A_origin=self.a)
        if not self.active:return
        if mn=='STA'and address==9 and not self.a:
            base=m[7]+256*m[8];source=base+c.y;target=m[source]+256*m[source+1]
            assert(bank,pc)==(126,0x8a14)and self.r.phase=='Main-Setup-prefix'
            assert base==0x879d and source==0x87a0 and target==0x8738 and c.a==0x38
            self.current['kill_role']=dict(return_table_base=f'{base:04X}',source_word=f'{source:04X}',
                source_physical_PRG=126,source_bytes=bytes((m[source],m[source+1])).hex(),
                native_OperMode=m[0x771],Y=c.y,next_target=f'{target:04X}',
                relation='Current initializedmode1 major dispatcher replaces the old screen-subtask target')
        if mode in('aby','iny')and self.y or mode in('abx','zpx','inx')and self.x:self.fail('origin controls an indexed address',mnemonic=mn)
        if mn=='JMP'and mode=='ind'and(self.mem.get(address,False)or self.mem.get((address+1)&65535,False)):
            target=m[address]+256*m[(address+1)&65535]
            expected=0xb63b if self.r.label=='baseline'else 0xb63c
            if(bank,pc)==(126,0x8a1b)and self.r.phase=='Main-Task12'and address==9 and target==expected and not self.authorized_jump:
                self.authorized_jump=True;self.log('single_owned_dispatch_use',pointer_address='0009',target=f'{target:04X}',P=c.p)
            else:self.fail('origin controls an unapproved indirect target',target=f'{target:04X}')
        if mode in('inx','iny'):
            z=(m[c.pc+1]+(c.x if mode=='inx'else 0))&255
            if self.mem.get(z,False)or self.mem.get((z+1)&255,False):self.fail('origin controls an indirect data pointer',pointer=z)
        if self.y and mn in('STY','CPY','INY','DEY'):self.fail('pointer copy inY used semantically',mnemonic=mn)
        if self.x and mn in('STX','CPX','INX','DEX','TXS'):self.fail('pointer copy inX used semantically',mnemonic=mn)
        if self.nz and mn in('BEQ','BNE','BMI','BPL'):self.fail('pointer-derived NZ controls a branch',mnemonic=mn)
        if self.a and(mn in('ADC','SBC','AND','ORA','EOR','CMP','BIT')or mn in('ASL','LSR','ROL','ROR')and mode=='acc'):
            self.fail('pointer copy inA used semantically',mnemonic=mn)
        if self.a and mn=='STA'and address!=9 and not 0x100<=address<0x200:
            self.fail('pointer copied into unowned retained memory',address=f'{address:04X}')
        if address is not None and self.mem.get(address,False)and mn not in('LDA','LDX','LDY','STA','STX','STY','JMP'):
            self.fail('pointer-memory operand used semantically',mnemonic=mn,address=f'{address:04X}')
    def after(self,c):
        if not self.active:return
        z=self.current;mn,mode,address,sp=z['mn'],z['mode'],z['address'],z['sp']
        if mn=='PHA':self.mem[0x100+sp]=self.a
        elif mn=='PHP':self.mem[0x100+sp]=self.nz or self.carry_origin
        elif mn=='PLA':self.a=self.mem.get(0x100+((sp+1)&255),False);self.nz=self.a
        elif mn=='PLP':self.nz=self.mem.get(0x100+((sp+1)&255),False);self.carry_origin=self.nz
        elif mn=='JSR':self.mem[0x100+sp]=False;self.mem[0x100+((sp-1)&255)]=False
        elif mn=='RTI':self.nz=self.mem.get(0x100+((sp+1)&255),False);self.carry_origin=self.nz
        elif mn=='STA':
            self.mem[address]=self.a
            if address==9:self.log('target_low_write_or_restore',source_PC=z['pc'],value=c.memory[9],origin_retained=self.a)
        elif mn=='STX':self.mem[address]=self.x
        elif mn=='STY':self.mem[address]=self.y
        elif mn=='LDA':self.a=self.mem.get(address,False);self.nz=self.a
        elif mn=='LDX':self.x=self.mem.get(address,False);self.nz=self.x
        elif mn=='LDY':self.y=self.mem.get(address,False);self.nz=self.y
        elif mn=='TYA':self.a=self.y;self.nz=self.a
        elif mn=='TAY':self.y=self.a;self.nz=self.y
        elif mn=='TXA':self.a=self.x;self.nz=self.a
        elif mn=='TAX':self.x=self.a;self.nz=self.x
        elif mn=='TSX':self.x=False;self.nz=False
        elif mn in('CMP','CPX','CPY','ADC','SBC','AND','ORA','EOR','BIT','INC','DEC','ASL','LSR','ROL','ROR','INX','DEX','INY','DEY'):
            self.nz=False
            if mn in('CMP','CPX','CPY','ADC','SBC','ASL','LSR','ROL','ROR'):self.carry_origin=False
        elif mn in('CLC','SEC'):self.carry_origin=False
        live=any(v for a,v in self.mem.items()if(a<0x100 or a>=0x200 or a>0x100+c.sp))
        if not(self.a or self.x or self.y or self.nz or self.carry_origin or live):
            self.dead=dict(phase=self.r.phase,after_point=Y.point(c),source_PC=z['pc'],mnemonic=mn,
                opcode=f"{z['op']:02X}",registers=Y.regs(c),no_retained_register_flag_or_live_stack_copy=True)
            self.dead['new_pointer_role']=z['kill_role']
            self.active=False
    def bus_read(self,address):
        if not self.active or not isinstance(address,int)or not self.mem.get(address,False):return
        self.log('origin_read',address=f'{address:04X}',instruction_head=self.r.head)
    def hardware_write(self,address):
        if self.active and isinstance(address,int)and 0x100<=address<0x200:
            assert not self.nz and not self.carry_origin
            self.mem[address]=False


class Runner(Prior.Runner):
    def __init__(self,m,label):super().__init__(m,label);self.ptr=PointerOrigin(self)
    def step(self):
        self.ptr.before(self.c);super().step();self.ptr.after(self.c)


def evaluate(raw,candidate):
    old,route,phases=Route.capture(raw,'MARIO');new,nroute,nphases=Route.capture(candidate,'MARIO')
    assert route==nroute and phases==nphases and not any(Route.differences(Route.snapshot(old),Route.snapshot(new)).values())
    runners=[Runner(old,'baseline'),Runner(new,'candidate')];get,put=T.AuditBus.__getitem__,T.AuditBus.__setitem__
    def read(m,i):
        value=get(m,i)
        for r in runners:
            r.cov.access(m,i,'read')
            if m is r.m and r.in_step:r.ptr.bus_read(i)
        return value
    def write(m,i,v):
        for r in runners:
            r.cov.access(m,i,'write');before=len(r.cov.maps);r.cov.mapping(m,i,v)
            if len(r.cov.maps)>before:r.cov.maps[-1]['instruction_head']=r.head
            if m is r.m:
                r.write(i,v)
                if r.in_step and r.head and r.head['kind']=='hardware-NMI':r.ptr.hardware_write(i)
        return put(m,i,v)
    rows=[];stop=None
    def record(pair):
        a,b=pair;d=Route.differences(a['snapshot'],b['snapshot']);native=[];unexpected=[]
        for item in d['native']:
            address=int(item['address'],16);owners=[x['last_writer'].get(address)for x in pair]
            relation='typedJumpEngine relation under first-use proof'if address in range(7,11)else'raw audio/native delta'
            native.append(dict(**item,relation=relation,last_writers=owners))
            expected=address in range(7,11)or address in(0x101,0x7ff4,0x7ff5,0x7ff6)or 0x17b<=address<=0x100+min(a['registers'][4],b['registers'][4])or any(x and x['owner']=='audio'for x in owners)
            if not expected:unexpected.append(native[-1])
        rows.append(dict(phase=a['phase'],raw_native_deltas=native,WRAM_deltas=d['WRAM'],VRAM_deltas=d['VRAM'],other_deltas=d['other'],
            records=[{k:v for k,v in x.items()if k not in('snapshot','last_writer')}for x in pair],
            complete_state_hashes=[Route.digest(x['snapshot'])for x in pair]))
        if unexpected or d['WRAM']or d['VRAM']or d['other']:raise Prior.Stop(dict(kind='Unexpected nonaudio state section',phase=a['phase'],native=unexpected,WRAM=d['WRAM'],VRAM=d['VRAM'],other=d['other']))
        if a['phase'].startswith('Main-')and any(a['registers'][i]!=b['registers'][i]for i in(0,1,3,4,5)):
            raise Prior.Stop(dict(kind='Unexpected nonY register difference',phase=a['phase'],registers=[a['registers'],b['registers']]))
    try:
        with patch.object(T.AuditBus,'__getitem__',read),patch.object(T.AuditBus,'__setitem__',write):
            for task in('Task10','Task11','Task12'):
                record([r.nmi(task)for r in runners]);pair=[r.main(task)for r in runners]
                assert pair[0]['before']==pair[1]['before']and pair[0]['after']==pair[1]['after'];record(pair)
                for r in runners:r.idle(task)
            # Keep the original/candidate CPUs. This is the ordinary nextNMI,
            # then only the prefix required to retire ALL tracked copies.
            record([r.nmi('Setup')for r in runners])
            prefix=[]
            for r in runners:
                r.begin('Main-Setup-prefix')
                r.until(lambda:r.ptr.dead is not None)
                assert len(r.y_proofs)==2 and not r.p.active and not r.ptr.consumer
                prefix.append(r.record(Y.regs(r.c)))
            record(prefix)
    except Prior.Stop as s:stop=s.args[0]
    result=[]
    for r in runners:
        assert not r.cov.violations
        result.append(dict(label=r.label,completed_Main=r.count,final_registers=Y.regs(r.c),final_state=Route.Exit.state(r.m),
            Y_proofs=r.y_proofs,pointer_origin=dict(started=r.ptr.started,dispatches=r.ptr.dispatches,events=r.ptr.events,
                authorized_own_dispatch_use=r.ptr.authorized_jump,first_unapproved_consumer=r.ptr.consumer,
                complete_overwrite=r.ptr.dead),audio_calls=r.audio_calls,queue_writes=r.queue_events,
            coverage=dict(initial_PRG_tags=r.initial_tags,initial_6000_WRAM_bank=0,mapper_writes=r.cov.maps,
                high_WRAM_maps=0,high_WRAM_CPU_reads_writes=0,
                counts=[dict(phase=p,kind=k,physical_WRAM=b,count=n)for(p,k,b),n in sorted(r.cov.accesses.items())])))
    relation=None;audio_shift=None
    if stop is None:
        assert all(r.ptr.dead and not r.ptr.consumer and r.count==3 for r in runners)
        # Only the typed lowtarget changes. Return-table base and targethigh
        # remain literal on both paths; their retained values are not masked.
        row=next(x for x in rows if x['phase']=='Main-Task12')
        scratch=[x for x in row['raw_native_deltas']if int(x['address'],16)in range(7,11)]
        assert[(x['address'],x['before'],x['after'])for x in scratch]==[('0009',0x3b,0x3c)]
        relation=dict(changed_JumpEngine_fields=scratch,
            contract='Initialized ordinaryMario Task11/12 native table dispatch only. R6low/$0009 equals the current image ownTask12 targetlow3B/3C; its one JMP($0009) selects the corresponding authored entry. After that use it is unread until126:8A14 overwrites it from the next major mode1 table word126:87A0=3887. No register/flag/live-stack copy remains. Ydifferences at bothreturns are transported until8301LDY7. No global scratch/Y mask or repair.',
            limits='Otheractors, title/WriteTopScore fulltail ABI, lag/catchup/arbitraryISR cuts and physicaltiming remain open. Audio-owned shift deltas stay raw and are not asserted equal.')
        byphase={x['phase']:x for x in rows}
        # The predecessor's raw field also includes4016 controller strobes.
        # Keep it literal, and explicitly exclude them from audio comparisons.
        values=lambda xs:[(x['address'],x['value'])for x in xs if x['address']!='4016']
        baseline=values(byphase['NMI-before-Setup']['records'][0]['APU_writes'])
        moved=values(byphase['NMI-before-Task12']['records'][1]['APU_writes'])
        audio_shift=dict(candidate_phase='NMI-before-Task12',baseline_phase='NMI-before-Setup',
            ordered_audio_onset_exact=baseline==moved,audio_write_count=len(baseline),
            baseline_values=baseline,candidate_values=moved,excluded_controller_strobe='4016',
            AudioUpdate_calls_per_NMI=1,observed_NMIs_per_image=4,
            limit='Only this completely observed onset packet is paired. CandidateSetup audio tail has no baseline-nextNMI oracle in this limited run; no whole-song/timing qualification.')
    return dict(passed=stop is None,first_unexpected=stop,rows=rows,runners=result,narrow_relational_contract=relation,
        derived_audio_shift=audio_shift,
        same_CPU_and_stack=True,native_fields_repaired=False,registers_repaired=False,
        scope='Mario only, frozen451bc7 plan. Three completeTask10/11/12 Mains and ordinary nextNMI, then Setup prefix until all trackeddispatch/Y origins retire. No stage gameplayMain or otheractor/title execution.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert H(Path(Prior.__file__).read_bytes())==PRIOR_SHA
    assert H(Path(Y.__file__).read_bytes())==Prior.EXPECTED_Y_SHA
    assert H(Path(Route.Plan.__file__).read_bytes())==Route.PLAN_SHA
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Route.Plan.PIN
    candidate=Route.Plan.apply(raw,Route.Plan.local_records(raw));assert H(candidate)==Route.CANDIDATE
    q=dict(input_SHA256=Route.Plan.PIN,candidate_SHA256=Route.CANDIDATE,source_SHA256=H(Path(__file__).read_bytes()),
        first_delta_source_SHA256=PRIOR_SHA,first_delta_key='AEC2_card_music_BPL_Mario_setup_1225',
        source_only=True,ROM_files=0,Mesen=False,new_allocation=False)
    q['proof']=evaluate(raw,candidate);q['passed']=q['proof']['passed']
    off=lambda bank,pc:16+bank*8192+(pc&8191)
    bindings=[]
    for bank,pc,n,role in((126,0x8a09,21,'Complete native JumpEngine'),
            (3,0xb224,30,'All15 screen task pointer words'),(126,0x8798,14,'Major native mode dispatcher and4 pointer words'),
            (126,0x8738,6,'Mode1 target loads actualOperMode_Task and dispatches')):
        b=raw[off(bank,pc):off(bank,pc)+n];bindings.append(dict(physical_PRG=bank,PC=f'{pc:04X}',bytes=n,hex=b.hex(),SHA256=H(b),role=role))
    assert raw[off(126,0x87a0):off(126,0x87a0)+2]==bytes.fromhex('3887')
    assert raw[off(126,0x8738):off(126,0x8738)+6]==bytes.fromhex('ad730720098a')
    q['exact_dispatch_bindings']=bindings
    with patch.object(Route.Plan,'KEY',KEY):Route.Plan.save(a.output/'receipt.json',q)
    assert H(rom.read_bytes())==Route.Plan.PIN
    print('MARIO_DISPATCH_TRANSPORT',q['passed'],q['proof']['first_unexpected'],flush=True)


if __name__=='__main__':main()
