"""Fresh TMNT1 original-driver source component; no ROM/host lease.

The retained held port is an address/provenance guide only. Actual bytes,
CFG, source state, ordered APU writes and DMC descriptors come from the
authenticated NSF. No complete-RAM recurrence or replay truncation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

H=lambda b:sha256(b).hexdigest()
PLAN=ROOT/'reference/new-roster-audio/playlist-plan.json'
EXPECTED='f220e8d069e321f392526d41e46f5d0f72966d5a22e56d2b269607c678bd58d9'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
TABLES={0x86e0:(0x8fb0,4),0x8f34:(0x8fb8,6),0x894e:(0x8fc4,4),0x8d8f:(0x8d92,7)}
STATE=tuple(range(0xe0,0xee))+tuple(range(0x100,0x1ae))


def original():
    spec=json.loads(PLAN.read_bytes())['tmnt'];path=ROOT/spec['source'];raw=path.read_bytes()
    assert H(raw)==EXPECTED==spec['source_sha256'] and len(raw)==16792
    assert struct.unpack_from('<HHH',raw,8)==(0x8000,0xc000,0x8644)
    assert raw[123]==0 and not any(raw[112:120])
    return path,raw,raw[128:],spec


def ranges(values):
    rows=[]
    for at in sorted(values):
        if rows and rows[-1][1]==at:rows[-1][1]+=1
        else:rows.append([at,at+1])
    return rows


def cfg(data):
    byte=lambda at:data[at-0x8000]
    word=lambda at:byte(at)|byte(at+1)<<8
    assert word(0x9014)==0x918b
    assert data[0x10b6:0x10b9]==bytes.fromhex('ad1490') and data[0x10bb:0x10be]==bytes.fromhex('ad1590')
    commands={site:[word(base+2*i)for i in range(count)]for site,(base,count)in TABLES.items()}
    assert all(0x8612<=at<0x918e for row in commands.values()for at in row)
    todo=[0xc000,0x8644,0x918b,*[at for row in commands.values()for at in row]];code={};indirect=[];parent={}
    while todo:
        at=todo.pop()
        if at in code:continue
        assert 0x8000<=at<0xc000 or 0xc000<=at<0xc018,('Code domain',hex(at),hex(parent.get(at,0)))
        name,mode=MPU.disassemble[byte(at)];assert name not in('BRK','???'),('CFG opcode',hex(at),byte(at))
        n=SIZES[mode];value=byte(at+1)if n==2 else word(at+1)if n==3 else None
        if mode=='rel':value=at+2+(value if value<128 else value-256)
        code[at]=dict(name=name,mode=mode,value=value,bytes=n,raw=data[at-0x8000:at-0x8000+n])
        if name in BRANCH:todo.extend((value,at+n));parent[value]=at;parent[at+n]=at
        elif name in('JSR','JMP'):
            if mode=='abs':todo.append(value);parent[value]=at
            else:assert mode=='ind';indirect.append((at,value))
            if name=='JSR':todo.append(at+n);parent[at+n]=at
        elif name not in('RTS','RTI'):todo.append(at+n);parent[at+n]=at
    assert len({a for pc,q in code.items()for a in range(pc,pc+q['bytes'])})==sum(q['bytes']for q in code.values())
    return code,commands,indirect


def private(at):
    if 0xe0<=at<0xee:return 0x7400+at-0xe0
    if 0x100<=at<0x1ae:return 0x740e+at-0x100
    raise AssertionError(('Unclassified source RAM',hex(at)))


def build(data):
    code,tables,indirect=cfg(data)
    assert set(at for at,zp in indirect)==set(TABLES)and all(zp==0xe2 for at,zp in indirect)
    assert not {q['name']for q in code.values()}&{'TSX','TXS','RTI'}
    assert all(q['mode']=='iny'and q['name']in('LDA','CMP')for q in code.values()if q['mode']in('inx','iny'))
    pointers=sorted({q['value']for q in code.values()if q['mode']=='iny'});writes=[];mapper=[]
    lines=['.setcpu "6502"','.segment "TN_CORE"']
    for pc,q in sorted(code.items()):
        name,mode,value=q['name'],q['mode'],q['value'];lines.append(f'TnP{pc:04X}:')
        if name in('JMP','JSR')or mode=='rel':
            text=f'jmp TnResolve{pc:04X}'if mode=='ind'else name.lower()+f' TnP{value:04X}'
        elif name in('STA','STX','STY')and mode in('abs','abx','aby')and 0x4000<=value<=0x4017:
            writes.append((pc,name,value,mode));text=f'jsr TnWrite{pc:04X}'
        elif name in('STA','STX','STY')and mode=='abs'and value>=0x8000:
            mapper.append((pc,name,value));text=f'jsr TnMapper{pc:04X}'
        elif mode in('imp','acc'):text=name.lower()+(' a'if mode=='acc'else'')
        elif mode=='imm':text=name.lower()+f' #${value:02x}'
        elif mode=='iny':text=f'jsr TnRead{value:02X}'if name=='LDA'else f'jsr TnIndirect{pc:04X}'
        else:
            assert mode in('zpg','zpx','zpy','abs','abx','aby'),q
            if value<0x2000:value=private(value)
            else:assert 0x8000<=value<0xc118,('Unclassified operand',hex(pc),q)
            suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else''
            text=name.lower()+f' ${value:04x}'+suffix
        lines.append(' '+text+f' ; source{pc:04X}')
    for zp in pointers:
        lines.extend([f'TnRead{zp:02X}:',' php',f' lda ${private(zp):04x}',' sta $03',
            f' lda ${private(zp+1):04x}',' sta $04',' lda ($03),y',' sta $74bc',' plp',' lda $74bc',' rts'])
    for pc,q in code.items():
        if q['mode']=='iny'and q['name']=='CMP':
            lines.extend([f'TnIndirect{pc:04X}:',' php',' pha',f' jsr TnRead{q["value"]:02X}',
                ' sta $74bf',' pla',' plp',' cmp $74bf',' rts'])
    for pc,name,at,mode in writes:
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        lines.extend([f'TnWrite{pc:04X}:',f' {name.lower()} ${0x7500+at-0x4000:04x}{suffix}',
            ' php',' pha',' lda #1',f' sta ${0x7520+at-0x4000:04x}{suffix}',' pla',' plp',' rts'])
    for pc,name,at in mapper:lines.extend([f'TnMapper{pc:04X}:',f' {name.lower()} $7550',' rts'])
    for site,values in tables.items():
        targets=sorted(set(values))
        lines.extend([f'TnResolve{site:04X}:',' php',' pha',' txa',' pha',' ldx #0',f'TnFind{site:04X}:',
            ' lda $7402',f' cmp TnOldLo{site:04X},x',f' bne TnNext{site:04X}',
            ' lda $7403',f' cmp TnOldHi{site:04X},x',f' beq TnFound{site:04X}',
            f'TnNext{site:04X}:',' inx',f' cpx #{len(targets)}',f' bne TnFind{site:04X}',' brk',
            f'TnFound{site:04X}:',f' lda TnNewLo{site:04X},x',' sta $03',f' lda TnNewHi{site:04X},x',' sta $04',
            ' pla',' tax',' pla',' plp',' jmp ($0003)',
            f'TnOldLo{site:04X}:','.byte '+','.join(f'${v&255:02x}'for v in targets),
            f'TnOldHi{site:04X}:','.byte '+','.join(f'${v>>8:02x}'for v in targets),
            f'TnNewLo{site:04X}:','.byte '+','.join(f'<TnP{v:04X}'for v in targets),
            f'TnNewHi{site:04X}:','.byte '+','.join(f'>TnP{v:04X}'for v in targets)])
    for kind,entry in [('Init',0xc000),('Play',0x8644)]:
        lines.extend([f'TnNative{kind}:',' php',' pha',' lda $03',' sta $74bd',' lda $04',' sta $74be',
            ' pla',' plp',f' jsr TnP{entry:04X}',' php',' pha',' lda $74bd',' sta $03',' lda $74be',' sta $04',' pla',' plp',' rts'])
    source='\n'.join(lines)+'\n'
    for _ in range(50):
        try:p=assemble(source,{'TN_CORE':(0xd000,8192)});break
        except AssertionError as error:
            z=error.args[0]if len(error.args)==1 else None
            if not isinstance(z,tuple)or len(z)!=2 or not isinstance(z[0],dict)or z[0].get('op')not in BRANCH:raise
            item,delta=z;op=item['op'];line=item['line'];ls=source.splitlines();skip=f'TnLong{line}'
            inverse=dict(BCC='bcs',BCS='bcc',BEQ='bne',BNE='beq',BMI='bpl',BPL='bmi',BVC='bvs',BVS='bvc')[op]
            ls[line-1]=f' {inverse} {skip}\n jmp {item["operand"]}\n{skip}:';source='\n'.join(ls)+'\n'
    else:raise AssertionError('Bounded branch expansion')
    p.update(source=source,code=code,tables=tables,indirect=indirect,pointers=pointers,writers=writes,mapper=mapper,source_payload=data)
    return p


class Memory(list):
    def __init__(self,data,p=None):
        super().__init__([0]*65536);self.port=p is not None;self.p=p;self.events=[];self.apu=[0]*24;self.descriptors=set();self.mapper=[];self.current_pc=0;self.reads=set();self.writes=set()
        list.__setitem__(self,slice(0x8000,0x8000+len(data)),data)
        if p:list.__setitem__(self,slice(0xd000,0xd000+len(p['images']['TN_CORE'])),p['images']['TN_CORE'])
    def __getitem__(self,at):
        if isinstance(at,int):
            self.reads.add(at)
            if at<0x800:assert at in((3,4)if self.port else STATE)or 0x100<=at<0x200,('RAM read',hex(self.current_pc),hex(at))
            assert not 0x2000<=at<0x6000,('Unmodeled IO read',hex(self.current_pc),hex(at))
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        assert isinstance(at,int);value&=255;self.writes.add(at)
        if self.port:
            assert at in(3,4,0x7550)or 0x100<=at<0x200 or 0x7400<=at<0x74c0 or 0x7500<=at<0x7538,('Port write',hex(self.current_pc),hex(at))
            if 0x7500<=at<0x7518:self.record(0x4000+at-0x7500,value)
            if at==0x7550:self.mapper.append((at,value))
        else:
            assert at in STATE or 0x1d0<=at<0x200 or 0x4000<=at<=0x4017 or at>=0x8000,('Original write',hex(self.current_pc),hex(at))
            if 0x4000<=at<=0x4017:self.record(at,value)
            if at>=0x8000:self.mapper.append((at,value));return
        return super().__setitem__(at,value)
    def record(self,at,value):
        self.events.append((at,value));self.apu[at-0x4000]=value
        if at==0x4015 and value&16:self.descriptors.add(tuple(self.apu[16:20]))


def call(m,entry,a=0):
    c=NesMPU(memory=m,pc=entry);c.a=a;c.x=c.y=0;c.p=0x24;c.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[];heads=set();low=0xfd
    for _ in range(100000):
        if c.pc==0x7f00:break
        m.current_pc=c.pc;op=m[c.pc];assert MPU.disassemble[op][0]not in('BRK','???'),('Opcode',hex(c.pc),op)
        if op in(0xb1,0xd1):
            z=m[c.pc+1];address=((m[z]|m[(z+1)&255]<<8)+c.y)&65535
            assert 0x8000<=address<0xc118,('Reader',hex(c.pc),hex(address))
        heads.add(c.pc);low=min(low,c.sp);c.step()
    else:raise AssertionError(('Call bound',hex(c.pc)))
    assert c.sp==0xff and not m.mapper,('Return/mapper',c.sp,m.mapper)
    if not m.port:assert low>=0xd0,'Original hardware stack stays above source page1 state'
    return c,heads,low


def projected(m):return bytes(list.__getitem__(m,private(at)if m.port else at)for at in STATE)


def dispatchers(data,p):
    cases=0
    for site,targets in p['tables'].items():
        for target in targets:
            for flags in range(64):
                physical=0x20|sum((flags>>bit&1)<<place for bit,place in enumerate((0,1,2,3,6,7)))
                memories=Memory(data),Memory(data,p);results=[]
                for port,m in enumerate(memories):
                    for at in STATE:m[private(at)if port else at]=(at*73+11)&255
                    m[private(0xe2)if port else 0xe2]=target&255;m[private(0xe3)if port else 0xe3]=target>>8
                    c=NesMPU(memory=m,pc=p['symbols'][f'TnP{site:04X}']if port else site)
                    c.a=0x35;c.x=0xa7;c.y=0x59;c.p=physical;c.sp=0xfd
                    stop=p['symbols'][f'TnP{target:04X}']if port else target
                    for _ in range(300):
                        if c.pc==stop:break
                        m.current_pc=c.pc;c.step()
                    else:raise AssertionError(('Dispatcher bound',hex(site),hex(target),hex(c.pc)))
                    assert not m.events and not m.mapper;results.append(c)
                a,b=results
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp)
                assert projected(memories[0])==projected(memories[1]);cases+=1
    return dict(passed=True,cases=cases,table_slots=sum(len(row)for row in p['tables'].values()),physical_flag_combinations=64,
        all188_state_bytes_and_AXYP_SP_exact_at_target=True,
        scope='Every typed valid table slot; reserved/corrupt score commands and arbitrary external SFX requests are outside this component API.')


def paired(data,p,song,calls):
    old,new=Memory(data),Memory(data,p);new[3],new[4]=0xa7,0x59;costs=[[],[]];heads=[set(),set()];low=0xff;events=0;digest=sha256()
    for frame in range(calls+1):
        rows=[]
        for port,m in enumerate((old,new)):
            entry=(0xc000 if frame==0 else 0x8644)if not port else p['symbols']['TnNativeInit'if frame==0 else'TnNativePlay']
            c,seen,minimum=call(m,entry,song-1 if frame==0 else 0);rows.append(c);costs[port].append(c.processorCycles);heads[port].update(seen);low=min(low,minimum)
        a,b=rows
        assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('CPU',song,frame,(a.a,a.x,a.y,a.p),(b.a,b.x,b.y,b.p))
        assert projected(old)==projected(new),('RAM',song,frame,[(hex(q),list.__getitem__(old,q),list.__getitem__(new,private(q)))for q in STATE if list.__getitem__(old,q)!=list.__getitem__(new,private(q))][:8])
        assert old.events==new.events,('Ordered APU',song,frame,old.events,new.events)
        assert old.apu==new.apu and(old[0xe0:0xee]==new[0x7400:0x740e])and(new[3],new[4])==(0xa7,0x59)
        for at,value in old.events:digest.update(bytes((at-0x4000,value)))
        events+=len(old.events)
    return dict(passed=True,song=song,init_calls=1,play_calls=calls,ordered_APU_stores=events,APU_SHA256=digest.hexdigest(),
        all188_source_state_bytes_and_physical_AXYP_SP_exact=True,borrowed_ZP03_04_restored=True,
        source_init_cycles=costs[0][0],port_init_cycles=costs[1][0],
        source_mean_play_cycles=sum(costs[0][1:])/calls,source_peak_play_cycles=max(costs[0][1:]),
        port_mean_play_cycles=sum(costs[1][1:])/calls,port_peak_play_cycles=max(costs[1][1:]),minimum_SP=low,
        source_executed_heads=len(heads[0]),port_executed_heads=len(heads[1]),DMC_descriptors=sorted(old.descriptors))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--calls',type=int,default=256);args=ap.parse_args()
    assert args.output.resolve().is_relative_to((ROOT/'build/tmnt-original-music-1211').resolve())
    assert 1<=args.calls<=1024
    path,raw,data,spec=original();p=build(data);code,commands,indirect=p['code'],p['tables'],p['indirect'];image=p['images']['TN_CORE']
    report=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,host_lease_granted=False,
        identities=['LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO'],source_API=dict(load=0x8000,init=0xc000,play=0x8644,Init_A='one-based request minus1'),
        stage='Executable original driver; no host mount',source_NSF_SHA256=H(raw),payload_bytes=len(data),payload_SHA256=H(data),full_source_payload_retained=True,
        role_plan=spec['tracks'],static_CFG_heads=len(code),static_code_bytes=sum(q['bytes']for q in code.values()),
        command_dispatch=dict(base=0x918b,cells=commands,indirect=indirect),
        budget=dict(source_payload=len(data),relocated_core=len(image),total=len(data)+len(image),source_state=188,helper_temporaries=4,APU_shadow_dirty=48,total_fixture_RAM=240),
        APIs={kind:p['symbols'][f'TnNative{kind}']for kind in('Init','Play')},
        dispatcher_proof=dispatchers(data,p),
        source_RAM_aliases=dict(virtual_ZP=[0xe0,0xee],private_ZP=[0x7400,0x740e],virtual_page1=[0x100,0x1ae],private_channels=[0x740e,0x74bc]),
        assembly=p['source'],core=dict(bytes=len(image),SHA256=H(image),data=image.hex()),songs={},
        DMC_hardware_fetch_DAC_timing_and_lifecycle_qualified=False,
        source_ROM_store_heads=p['mapper'],source_has_no_APU_or_mapper_status_reads=True,
        indirect_data_operations=[dict(PC=at,**{k:v for k,v in q.items()if k!='raw'})for at,q in code.items()if q['mode']in('iny','inx')],
        source_RAM_operands=[dict(PC=at,**{k:v for k,v in q.items()if k!='raw'})for at,q in code.items()if q['mode']in('zpg','zpx','zpy','abs','abx','aby')and q['value']<0x2000],
        source_instruction_map=[dict(source_PC=at,source_bytes=q['raw'].hex(),new_PC=p['symbols'][f'TnP{at:04X}'])for at,q in sorted(code.items())],
        bindings={str(p.resolve()):H(p.read_bytes())for p in(Path(__file__),path,PLAN,ROOT/'tools/reference/prepare_tmnt_audio_ob.py',ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py',ROOT/'tools/audit/verify_native_relocation.py')})
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,separators=(',',':'))+'\n')
    for song in sorted(set(spec['tracks'].values())):
        row=paired(data,p,song,args.calls);report['songs'][str(song)]=row
        args.output.write_text(json.dumps(report,separators=(',',':'))+'\n');print('TMNT_ORIGINAL '+json.dumps(row,separators=(',',':')),flush=True)
    descriptors=sorted({tuple(x)for row in report['songs'].values()for x in row['DMC_descriptors']});samples=[]
    for descriptor in descriptors:
        start=0xc000+descriptor[2]*64;end=start+descriptor[3]*16+1
        assert 0x8000<=start<end<=0xc118
        sample=data[start-0x8000:end-0x8000]
        samples.append(dict(descriptor=descriptor,source_half_open=[start,end],bytes=len(sample),SHA256=H(sample),data=sample.hex()))
    report['observed_DMC_source_samples']=samples
    report['DMC_scope']='Exact descriptor writes and retained sample bytes for registered256-call prefixes. No complete-future descriptor closure, DMA/fetch/DAC/status/pause/foreign-owner or mixer qualification.'
    report['bindings_unchanged_at_end']=all(H(Path(q).read_bytes())==digest for q,digest in report['bindings'].items());assert report['bindings_unchanged_at_end']
    report['passed']=len(report['songs'])==len(set(spec['tracks'].values()))
    args.output.write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('TMNT_COMPONENT '+json.dumps(dict(passed=report['passed'],budget=report['budget'],CFG=len(code),SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
