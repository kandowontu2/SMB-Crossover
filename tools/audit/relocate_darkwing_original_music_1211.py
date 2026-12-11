"""Original Darkwing driver CFG/relocation, complete NSF retained, no mount.

Four source inline dispatch tables are explicit typed data. Per-call shims
preserve the source virtual return pointer, and a bounded resolver translates
only their authentic executable destinations. All score/instrument bytes stay
in the complete 16256-byte original payload; no finite music replay is used.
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
EXPECTED='6136afc2a537f3584a26a91d03bacd2b24124ff27bf6c2f4bd2d569d730c83da'
SIZE=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
# Site, complete count, exact source inline table bound. These are not trace
# lengths; the surrounding dispatcher's index producers are retained below.
TABLES={0x81b2:8,0x8326:6,0x84a4:25,0x86c4:5}
STATE=tuple(range(0xc0,0xe0))+tuple(range(0x700,0x780))


def original():
    spec=json.loads(PLAN.read_bytes())['darkwing'];source=ROOT/spec['source'];raw=source.read_bytes()
    assert H(raw)==EXPECTED==spec['source_sha256'] and len(raw)==16384
    assert struct.unpack_from('<HHH',raw,8)==(0x8000,0x8003,0x8000)
    assert raw[123]==0 and not any(raw[112:120])
    return source,raw,raw[128:],spec


def ranges(values):
    rows=[]
    for a in sorted(values):
        if rows and rows[-1][1]==a:rows[-1][1]+=1
        else:rows.append([a,a+1])
    return rows


def private(at):
    if 0xc0<=at<0xe0:return 0x7400+at-0xc0
    if 0x700<=at<0x780:return 0x7420+at-0x700
    raise AssertionError(('Unclassified source RAM',hex(at)))


def cfg(data):
    byte=lambda a:data[a-0x8000]
    word=lambda a:byte(a)|byte(a+1)<<8
    tables={}
    for at,count in TABLES.items():
        assert data[at-0x8000:at-0x8000+3]==bytes.fromhex('202380')
        # Stop at the first vector outside the complete source driver region;
        # $8A40 is its music-count/LUT boundary, used directly at $810D.
        targets=[]
        for index in range(128):
            target=word(at+3+2*index)
            if not 0x8000<=target<0x8a40:break
            targets.append(target)
        else:raise AssertionError('Inline vector-table bound')
        assert len(targets)==count
        tables[at]=dict(start=at+3,stop=at+3+2*count,targets=targets)
    tablebytes={a for t in tables.values() for a in range(t['start'],t['stop'])}
    # The sixth header-field vector deliberately overlaps JSR8386's first
    # two bytes: $20,$86 are also the authentic pointer $8620.
    dual={0x8333,0x8334};assert data[0x333:0x336]==bytes.fromhex('208683')
    todo=[0x8000,0x8003];code={};indirect=[]
    while todo:
        at=todo.pop()
        if at in code:continue
        assert 0x8000<=at<0xbf80 and (at not in tablebytes or at in dual),('CFG left source code',hex(at))
        op=byte(at);name,mode=MPU.disassemble[op];assert name not in ('BRK','???'),('CFG opcode',hex(at),op)
        n=SIZE[mode];value=byte(at+1) if n==2 else word(at+1) if n==3 else None
        if mode=='rel':value=at+2+(value if value<128 else value-256)
        code[at]=dict(name=name,mode=mode,value=value,bytes=n,raw=data[at-0x8000:at-0x8000+n])
        assert not(set(range(at,at+n))&tablebytes)-dual
        if name in BRANCH:todo.extend((value,at+n))
        elif name=='JSR':
            todo.append(value)
            if value==0x8023:
                assert at in tables;todo.extend(tables[at]['targets'])
            else:todo.append(at+n)
        elif name=='JMP':
            if mode=='abs':todo.append(value)
            else:assert mode=='ind' and value==0xc1;indirect.append(at)
        elif name not in ('RTS','RTI'):todo.append(at+n)
    assert indirect==[0x8037]
    occupied={a for pc,q in code.items() for a in range(pc,pc+q['bytes'])}
    assert len(occupied)==sum(q['bytes']for q in code.values())
    assert not {q['name']for q in code.values()}&{'TSX','TXS','RTI'}
    assert all(q['name']in('LDA','ORA','CMP') and q['mode']=='iny' for q in code.values() if q['mode']in('inx','iny'))
    return code,tables


def build(data):
    code,tables=cfg(data);pointers=sorted({q['value']for q in code.values() if q['mode']=='iny'})
    targets=sorted({x for t in tables.values()for x in t['targets']});writes=[];mapper=[]
    lines=['.setcpu "6502"','.segment "DW_CORE"']
    for pc,q in sorted(code.items()):
        name,mode,value=q['name'],q['mode'],q['value'];lines.append(f'DwP{pc:04X}:')
        if mode=='rel' or name in ('JMP','JSR'):
            if mode=='ind':text='rts' # Called source tail returns to its typed dispatcher.
            elif name=='JSR' and value==0x8023:text=f'jsr DwDispatch{pc:04X}'
            else:text=name.lower()+f' DwP{value:04X}'
        elif name=='STA' and mode in ('abs','abx','aby') and 0x4000<=value<=0x4017:
            writes.append((pc,value,mode));text=f'jsr DwWrite{pc:04X}'
        elif name=='STA' and mode=='abs' and value in (0x8000,0x8001):
            mapper.append((pc,value));text=f'jsr DwMapper{pc:04X}'
        elif mode in ('imp','acc'):text=name.lower()+(' a' if mode=='acc' else '')
        elif mode=='imm':text=name.lower()+f' #${value:02x}'
        elif mode=='iny':text=f'jsr DwRead{value:02X}'if name=='LDA'else f'jsr DwIndirect{pc:04X}'
        else:
            assert mode in ('zpg','zpx','zpy','abs','abx','aby'),q
            if value<0x2000:value=private(value)
            else:assert 0x8000<=value<0xbf80,('Unclassified operand',hex(pc),q)
            suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else''
            text=name.lower()+f' ${value:04x}'+suffix
        lines.append(' '+text+f' ; source{pc:04X}')
    # Preserve the virtual source return address when the dispatcher pops it.
    for site in tables:
        ret=site+2
        lines.extend([f'DwDispatch{site:04X}:',' asl a',' tay',' iny',' pla',f' lda #${ret&255:02x}',
            f' sta ${private(0xc1):04x}',' pla',f' lda #${ret>>8:02x}',f' sta ${private(0xc2):04x}',
            ' jsr DwP802C',' php',' pha',f' lda DwVectors{site:04X}-2,y',' sta $03',
            f' lda DwVectors{site:04X}-1,y',' sta $04',' pla',' plp',' jmp ($0003)',
            f'DwVectors{site:04X}:','.word '+','.join(f'DwP{x:04X}'for x in tables[site]['targets'])])
    for ptr in pointers:
        lines.extend([f'DwRead{ptr:02X}:',' php',f' lda ${private(ptr):04x}',' sta $03',
            f' lda ${private(ptr+1):04x}',' sta $04',' lda ($03),y',' sta $74a0',' plp',' lda $74a0',' rts'])
    for pc,q in code.items():
        if q['mode']=='iny'and q['name']!='LDA':
            lines.extend([f'DwIndirect{pc:04X}:',' php',' pha',f' jsr DwRead{q["value"]:02X}',
                ' sta $74a3',' pla',' plp',f' {q["name"].lower()} $74a3',' rts'])
    # Callback intents keep original write order, repeated stores and flags.
    for pc,at,mode in writes:
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        lines.extend([f'DwWrite{pc:04X}:',f' sta ${0x7500+at-0x4000:04x}{suffix}',' php',' pha',' lda #1',
            f' sta ${0x7520+at-0x4000:04x}{suffix}',' pla',' plp',' rts'])
    for pc,at in mapper:
        lines.extend([f'DwMapper{pc:04X}:',f' sta ${0x7550+at-0x8000:04x}',' rts'])
    for kind,entry in [('Init',0x8003),('Play',0x8000)]:
        lines.extend([f'DwNative{kind}:',' php',' pha',' lda $03',' sta $74a1',' lda $04',' sta $74a2',
            ' pla',' plp',f' jsr DwP{entry:04X}',' php',' pha',' lda $74a1',' sta $03',
            ' lda $74a2',' sta $04',' pla',' plp',' rts'])
    source='\n'.join(lines)+'\n'
    for _ in range(40):
        try:p=assemble(source,{'DW_CORE':(0xc000,8192)});break
        except AssertionError as error:
            z=error.args[0]if len(error.args)==1 else None
            if not isinstance(z,tuple)or len(z)!=2 or not isinstance(z[0],dict)or z[0].get('op')not in BRANCH:raise
            item,delta=z;op=item['op'];line=item['line'];ls=source.splitlines();skip=f'DwLong{line}'
            inv=dict(BCC='bcs',BCS='bcc',BEQ='bne',BNE='beq',BMI='bpl',BPL='bmi',BVC='bvs',BVS='bvc')[op]
            ls[line-1]=f' {inv} {skip}\n jmp {item["operand"]}\n{skip}:';source='\n'.join(ls)+'\n'
    else:raise AssertionError('Bounded branch expansion')
    p.update(source=source,original_code=code,tables=tables,pointers=pointers,targets=targets,APU_writers=writes,mapper_writers=mapper,source_payload=data)
    return p


class Memory(list):
    def __init__(self,data,p=None):
        super().__init__([0]*65536);self.port=p is not None;self.p=p;self.events=[];self.mapper=[];self.reads=set();self.writes=set();self.current_pc=0
        list.__setitem__(self,slice(0x8000,0x8000+len(data)),data)
        if p:list.__setitem__(self,slice(0xc000,0xc000+len(p['images']['DW_CORE'])),p['images']['DW_CORE'])
    def __getitem__(self,at):
        if isinstance(at,int):
            self.reads.add(at)
            if at<0x800:assert 0x100<=at<0x200 or at in ((3,4)if self.port else STATE),('Unowned RAM read',hex(self.current_pc),hex(at))
            assert not 0x2000<=at<0x6000,('Unmodeled IO read',hex(self.current_pc),hex(at))
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        assert isinstance(at,int);value&=255;self.writes.add(at)
        if self.port:
            assert at in(3,4)or 0x100<=at<0x200 or 0x7400<=at<0x74a4 or 0x7500<=at<0x7538 or at in(0x7550,0x7551),('Unowned port write',hex(self.current_pc),hex(at))
            if 0x7500<=at<0x7518:self.events.append((0x4000+at-0x7500,value))
            if at in(0x7550,0x7551):self.mapper.append((0x8000+at-0x7550,value))
        else:
            assert at in STATE or 0x100<=at<0x200 or 0x4000<=at<=0x4017 or at in(0x8000,0x8001),('Unowned original write',hex(self.current_pc),hex(at))
            if 0x4000<=at<=0x4017:self.events.append((at,value))
            if at in(0x8000,0x8001):self.mapper.append((at,value));return
        return super().__setitem__(at,value)


def call(m,entry,a=0):
    c=NesMPU(memory=m,pc=entry);c.a=a;c.x=c.y=0;c.p=0x24;c.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[];heads=set();minimum=0xfd
    for _ in range(100000):
        if c.pc==0x7f00:break
        m.current_pc=c.pc;opcode=m[c.pc];assert MPU.disassemble[opcode][0]not in('BRK','???'),('Opcode',hex(c.pc),opcode)
        if not m.port and c.pc in TABLES:assert c.a<TABLES[c.pc],('Source dispatch domain',hex(c.pc),c.a)
        if opcode in(0xb1,0x11,0xd1):
            ptr=m[c.pc+1];at=(m[ptr]|m[(ptr+1)&255]<<8)+c.y
            assert 0x8000<=at<0xbf80,('Source reader domain',hex(c.pc),hex(at))
        heads.add(c.pc);minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Call bound',hex(c.pc)))
    assert c.sp==0xff and not m.mapper,('Return or mapper writes',hex(c.pc),c.sp,m.mapper)
    return c,heads,minimum


def projection(m):
    return bytes(list.__getitem__(m,private(a)if m.port else a)for a in STATE)


def dispatchers(data,p):
    checks=0
    for site,table in p['tables'].items():
        for index,target in enumerate(table['targets']):
            for flags in range(64):
                physical=0x20|sum((flags>>bit&1)<<place for bit,place in enumerate((0,1,2,3,6,7)))
                memories=Memory(data),Memory(data,p);results=[]
                for port,m in enumerate(memories):
                    for address in STATE:m[private(address)if port else address]=(address*73+11)&255
                    c=NesMPU(memory=m,pc=p['symbols'][f'DwP{site:04X}']if port else site)
                    c.a=index;c.x=0xa7;c.y=0x59;c.p=physical;c.sp=0xfd
                    stop=p['symbols'][f'DwP{target:04X}']if port else target
                    for _ in range(300):
                        if c.pc==stop:break
                        m.current_pc=c.pc;c.step()
                    else:raise AssertionError(('Dispatch entry bound',hex(site),index,hex(c.pc)))
                    assert not m.events and not m.mapper;results.append(c)
                a,b=results
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp)
                assert projection(memories[0])==projection(memories[1])
                assert memories[0][0xc1]|memories[0][0xc2]<<8==target
                checks+=1
    return dict(passed=True,checks=checks,table_slots=sum(TABLES.values()),physical_input_flag_combinations=64,
        all_source_numeric_state_AXYP_SP_exact_at_target=True,virtual_return_pointers_preserved=True,
        sixth_header_vector_8620_uses_dual_purpose_8333_8334_bytes=True,
        scope='Arrival at every valid typed table target; this does not execute arbitrary score/SFX commands or corrupt indices.')


def paired(data,p,song,calls):
    old,new=Memory(data),Memory(data,p);new[3],new[4]=0xa7,0x59
    costs=[[],[]];heads=[set(),set()];writes=0;digest=sha256();minimum=0xff
    for frame in range(calls+1):
        rows=[]
        for i,m in enumerate((old,new)):
            entry=(0x8003 if frame==0 else 0x8000)if i==0 else p['symbols']['DwNativeInit'if frame==0 else'DwNativePlay']
            c,seen,low=call(m,entry,song-1 if frame==0 else 0);rows.append(c);heads[i].update(seen);minimum=min(minimum,low)
            costs[i].append(c.processorCycles)
        a,b=rows
        assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('CPU',song,frame,(a.a,a.x,a.y,a.p),(b.a,b.x,b.y,b.p))
        assert projection(old)==projection(new),('Persistent RAM',song,frame,[(hex(q),list.__getitem__(old,q),list.__getitem__(new,private(q)))for q in STATE if list.__getitem__(old,q)!=list.__getitem__(new,private(q))][:12])
        assert old.events==new.events,('Ordered APU',song,frame,old.events,new.events)
        assert(new[3],new[4])==(0xa7,0x59)
        for at,value in old.events:digest.update(bytes((at-0x4000,value)))
        writes+=len(old.events)
    return dict(passed=True,song=song,init_calls=1,play_calls=calls,ordered_APU_stores=writes,APU_SHA256=digest.hexdigest(),
        all160_source_RAM_bytes_and_physical_AXYP_SP_exact=True,borrowed_ZP03_04_restored=True,
        source_mean_play_cycles=sum(costs[0][1:])/calls,source_peak_play_cycles=max(costs[0][1:]),
        port_mean_play_cycles=sum(costs[1][1:])/calls,port_peak_play_cycles=max(costs[1][1:]),minimum_SP=minimum,
        source_instruction_heads=len(heads[0]),port_instruction_heads=len(heads[1]),
        source_RAM_read_ranges=ranges({a for a in old.reads if a<0x100 or 0x200<=a<0x800}),
        source_RAM_write_ranges=ranges({a for a in old.writes if a<0x100 or 0x200<=a<0x800}))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--calls',type=int,default=256);args=ap.parse_args()
    assert args.output.resolve().is_relative_to((ROOT/'build/darkwing-original-music-1211').resolve()) and 1<=args.calls<=1024
    source,raw,data,spec=original();p=build(data);image=p['images']['DW_CORE']
    # Sole direct status store is immediately fed15; dynamic register writers
    # keep the source channel-offset calculation and are never flattened.
    statuses=[at for at,q in p['original_code'].items()if q['name']=='STA'and q['value']==0x4015]
    assert statuses==[0x821a]and data[0x218:0x21a]==bytes.fromhex('a90f')
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,host_integration_qualified=False,host_lease_granted=False,
        source_NSF_SHA256=H(raw),full_payload_bytes=len(data),full_payload_SHA256=H(data),full_payload_retained=True,
        payload_is_original_data_not_finite_APU_replay=True,role_plan=spec['tracks'],
        static_CFG_heads=len(p['original_code']),static_CFG_code_bytes=sum(x['bytes']for x in p['original_code'].values()),
        inline_dispatch_tables=p['tables'],typed_indirect_jump_target_count=len(p['targets']),indirect_readers=p['pointers'],
        source_code_data_overlap=[0x8333,0x8334],source_status_store_head=0x821a,source_status_literal=15,
        dispatchers=dispatchers(data,p),
        source_ram_aliases=dict(virtual_ZP=[0xc0,0xe0],private_ZP=[0x7400,0x7420],virtual_channels=[0x700,0x780],private_channels=[0x7420,0x74a0]),
        budget=dict(original_payload=len(data),relocated_core=len(image),total=len(data)+len(image),source_state=160,helper_temporary=4,APU_shadow_and_dirty=48,total_fixture_RAM=212),
        APIs={k:p['symbols'][v]for k,v in dict(Init='DwNativeInit',Play='DwNativePlay').items()},
        assembly=p['source'],relocated_core=dict(bytes=len(image),SHA256=H(image),data=image.hex()),
        source_instruction_map=[dict(source_PC=at,source_bytes=v['raw'].hex(),new_PC=p['symbols'][f'DwP{at:04X}'])for at,v in sorted(p['original_code'].items())],
        songs={},bindings={str(x.resolve()):H(x.read_bytes())for x in(Path(__file__),source,PLAN,ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py',ROOT/'tools/audit/verify_native_relocation.py')})
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    for song in sorted(set(spec['tracks'].values())):
        row=paired(data,p,song,args.calls);q['songs'][str(song)]=row
        args.output.write_text(json.dumps(q,separators=(',',':'))+'\n');print('DARKWING_ORIGINAL '+json.dumps(row,separators=(',',':')),flush=True)
    q['bindings_unchanged_at_end']=all(H(Path(x).read_bytes())==digest for x,digest in q['bindings'].items());assert q['bindings_unchanged_at_end']
    q['passed']=len(q['songs'])==len(set(spec['tracks'].values()))
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('DARKWING_COMPONENT '+json.dumps(dict(passed=q['passed'],budget=q['budget'],CFG=q['static_CFG_heads'],SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
