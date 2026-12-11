"""Unfunded original Kirby/Meta 6502 core prototype, entirely in memory.

Retains the complete original36KiB payload. Source fixed tables use A-bank0;
source A/B pages use their original paired map. No ROM host hook or RAM grant.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import study_kirby_original_funding_1211 as Study

ROOT=Study.ROOT
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
H=lambda data:sha256(data).hexdigest()
ZP={value:0xde+i for i,value in enumerate([1,0x13,0x14,0x18,0x19,0x1c,0x1d,0x22,0x23,0x24,0x25,0x26,0x38,2])}
MAPS=0x7400
INVERSE=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')


def source():
    p=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['kirby']
    raw=(ROOT/p['source']).read_bytes();assert H(raw)==p['source_sha256']
    return raw,p


def byte(raw,address):
    assert 0x8000<=address<0x9000 or 0xff00<=address<=0xffff,hex(address)
    return raw[128+(address-0x8000 if address<0x9000 else 0x8000+(address&4095))]


def closure(raw):
    todo=[0xffef,0xff28];heads={}
    while todo:
        pc=todo.pop()
        if pc in heads:continue
        op=byte(raw,pc);mn,mode=MPU.disassemble[op];assert mn not in ('BRK','???'),(hex(pc),mn)
        n=Study.SIZES[mode];v=int.from_bytes(bytes(byte(raw,pc+i)for i in range(1,n)),'little')if n>1 else None
        heads[pc]=dict(pc=pc,op=mn,mode=mode,operand=v,n=n)
        if mn in ('RTS','RTI'):continue
        if mn=='JMP':assert mode=='abs';todo.append(v);continue
        if mode=='rel':todo.append(pc+2+(v if v<128 else v-256))
        if mn=='JSR':todo.append(v)
        todo.append(pc+n)
    ordered=sorted(heads.values(),key=lambda row:row['pc'])
    for a,b in zip(ordered,ordered[1:]):assert a['pc']+a['n']<=b['pc'],('Overlapping instruction heads',a,b)
    return heads


def operand(row):
    v=row['operand'];mode=row['mode'];mn=row['op']
    if mode in ('imp','acc'):return ''if mode=='imp'else'a'
    if mode=='imm':return f'#${v:02x}'
    if mode in ('zpg','zpx','zpy','iny','inx'):
        assert v in ZP,('Unfunded source ZP',row)
        v=ZP[v]
    elif mode in ('abs','abx','aby')and 0x600<=v<0x800:v+=0x7000
    if mode=='iny':return f'(${v:02x}),y'
    if mode=='inx':return f'(${v:02x},x)'
    if mode=='ind':return f'(${v:04x})'
    suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
    return f'${v:04x}'+suffix


@lru_cache(None)
def program():
    raw,_=source();heads=closure(raw);lines=['KMaps=$7400','.segment "KCORE"'];helpers=[];changes=[]
    for pc,row in sorted(heads.items()):
        mn,mode,v=row['op'],row['mode'],row['operand'];lines.append(f'K{pc:04X}:')
        if mode=='rel':
            target=pc+2+(v if v<128 else v-256)
            lines += [f'{INVERSE[mn].lower()} KS{pc:04X}',f'jmp K{target:04X}',f'KS{pc:04X}:']
        elif mn in ('JSR','JMP'):
            assert mode=='abs'and v in heads
            lines.append(f'{mn.lower()} K{v:04X}')
        elif mode in ('abs','abx','aby')and 0x8000<=v<0x9000:
            label=f'KR{pc:04X}';lines.append(f'jsr {label}')
            read=dict(row,operand=v+0x2000)
            helpers += [label+':','php','pha','lda #$80','sta $5115','pla','plp',mn.lower()+' '+operand(read),
                'php','pha','lda KMaps+2','lsr a','ora #$80','sta $5115','pla','plp','rts']
            changes.append((pc,'fixed source ROM table helper'))
        elif mn=='STX'and mode=='abs'and v in (0x5ffa,0x5ffb):
            lines.append('jsr KMapLow'if v==0x5ffa else'jsr KMapHigh')
            changes.append((pc,'logical source paired map'))
        elif mode=='iny'and v in (0x22,0x1c):
            assert mn=='LDA';lines.append(f'jsr KRead{v:02X}')
            changes.append((pc,'logical source table/stream reader'))
        elif mode=='iny'and v==0x24:
            assert mn in ('LDA','STA','ADC');lines.append(f'jsr KWork{mn}')
            changes.append((pc,'source numeric RAM pointer reader/writer'))
        else:lines.append(mn.lower()+' '+operand(row))
    helpers += ['KMapLow:','php','pha','stx KMaps+2','txa','lsr a','ora #$80','sta $5115','pla','plp','rts',
                'KMapHigh:','stx KMaps+3','rts']
    for original in (0x22,0x1c):
        ptr=ZP[original]
        helpers += [f'KRead{original:02X}:','php',f'lda ${ptr+1:02x}','cmp #$a0',f'bcs KReadDirect{original:02X}',
            'ora #$20',f'sta ${ptr+1:02x}','lda #$80','sta $5115','plp',f'lda (${ptr:02x}),y',
            'php','pha',f'lda ${ptr+1:02x}','and #$df',f'sta ${ptr+1:02x}',
            'lda KMaps+2','lsr a','ora #$80','sta $5115','pla','plp','rts',
            f'KReadDirect{original:02X}:','plp',f'lda (${ptr:02x}),y','rts']
    ptr=ZP[0x24]
    for mn in ('LDA','STA','ADC'):
        helpers += ['KWork'+mn+':','php','pha',f'lda ${ptr+1:02x}','ora #$70',f'sta ${ptr+1:02x}',
            'pla','plp',f'{mn.lower()} (${ptr:02x}),y','php','pha',f'lda ${ptr+1:02x}',
            'and #$0f',f'sta ${ptr+1:02x}','pla','plp','rts']
    source_text='\n'.join(lines+helpers)+'\n'
    p=assemble(source_text,{'KCORE':(0xc000,4096)})
    return dict(p,source_heads=heads,changes=changes,layout={'KCORE':(0xc000,4096)})


class ComponentBus(list):
    def __init__(self,raw,p):
        super().__init__([0]*65536);self.payload=raw[128:];self.events=[];self.bank=1;self.io_reads=[]
        code=p['images']['KCORE'];list.__setitem__(self,slice(0xc000,0xc000+len(code)),code)
        list.__setitem__(self,slice(MAPS,MAPS+8),[0,1,2,3,8,8,8,8])
    def __getitem__(self,key):
        if 0xa000<=key<0xc000:return self.payload[self.bank*8192+(key&8191)]
        if key==0x4015:self.io_reads.append((key,list.__getitem__(self,key)))
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        assert isinstance(key,int)
        if key==0x5115:self.bank=value&127;assert self.bank<4;return
        assert key<0x8000,('Component attempted ROM write',hex(key))
        if 0x4000<=key<=0x4017:self.events.append((key,value&255))
        return list.__setitem__(self,key,value&255)


def invoke(cpu,entry,a):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[]
    before=cpu.processorCycles
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        assert MPU.disassemble[m[cpu.pc]][0]not in('BRK','???'),hex(cpu.pc)
        cpu.step()
    else:raise AssertionError('Core prototype call bound')
    assert cpu.sp==255
    return cpu.processorCycles-before


def qualify(calls=1024):
    raw,plan=source();p=program();tracks=sorted(set(plan['tracks'].values()));rows=[];digest=sha256()
    for track in tracks:
        old=Study.TraceBus(raw);new=ComponentBus(raw,p)
        cpus=[NesMPU(memory=m)for m in(old,new)];costs=[];stores=0
        for tick in range(calls+1):
            entries=(0xffef if not tick else 0xff28,p['symbols']['KFFEF'if not tick else'KFF28'])
            pair=[invoke(c,entry,track-1 if not tick else 0)for c,entry in zip(cpus,entries)]
            assert old.events==new.events,('APU',track,tick,old.events,new.events)
            assert[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus][0]==[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus][1],('AXYP',track,tick)
            for original,alias in ZP.items():assert list.__getitem__(old,original)==list.__getitem__(new,alias),('ZP',track,tick,original)
            assert list.__getitem__(old,slice(0x600,0x800))==list.__getitem__(new,slice(0x7600,0x7800)),('RAM',track,tick)
            assert tuple(old.maps)==tuple(list.__getitem__(new,slice(MAPS,MAPS+8))),('maps',track,tick,old.maps)
            if tick:costs.append(pair)
            stores+=len(old.events)
            for address,value in old.events:digest.update(bytes((address&255,address>>8,value)))
        rows.append(dict(track=track,play_calls=calls,ordered_APU_stores=stores,
            original_mean_cycles=sum(a for a,b in costs)/calls,translated_mean_cycles=sum(b for a,b in costs)/calls,
            original_peak_cycles=max(a for a,b in costs),translated_peak_cycles=max(b for a,b in costs)))
        print('KIRBY_CORE '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,source_6502_core_prototype_only=True,host_integration_qualified=False,
        source_NSF_SHA256=H(raw),payload_bytes_preserved=len(raw)-128,assembled_core_bytes=len(p['images']['KCORE']),
        assembled_core_SHA256=H(p['images']['KCORE']),source=p['source'],source_heads=len(p['source_heads']),
        proposed_source_ZP_aliases=ZP,proposed_source_RAM_alias=dict(original=[0x600,0x800],native=[0x7600,0x7800]),
        no_host_RAM_or_ROM_grant=True,real_physical_4015_DMC_or_IRQ_unqualified=True,
        paired_latched_4015_source_model_only=True,raw_APU_callbacks_not_current_mixer_qualified=True,
        tracks=rows,trace_SHA256=digest.hexdigest(),ROM_files=0,Mesen=False,
        changes=p['changes'],bindings={str(x.relative_to(ROOT)).replace('\\','/'):H(x.read_bytes())for x in
            (Path(__file__),Path(Study.__file__),ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')})


def diagnose():
    raw,_=source();p=program();old=Study.TraceBus(raw);new=ComponentBus(raw,p)
    a,b=[NesMPU(memory=m)for m in(old,new)]
    invoke(a,0xffef,1);invoke(b,p['symbols']['KFFEF'],1)
    for c,entry in ((a,0xff28),(b,p['symbols']['KFF28'])):
        c.pc=entry;c.a=c.x=c.y=0;c.p=0x24;c.sp=0xfd
        list.__setitem__(c.memory,0x1fe,255);list.__setitem__(c.memory,0x1ff,0x7e)
    for step in range(20000):
        prior=a.pc;a.step();target=0x7f00 if a.pc==0x7f00 else p['symbols'][f'K{a.pc:04X}']
        for _ in range(500):
            if b.pc==target and b.sp==a.sp:break
            b.step()
        else:raise AssertionError(('Prototype synchronization',hex(prior),hex(a.pc),hex(b.pc),a.sp,b.sp))
        diffs=[(k,list.__getitem__(old,k),list.__getitem__(new,v))for k,v in ZP.items()if list.__getitem__(old,k)!=list.__getitem__(new,v)]
        diffs += [(k,list.__getitem__(old,k),list.__getitem__(new,k+0x7000))for k in range(0x600,0x800)if list.__getitem__(old,k)!=list.__getitem__(new,k+0x7000)]
        ra=(a.a,a.x,a.y,a.p&0xcf);rb=(b.a,b.x,b.y,b.p&0xcf)
        if diffs or ra!=rb:
            print('FIRST_DIFFERENCE',hex(prior),'next',hex(a.pc),'regs',ra,rb,'RAM',diffs[:8],flush=True);return
        if a.pc==0x7f00:print('No core difference');return


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=1024);ap.add_argument('--output',type=Path)
    ap.add_argument('--diagnose',action='store_true')
    args=ap.parse_args()
    if args.diagnose:diagnose();raise SystemExit(0)
    result=qualify(args.calls)
    if args.output:
        old=json.loads(args.output.read_bytes())if args.output.exists()else{}
        old['Kirby_core_prototype']=result;args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('KIRBY_CORE_RESULT '+json.dumps({k:result[k]for k in ('passed','assembled_core_bytes','source_heads','trace_SHA256','ROM_files','Mesen')},separators=(',',':')),flush=True)
