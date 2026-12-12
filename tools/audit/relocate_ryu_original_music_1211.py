"""Original Ninja Gaiden/Ryu driver relocation, source-only and unfunded.

Keeps the complete17,472B source payload and registered current role plan.
Only one compact aggregate is emitted; no ROM, mapper/RAM lease or Mesen.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from hashlib import sha256
import argparse
import json
from pathlib import Path
import struct
import traceback

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
from mike_parodius_music_probe import Bus
import relocate_darkwing_original_music_1211 as D

ROOT=D.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/ryu-original-music-1211/receipt.json'
PLAN=ROOT/'docs/reference/expanded-playlist.json'
EXPECTED='dbff6199418a16712d6b427995bc1b8b9076c5914b7a40d632959fbd12e70188'
SIZES=D.SIZE;BRANCH=D.BRANCH
ROLES=('LT_NORMAL','LT_WATER','LT_UNDER_GROUND','LT_CASTLE','LT_COIN_HEAVEN','LT_INTRO','STAR',
       'DIE','GAME_OVER','WIN','WIN_CASTLE','HURRY')
TABLES={0x81dd:dict(pointer=0xf9,table=0x81e0,count=8,index='y'),
        0x8388:dict(pointer=0xf6,table=0x838b,count=32,index='x')}
STATE=tuple(range(0xf0,0xfe))+tuple(range(0x600,0x700))
SAVED03=0x740e;SAVED04=0x740f;VALUE=0x7410
INVERSE=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')


def source():
    plan=json.loads(PLAN.read_bytes())['ryu'];path=ROOT/plan['source'];raw=path.read_bytes()
    assert H(raw)==EXPECTED==plan['sha256'] and len(raw)==17600
    assert raw[:5]==b'NESM\x1a'and raw[123]==0
    assert struct.unpack_from('<HHH',raw,8)==(0xfc00,0xbfe0,0x8000)
    assert list(raw[112:120])==[1,2,3,4,5,0,0,0]
    return path,raw,plan


def image(raw):return bytes(0xc00)+raw[128:]


def source_byte(raw,at):
    assert 0x8000<=at<=0xffff
    physical=raw[112+(at-0x8000)//4096]*4096+(at&4095)
    data=image(raw);return data[physical]if physical<len(data)else 0


def cfg(raw):
    byte=lambda at:source_byte(raw,at)
    tables={}
    for pc,row in TABLES.items():
        targets=[byte(row['table']+i*2)|byte(row['table']+i*2+1)<<8 for i in range(row['count'])]
        assert all(0x8000<=v<0x8580 for v in targets)
        tables[pc]=dict(row,targets=targets)
    todo=[0xbfe0,0x8000]+[v for row in tables.values()for v in row['targets']];code={};indirect=[]
    while todo:
        at=todo.pop()
        if at in code:continue
        op=byte(at);name,mode=MPU.disassemble[op]
        assert name not in('BRK','???'),('Original CFG opcode',hex(at),op)
        n=SIZES[mode];value=int.from_bytes(bytes(byte(at+i)for i in range(1,n)),'little')if n>1 else None
        if mode=='rel':value=at+2+(value if value<128 else value-256)
        code[at]=dict(name=name,mode=mode,value=value,bytes=n,raw=bytes(byte(at+i)for i in range(n)).hex())
        if name in BRANCH:todo.extend((value,at+n))
        elif name=='JSR':todo.extend((value,at+n))
        elif name=='JMP':
            if mode=='abs':todo.append(value)
            else:
                assert at in TABLES and value==TABLES[at]['pointer'],('Untyped indirect jump',hex(at),value)
                indirect.append((at,value))
        elif name not in('RTS','RTI'):todo.append(at+n)
    ordered=sorted(code.items())
    assert all(a+r['bytes']<=b for (a,r),(b,s)in zip(ordered,ordered[1:])), 'Overlapping code heads'
    assert set(at for at,_ in indirect)==set(TABLES)
    return code,tables


def private(at):
    if 0xf0<=at<0xfe:return 0x7400+at-0xf0
    if 0x600<=at<0x700:return at+0x7000
    raise AssertionError(('Unclassified source RAM',hex(at)))


@lru_cache(None)
def program(tags=(0x80,0x81,0x82)):
    assert len(set(tags))==3 and all(0x80<=tag<=0xff for tag in tags)
    _,raw,_=source();code,tables=cfg(raw);lines=['.setcpu "6502"','.segment "RY_CORE"'];helpers=[];apu=[];direct=[]
    assert not any(r['name']in('RTI','TSX','TXS','SEI','CLI','PHP','PLP')for r in code.values())
    for pc,r in sorted(code.items()):
        name,mode,v=r['name'],r['mode'],r['value'];lines.append(f'RyP{pc:04X}:')
        suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else''
        if mode=='rel':text=f'{name.lower()} RyP{v:04X}'
        elif name in('JMP','JSR'):
            if mode=='ind':text=f'jmp RyDispatch{pc:04X}'
            else:assert v in code;text=f'{name.lower()} RyP{v:04X}'
        elif mode in('imp','acc'):text=name.lower()+(' a'if mode=='acc'else'')
        elif mode=='imm':text=f'{name.lower()} #${v:02x}'
        elif mode=='iny':
            assert v in(0xf0,0xf4,0xf6)
            if v==0xf0:text=f'jsr RyWork{name}'
            else:assert name=='LDA';text=f'jsr RyRead{v:02X}'
        elif mode in('abs','abx','aby')and 0x4000<=v<=0x4017:
            assert name in('STA','STX','LDA')and(name!='LDA'or v==0x4015)
            label=f'RyApu{pc:04X}';text=f'jsr {label}'
            helpers += [label+':',f' {name.lower()} ${v:04x}{suffix}',' rts'];apu.append((pc,name,v,mode))
        elif mode in('abs','abx','aby')and v>=0x8000:
            assert name=='LDA'
            label=f'RyRaw{pc:04X}';text=f'jsr {label}'
            index='txa'if mode=='abx'else'tya'if mode=='aby'else'lda #0'
            helpers += [label+':',' php',' '+index,' clc',f' adc #${v&255:02x}',' sta $03',
                f' lda #${v>>8:02x}',' adc #0',' sta $04',' jsr RyReadEffective',' plp',f' lda ${VALUE:04x}',' rts']
            direct.append((pc,v,mode))
        else:
            assert mode in('zpg','abs','abx','aby'),r
            text=f'{name.lower()} ${private(v):04x}{suffix}'
        lines.append(' '+text+f' ; source{pc:04X}')
    for pc,row in tables.items():
        index=row['index'];helpers += [f'RyDispatch{pc:04X}:',' php',' pha',
            f' lda RyVectors{pc:04X},{index}',' sta $03',f' lda RyVectors{pc:04X}+1,{index}',' sta $04',
            ' pla',' plp',' jmp ($0003)',f'RyVectors{pc:04X}:',
            ' .word '+','.join(f'RyP{target:04X}'for target in row['targets'])]
    for name in('LDA','STA','AND','ORA'):
        helpers += ['RyWork'+name+':',' php',' pha']
        if name!='STA':helpers += [f' lda ${private(0xf1):04x}',f' bmi RyWork{name}Rom']
        helpers += [f' lda ${private(0xf0):04x}',' sta $03',
            f' lda ${private(0xf1):04x}',' ora #$70',' sta $04',' pla',' plp',f' {name.lower()} ($03),y',' rts']
        if name=='LDA':helpers += ['RyWorkLDARom:',' pla',' plp',' jmp RyReadF0']
        elif name!='STA':helpers += [f'RyWork{name}Rom:',' jsr RyReadF0',' pla',' plp',f' {name.lower()} ${VALUE:04x}',' rts']
    for ptr in(0xf0,0xf4,0xf6):
        helpers += [f'RyRead{ptr:02X}:',' php',' tya',' clc',f' adc ${private(ptr):04x}',' sta $03',
            f' lda ${private(ptr+1):04x}',' adc #0',' sta $04',' jsr RyReadEffective',' plp',f' lda ${VALUE:04x}',' rts']
    helpers += ['RyReadEffective:',' lda $04',' bne RyReadRom',' lda $03',' cmp #$f0',' bcc RyReadColdZero',
        ' cmp #$fe',' bcs RyReadColdZero',' sec',' sbc #$f0',' sta $03',' lda #$74',' sta $04',' jmp RyReadNative',
        'RyReadColdZero:',' lda #0',f' sta ${VALUE:04x}',' rts',
        'RyReadRom:',' cmp #$a0',' bcs RyReadUpper',' ora #$20',' sta $04',
        f' lda #${tags[0]:02x}',' jmp RyReadMapped',
        'RyReadUpper:',' cmp #$c0',' bcs RyReadTail',f' lda #${tags[1]:02x}',' jmp RyReadMapped',
        'RyReadTail:',' lda $03',' clc',' adc #$c0',' sta $03',' lda #$bf',' adc #0',' sta $04',
        f' lda #${tags[2]:02x}',
        'RyReadMapped:',' sta $5115','RyReadNative:',' tya',' pha',' ldy #0',' lda ($03),y',f' sta ${VALUE:04x}',
        ' pla',' tay',' rts']
    for kind,entry in(('Init',0xbfe0),('Play',0x8000)):
        helpers += ['RyNative'+kind+':',' php',' pha',' lda $03',f' sta ${SAVED03:04x}',
            ' lda $04',f' sta ${SAVED04:04x}',' pla',' plp',f' jsr RyP{entry:04X}',
            ' php',' pha',f' lda ${SAVED03:04x}',' sta $03',f' lda ${SAVED04:04x}',' sta $04',' pla',' plp',' rts']
    body='\n'.join(lines+helpers)+'\n'
    for _ in range(128):
        try:p=D.assemble(body,{'RY_CORE':(0xc000,8192)});break
        except AssertionError as error:
            z=error.args[0]if len(error.args)==1 else None
            if not isinstance(z,tuple)or len(z)!=2 or not isinstance(z[0],dict)or z[0].get('op')not in BRANCH:raise
            item,delta=z;line=item['line'];ls=body.splitlines();skip=f'RyLong{line}'
            ls[line-1]=f' {INVERSE[item["op"]].lower()} {skip}\n jmp {item["operand"]}\n{skip}:'
            body='\n'.join(ls)+'\n'
    else:raise AssertionError('Bounded source branch expansion')
    p.update(source=body,source_code=code,tables=tables,APU_sites=apu,direct_readers=direct,tags=tags,
        APIs={kind:p['symbols']['RyNative'+kind]for kind in('Init','Play')},
        data_images=(raw[128+0x400:128+0x2400],raw[128+0x2400:128+0x4400],raw[128+0x4400:]),
        sample_image=raw[128:128+0x400])
    assert [len(b)for b in p['data_images']]==[8192,8192,64]and len(p['sample_image'])==1024
    assert b''.join((p['sample_image'],*p['data_images']))==raw[128:]
    assert len(p['images']['RY_CORE'])<0x1fc0,'Need64B raw tail in same physical core bank'
    return p


class SourceMemory(Bus):
    def __init__(self,raw,status):
        super().__init__(raw);self.status=status;self.pc=0;self.data_domains=defaultdict(set);self.fetch=set();self.samples=set()
    def __getitem__(self,at):
        if getattr(self,'test_stub',None)and self.test_stub[0]<=at<self.test_stub[1]:return list.__getitem__(self,at)
        if at==0x4015:self.io_reads[at]+=1;return self.status
        if at<0x2000:assert at<0x100 or at in STATE or 0x100<=at<0x200,('Source RAM domain',hex(self.pc),hex(at))
        elif at<0x8000:assert False,('Source IO read',hex(self.pc),hex(at))
        if at>=0x8000 and at not in self.fetch:self.data_domains[self.pc].add(at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        assert at in STATE or 0x100<=at<0x200 or 0x4000<=at<=0x4017,('Source write domain',hex(self.pc),hex(at))
        return super().__setitem__(at,value)


class RelocatedMemory(list):
    def __init__(self,raw,p,status):
        super().__init__([0]*65536);self.p=p;self.raw=raw;self.status=status;self.pc=0;self.bank=p['tags'][0];self.a_maps=[]
        self.events=[];self.mapper=[];self.io_reads=Counter();self.reads=set();self.writes=set();self.data_domains=defaultdict(set)
        blob=p['images']['RY_CORE'];list.__setitem__(self,slice(0xc000,0xc000+len(blob)),blob)
    def __getitem__(self,at):
        if not isinstance(at,int):return list.__getitem__(self,at)
        self.reads.add(at)
        if 0xa000<=at<0xc000:
            index=self.p['tags'].index(self.bank);offset=at-0xa000 if index<2 else at-0xbfc0
            assert 0<=offset<len(self.p['data_images'][index]),('Relocated score read domain',hex(self.pc),self.bank,hex(at))
            return self.p['data_images'][index][offset]
        if at==0x4015:self.io_reads[at]+=1;return self.status
        assert(at in(3,4)or 0x100<=at<0x200 or 0x7400<=at<=VALUE or 0x7600<=at<0x7700
            or 0xc000<=at<0xc000+len(self.p['images']['RY_CORE'])),('Relocated read domain',hex(self.pc),hex(at))
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        value&=255
        if at==0x5115:
            assert value in self.p['tags'];self.bank=value;self.a_maps.append(value);return
        assert(at in(3,4)or 0x100<=at<0x200 or 0x7400<=at<=VALUE or 0x7600<=at<0x7700
            or 0x4000<=at<=0x4017),('Relocated write domain',hex(self.pc),hex(at))
        self.writes.add(at)
        if 0x4000<=at<=0x4017:self.events.append((at,value))
        return list.__setitem__(self,at,value)


def projection(m):return bytes(list.__getitem__(m,private(at)if isinstance(m,RelocatedMemory)else at)for at in STATE)


def invoke(m,p,entry,a=0,flags=0x20):
    c=NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=a,0,0,flags,253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[];minimum=253
    seen=set();domains=defaultdict(set)
    translated=isinstance(m,RelocatedMemory)
    index_heads={p['symbols'][f'RyP{pc:04X}']if translated else pc:row for pc,row in p['tables'].items()}
    for _ in range(100000):
        if(c.pc,c.sp)==(0x7f00,255):break
        m.pc=c.pc;op=m[c.pc]if translated else m.peek(c.pc)
        name,mode=MPU.disassemble[op];assert name not in('BRK','???'),('Call opcode',hex(c.pc),name)
        if c.pc in index_heads:
            row=index_heads[c.pc];index=c.y if row['index']=='y'else c.x
            assert index%2==0 and index//2<row['count'],('Typed dispatch index',hex(c.pc),index)
            domains[c.pc].add(index//2)
        if not translated:m.fetch=set(range(c.pc,c.pc+SIZES[mode]))
        seen.add(c.pc);c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('Original/translated call bound',hex(c.pc)))
    assert c.sp==255 and not m.mapper
    return c,minimum,seen,domains


def paired(raw,p,calls):
    _,_,plan=source();tracks=sorted({plan['types'][role]['track']for role in ROLES}-{None});rows=[]
    ram_reads=set();ram_writes=set();apu_domains=defaultdict(set);io=Counter();samples=set();samples_cfg=set();all_heads=set();all_data=defaultdict(set)
    digest=sha256()
    for status in(0,16):
        for track in tracks:
            old=SourceMemory(raw,status);new=RelocatedMemory(raw,p,status);new[3],new[4]=0xa7,0x59
            costs=[];minimum=255;stores=0;domains=defaultdict(set)
            for tick in range(calls+1):
                a,low0,heads,_=invoke(old,p,0xbfe0 if tick==0 else 0x8000,track-1 if tick==0 else 0)
                b,low1,_,indices=invoke(new,p,p['APIs']['Init'if tick==0 else'Play'],track-1 if tick==0 else 0)
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Exact API AXYP/SP',status,track,tick)
                assert projection(old)==projection(new),('Exact270 source RAM',status,track,tick)
                assert old.events==new.events,('Ordered source APU intentions',status,track,tick,old.events,new.events)
                assert old.io_reads==new.io_reads,('Physical status input consumption',status,track,tick)
                assert(new[3],new[4])==(0xa7,0x59)
                for at,value in old.events:
                    digest.update(bytes((at&255,value)));apu_domains[at].add(value)
                    if at==0x4015 and value&16:
                        config=tuple(old.apu[16:20]);samples_cfg.add(config)
                all_heads.update(heads);minimum=min(minimum,low0,low1);stores+=len(old.events)
                if tick:costs.append((a.processorCycles,b.processorCycles))
                for at,values in indices.items():domains[at].update(values)
            ram_reads.update(old.ram_reads);ram_writes.update(old.ram_writes);io.update(old.io_reads);samples.update(old.sample_ranges)
            for at,values in old.data_domains.items():all_data[at].update(values)
            row=dict(status_bit4=status,track=track,play_calls=calls,ordered_APU_stores=stores,source_peak=max(a for a,b in costs),
                relocated_peak=max(b for a,b in costs),relocated_mean=sum(b for a,b in costs)/calls,minimum_SP=minimum,
                physical_status_reads=old.io_reads[0x4015],typed_indices={str(k):sorted(v)for k,v in domains.items()},
                source_RAM270_AXYP_SP_APU_exact=True,borrowed03_04_restored=True)
            rows.append(row);print('RYU_PAIRED '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,paired_calls=len(rows)*(calls+1),trace_SHA256=digest.hexdigest(),
        source_instruction_heads_reached=len(all_heads),source_RAM_read_half_open=D.ranges(ram_reads),source_RAM_write_half_open=D.ranges(ram_writes),
        physical4015_inputs=[0,16],physical4015_read_counts=dict(io),sample_configurations=sorted(samples_cfg),
        sample_physical_half_open=D.ranges(samples),source_ROM_read_domains={str(pc):D.ranges(values)for pc,values in all_data.items()},
        APU_value_domains={str(at):sorted(values)for at,values in apu_domains.items()},
        scope='Registered bounded prefixes under two externally supplied physicalstatus bit classes; no real DMC timing or complete recurrence claim.')


def fragment_execute(m,p,pc,registers,stop=(0x7f00,255)):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p=registers;c.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
    for _ in range(200):
        if(c.pc,c.sp)==stop:return c
        m.pc=c.pc
        if isinstance(m,SourceMemory):m.fetch=set(range(c.pc,c.pc+SIZES[MPU.disassemble[m.peek(c.pc)][1]]))
        c.step()
    raise AssertionError(('Finite Ryu fragment bound',hex(c.pc),stop))


def fragments(raw,p):
    old=SourceMemory(raw,0);new=RelocatedMemory(raw,p,0);tables=0;readers=0
    for site,row in p['tables'].items():
        for index,target in enumerate(row['targets']):
            for flags in range(256):
                cpus=[]
                for side,m in enumerate((old,new)):
                    for at in STATE:list.__setitem__(m,private(at)if side else at,(at*73+11)&255)
                    ptr=row['pointer'];list.__setitem__(m,private(ptr)if side else ptr,target&255)
                    list.__setitem__(m,private(ptr+1)if side else ptr+1,target>>8)
                    x,y=(0x59,index*2)if row['index']=='y'else(index*2,0x83)
                    c=fragment_execute(m,p,p['symbols'][f'RyP{site:04X}']if side else site,(target>>8,x,y,flags),
                        (p['symbols'][f'RyP{target:04X}']if side else target,253));cpus.append(c)
                a,b=cpus
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp)
                assert projection(old)==projection(new)
                assert(old[0x1fe],old[0x1ff],new[0x1fe],new[0x1ff])==(255,0x7e,255,0x7e)
                tables+=1
    positions=((0,0),(0,1),(0xef,0),(0xf0,0),(0xfd,0),(0xfe,0),
        (0x8000,0),(0x9fff,1),(0xbfff,1),(0xc03f,0),(0x7fff,1))
    for ptr in(0xf0,0xf4,0xf6):
        # A source LDA(ptr),Y test stub in otherwise unowned RAM is a test
        # instruction, not executable content copied into the product.
        stub=0x7e00;old.test_stub=(stub,stub+3);list.__setitem__(old,slice(stub,stub+3),bytes((0xb1,ptr,0x60)))
        for flags in range(256):
            for virtual,y in positions:
                for side,m in enumerate((old,new)):
                    list.__setitem__(m,private(ptr)if side else ptr,virtual&255)
                    list.__setitem__(m,private(ptr+1)if side else ptr+1,virtual>>8)
                before=[projection(m)for m in(old,new)]
                a=fragment_execute(old,p,stub,(0xa7,0x59,y,flags))
                b=fragment_execute(new,p,p['symbols'][f'RyRead{ptr:02X}'],(0xa7,0x59,y,flags))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Reader fragment',ptr,flags,virtual,y)
                assert projection(old)==before[0]and projection(new)==before[1]
                readers+=1
    return dict(passed=True,typed_dispatch_cases=tables,all40_slots_all256P=True,readers=readers,
        all3_ROM_readers_all256P=True,positions=positions,source270_state_and_physical_AXYP_SP_live_return_exact=True,
        cold_source_ZP_contract='Source00..EF/FE..FF are immutable zero from NSF cold start; F0..FD are source-owned state. No physical hostzero-page read replaces those constants.')


def consumer_census():
    # A family is a runtime SelectedCharacter domain, not a roster name.
    # Execute its exact current gate for every raw value and alternate byte;
    # this includes Thomas and any other identity resolving to raw10.
    import compose_ff_joint_host_addon_v2_1211 as FF
    raw=FF.Joint.ROM.read_bytes();expected='46a315125147eace96cfe13f43a7e107677d671428ed01b2b0c291a0bcaa6cc8'
    assert H(raw)==expected,'Consumer census requires its exact delivered FF parent'
    s=FF.Joint.symbols();bundle=FF.Joint.Old.T.W.Symbols.bundle()
    entry=FF.Joint.Old.T.W.address(bundle,'KbAudioFamily');assert entry==0xcbc5
    memory=[0]*65536;a=FF.off(38,0xc000);memory[0xc000:0xe000]=raw[a:a+8192]
    memory[0x1fe],memory[0x1ff]=255,0x7e;cpu=NesMPU(memory=memory)
    domains=set();heads=set();inputs=0
    for selected in range(256):
        for fm in range(256):
            memory[s['SelectedCharacter']]=selected;memory[s['FmAlts']]=fm
            cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=entry,0xa7,0x59,0x83,0x20,253
            local=set()
            for _ in range(100):
                if cpu.pc<0xc000:break
                local.add(cpu.pc);cpu.step()
            else:raise AssertionError('Current family census bound')
            if(cpu.pc,cpu.sp)==(0x7f00,255)and cpu.a==10:
                domains.add(selected);heads.update(local);assert selected==10
            inputs+=1
    assert domains=={10}
    field_reads=[]
    for pc in sorted(heads):
        op=memory[pc];name,mode=MPU.disassemble[op]
        if mode in('abs','abx','aby')and name not in('JMP','JSR'):
            value=memory[pc+1]|memory[pc+2]<<8;field_reads.append((pc,name,mode,value))
    assert all(value==s['SelectedCharacter']for pc,name,mode,value in field_reads)
    lease=ROOT/'docs/qa/kirby-bank-lease-review-1211.json';q=json.loads(lease.read_bytes())
    rows=[r for r in q['records']if r['owners']==[10]];assert sum(r['bytes']for r in rows)==34366
    assert all(r['id']not in q['packing']['protected_record_ids']for r in rows)
    return dict(passed=True,ROM_SHA256=H(raw),current_family_gate=entry,raw_Selected_times_all256_FmAlts=inputs,
        all_family10_returns_raw10=True,known_consumers=['RYU HAYABUSA','THOMAS'],
        alternate_policy='Every raw10 alternate must use the replacement, including Thomas; no FmAlts exclusion is allowed before retiring these records.',
        no_alternate_field_read_in_family10_path=True,field_reads=field_reads,
        pure_records=[dict(id=r['id'],bytes=r['bytes'],uses=r['uses'])for r in rows],conditional_funding_bytes=34366,
        shared_record8_preserved=True,retirement_granted=False,bank_lease_receipt_SHA256=H(lease.read_bytes()))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=256);args=ap.parse_args()
    path,raw,plan=source();paths=(Path(__file__),path,PLAN,Path(D.__file__),ROOT/'tools/audit/mike_parodius_music_probe.py',
        ROOT/'tools/audit/verify_native_relocation.py',ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')
    bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,retirement_granted=False,
        source_NSF_SHA256=H(raw),payload_bytes=len(raw)-128,payload_SHA256=H(raw[128:]),
        NSF_maps=list(raw[112:120]),role_tracks={role:plan['types'][role]['track']for role in ROLES},
        intro_resolution='Current LT_INTRO is source song6; long-match intro21 names encoded record ID21, not song21.',bindings=bindings)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        code,tables=cfg(raw);q['CFG']=dict(heads=len(code),bytes=sum(r['bytes']for r in code.values()),
            instructions=code,typed_indirect=tables)
        p=program();q['assembled']=dict(bytes=len(p['images']['RY_CORE']),SHA256=H(p['images']['RY_CORE']),APIs=p['APIs'])
        q['reader_payloads']=[dict(bytes=len(blob),SHA256=H(blob))for blob in p['data_images']]
        q['sample_payload']=dict(bytes=len(p['sample_image']),SHA256=H(p['sample_image']))
        print('RYU_LINKED '+json.dumps(q['assembled'],separators=(',',':')),flush=True);save()
        q['fragments']=fragments(raw,p);save();print('RYU_FRAGMENTS_PASS',flush=True)
        q['consumer_census']=consumer_census();save();print('RYU_CONSUMERS_PASS',flush=True)
        q['paired']=paired(raw,p,args.calls)
        q['proposal']=dict(raw_payload_retained=True,raw_A_banks=[8192,8192],raw_tail_in_core_bank=64,
            E_sample_bytes=1024,possible_E110_mirror=[0xf980,0xfd80],DMC4012_delta=0xf6,
            proposed_ROM_bytes=len(raw)-128+len(p['images']['RY_CORE']),source_RAM_bytes=270,helpers=[0x740e,0x7411],
            aliases=dict(source_ZP=[0xf0,0xfe],native_ZP_state=[0x7400,0x740e],source_RAM=[0x600,0x700],native_RAM=[0x7600,0x7700]),
            borrowed_ZP=[3,4],physical_A_tags_are_fixture_only=p['tags'],no_actual_bank_grant=True,
            needs=['Real mixer/status and DMCowner/phase/IRQ/native host qualification.',
                'Full registered DMCdescriptor closure before any E110 sample overlay; observed prefixes do not grant it.',
                'Current conservative helpers have high CPUcost; optimize with source lemmas before mounting.',
                'Route every raw10 consumer/alternate including Thomas before any pure-family record retirement.',
                'STAR stays null; shared record8 remains for other families.'])
        for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest
        q['passed']=True;q['writer_stopped']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_CFG '+json.dumps(dict(heads=len(code),tables=tables),separators=(',',':')),flush=True)


if __name__=='__main__':main()
