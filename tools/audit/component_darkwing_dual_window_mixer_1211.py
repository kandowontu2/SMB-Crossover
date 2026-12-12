"""Versioned fast DW component: temporary raw49/50 dual windows, no mount.

Source68B displaced by an exact fixedIRQ clone remain in a C51 table. Four
pointer bytes use the host's existing14-byte DE..EB loan only inside the API.
Every original byte, state byte, APU intent and physical flag is retained.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import argparse
import json
from pathlib import Path
import traceback

import component_darkwing_split_mixer_1211 as Base

D,Joint,ROOT,H=Base.D,Base.Joint,Base.ROOT,Base.H
OUT=ROOT/'build/darkwing-dual-window-core-1211/receipt.json'
BASE_SHA='32e9e2797e5bf2a84afa91b4d42d811a6e39180c8f9bec29d4efb67f9c5fc044'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
POINTER_ZP={0xc1:0xde,0xc2:0xdf,0xc5:0xe0,0xc6:0xe1}


def one(body,before,after):
    assert body.count(before)==1,(before,body.count(before))
    return body.replace(before,after,1)


def reader(ptr):
    zp=POINTER_ZP[ptr]
    return f'''DwRead{ptr:02X}:
 lda ${zp+1:02x}
 eor #$80
 bmi DwReadHead{ptr:02X}
 beq DwReadHead{ptr:02X}
 lda (${zp:02x}),y
 rts
DwReadHead{ptr:02X}:
 php
 tya
 pha
 clc
 adc ${zp:02x}
 sta $03
 lda ${zp+1:02x}
 adc #0
 sta $04
 cmp #$80
 bne DwReadHeadDirect{ptr:02X}
 lda $03
 cmp #68
 bcs DwReadHeadDirect{ptr:02X}
 tay
 lda DwOriginalHead,y
 sta $74a0
 jmp DwReadHeadReturn{ptr:02X}
DwReadHeadDirect{ptr:02X}:
 ldy #0
 lda ($03),y
 sta $74a0
DwReadHeadReturn{ptr:02X}:
 pla
 tay
 plp
 lda $74a0
 rts'''


@lru_cache(None)
def program():
    assert H(Path(Base.__file__).read_bytes())==BASE_SHA
    base=Base.program();body=base['source'];code=base['original_code'];data=base['source_payload']
    assert not any(r['mode']in('zpx','zpy')for r in code.values()),'No indexed alias may bypass pointer ZP publisher'
    assert not any(r['mode']in('abs','abx','aby')and r['value']<0x100 for r in code.values()),'No absolute ZP alias'
    raw=Joint.ROM.read_bytes();irq=raw[Joint.off(126,0x8000):Joint.off(126,0x8000)+68]
    assert H(irq)==IRQ_SHA
    for ptr in base['pointers']:body=one(body,Base.Layout.readers(ptr).rstrip(),reader(ptr))
    # All direct source ROM operands are outside the displaced prefix. They
    # retain their exact source addresses in the temporary8000/A000 views.
    for pc,r in sorted(code.items()):
        v,mode,name=r['value'],r['mode'],r['name']
        if name in('JMP','JSR')or mode not in('abs','abx','aby')or not(0x8000<=v<0xbf80):continue
        if name=='STA':assert v in(0x8000,0x8001);continue
        assert v>=0x8044
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        native=v+0x2000 if v<0xa000 else v;tag=0xb1 if v<0xa000 else 0xb2
        body=one(body,f' jsr DwRaw{pc:04X} ; source{pc:04X}',f' {name.lower()} ${v:04x}{suffix} ; source{pc:04X}')
        helper='\n'.join([f'DwRaw{pc:04X}:',' php',' pha',f' lda #${tag:02x}',' sta $5115',' pla',' plp',
            f' {name.lower()} ${native:04x}{suffix}',' rts'])
        body=one(body,helper,'')
    for virtual,native in POINTER_ZP.items():body=body.replace(f'${D.private(virtual):04x}',f'${native:02x}')
    for pc,r in sorted(code.items()):
        if r['mode']!='iny'or r['name']!='LDA':continue
        ptr=r['value'];zp=POINTER_ZP[ptr]
        body=one(body,f' jsr DwRead{ptr:02X} ; source{pc:04X}',f''' lda ${zp+1:02x} ; source{pc:04X}
 eor #$80
 bmi DwHeadSlow{pc:04X}
 bne DwDirectRead{pc:04X}
DwHeadSlow{pc:04X}:
 jsr DwReadHead{ptr:02X}
 jmp DwReadDone{pc:04X}
DwDirectRead{pc:04X}:
 lda (${zp:02x}),y
DwReadDone{pc:04X}:''')
    for kind,entry in(('Init',0x8003),('Play',0x8000)):
        old='\n'.join([f'DwNative{kind}:',' php',' pha',' lda $03',' sta $74a1',' lda $04',' sta $74a2',
            ' pla',' plp',f' jsr DwP{entry:04X}',' php',' pha',' lda $74a1',' sta $03',' lda $74a2',' sta $04',' pla',' plp',' rts'])
        prologue=[' lda #$b1',' sta $5114',' lda #$b2',' sta $5115']
        epilogue=[]
        for virtual,native in POINTER_ZP.items():
            prologue += [f' lda ${D.private(virtual):04x}',f' sta ${native:02x}']
            epilogue += [f' lda ${native:02x}',f' sta ${D.private(virtual):04x}']
        epilogue += [' lda #$fe',' sta $5114']
        new='\n'.join([f'DwNative{kind}:',' php',' pha',' lda $03',' sta $74a1',' lda $04',' sta $74a2',
            *prologue,' pla',' plp',f' jsr DwP{entry:04X}',' php',' pha',*epilogue,
            ' lda $74a1',' sta $03',' lda $74a2',' sta $04',' pla',' plp',' rts'])
        body=one(body,old,new)
    body+='\nDwOriginalHead:\n.byte '+','.join(f'${v:02x}'for v in data[:68])+'\n'
    where=base['APIs']['Dispatch'];dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "DW_DISPATCH"\nDwHostDispatch:'+dispatch.replace('JCallHi','DwCallHi').replace('JCallLo','DwCallLo')
    tail+='DwCallLo:\n.byte 0,0,0,0,0,0,<(DwNativeInit-1),<(DwNativePlay-1)\n'
    tail+='DwCallHi:\n.byte 0,0,0,0,0,0,>(DwNativeInit-1),>(DwNativePlay-1)\n'
    imported={name:base['fields'][name]for name in('JMode','JParam','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=D.assemble(Joint.declarations(imported)+body+tail,{'DW_CORE':(0xc000,where-0xc000),'DW_DISPATCH':(where,128)})
    for key in('original_code','pointers','tables','source_payload','APU_writers','mapper_writers','fields','source_path','source_NSF','role_plan','host_tracks'):
        p[key]=base[key]
    p.update(source=body,pointer_ZP=POINTER_ZP,fixed_irq=irq,raw49=irq+data[68:8192],raw50=data[8192:],
        APIs={name:p['symbols'][label]for name,label in(('Init','DwNativeInit'),('Play','DwNativePlay'),('Dispatch','DwHostDispatch'),('Status','DwNoDmcStatus'))})
    assert p['images']['DW_CORE'][p['symbols']['DwOriginalHead']-0xc000:]==data[:68]
    assert len(p['images']['DW_CORE'])<0xd3ff-0xc000
    return p


class Memory(Base.Memory):
    def __init__(self,data,p):
        super().__init__(data,p);self.low_bank=126;self.low_maps=[];self.bank=50;self.source_reads=Counter()
    def __getitem__(self,at):
        if isinstance(at,int):
            if 0xde<=at<=0xe1:return list.__getitem__(self,at)
            if 0x8000<=at<0xa000:
                if self.low_bank==126:
                    assert at<0x8044;return self.p['fixed_irq'][at-0x8000]
                assert self.low_bank==49;self.source_reads[at]+=1;return self.p['raw49'][at-0x8000]
            if 0xa000<=at<0xc000:
                assert self.bank==50 and at<0xbf80;self.source_reads[at]+=1;return self.p['raw50'][at-0xa000]
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if at==0x5114:
            assert value in(0xb1,0xfe);self.low_bank=value&127;self.low_maps.append(value);return
        if at==0x5115:
            assert value==0xb2;self.bank=50;self.a_maps.append(value);return
        if at in POINTER_ZP.values():self.writes.add(at);return list.__setitem__(self,at,value&255)
        return super().__setitem__(at,value)


def projection(m):
    # Public SRAM is canonical at complete API boundaries. Inside the driver
    # the four pointer cells live in the already-borrowed ZP instead.
    return D.projection(m)


def call(m,p,entry,a=0,flags=0x20):
    c=D.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=a,0,0,flags,253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[];minimum=253
    mappers={p['symbols'][f'DwMapper{pc:04X}']:at for pc,at in p['mapper_writers']}if isinstance(m,Memory)else{}
    for _ in range(100000):
        if(c.pc,c.sp)==(0x7f00,255):break
        m.current_pc=c.pc
        if c.pc in mappers:m.mapper.append((mappers[c.pc],c.a))
        assert D.MPU.disassemble[m[c.pc]][0]not in('BRK','???')
        c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('Fast DW API bound',hex(c.pc)))
    assert c.sp==255
    return c,minimum


def pairs(p,calls):
    data=p['source_payload'];rows=[];count=0;stores=0
    for song in sorted(set(p['role_plan'].values())):
        old=D.Memory(data);new=Memory(data,p);new[3],new[4]=0xa7,0x59;costs=[];minimum=255
        for tick in range(calls+1):
            list.__setitem__(new,p['fields']['GuestMixMask'],(0,8,15,255)[tick&3])
            a,_=call(old,p,0x8003 if not tick else 0x8000,song-1 if not tick else 0)
            before=(len(new.low_maps),len(new.a_maps))
            b,low=call(new,p,p['APIs']['Init'if not tick else'Play'],song-1 if not tick else 0)
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Fast exactAXYP',song,tick)
            assert projection(old)==projection(new)and old.events==new.events and old.mapper==new.mapper,('Fast source160/APU/mapper',song,tick)
            assert(new[3],new[4])==(0xa7,0x59)
            assert new.low_bank==126 and new.bank==50
            assert new.low_maps[before[0]:]==[0xb1,0xfe]and new.a_maps[before[1]:]==[0xb2]
            for virtual,native in POINTER_ZP.items():assert new[native]==new[D.private(virtual)]
            minimum=min(minimum,low);stores+=len(old.events);count+=1
            if tick:costs.append((a.processorCycles,b.processorCycles))
        row=dict(song=song,play_calls=calls,source_peak=max(a for a,b in costs),fast_peak=max(b for a,b in costs),
            fast_mean=sum(b for a,b in costs)/calls,minimum_SP=minimum,source160_AXYP_SP_APU_mapper_exact=True,
            only_three_maps_per_API=True,fixed126_restored=True,borrowed03_04_restored=True)
        rows.append(row);print('DW_DUAL_TRACK '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,paired_calls=count,ordered_APU_intents=stores,tracks=rows,
        pointer_ZP_source_state_published_at_return=True,no_repeated_reader_maps=True)


def reader_flags(p):
    data=p['source_payload'];m=Memory(data,p);m.low_bank=49;m.bank=50;count=0;costs=Counter()
    positions=((0x8000,0),(0x8000,67),(0x8000,68),(0x8043,0),(0x8043,1),(0x80ff,255),
        (0x7fff,1),(0x7ff0,32),(0x8100,255),(0x9fff,1),(0x9f80,255),(0xbf7f,0))
    for ptr in p['pointers']:
        zp=POINTER_ZP[ptr]
        for flags in range(256):
            for virtual,y in positions:
                effective=virtual+y;value=data[effective-0x8000]
                m[zp],m[zp+1]=virtual&255,virtual>>8;before=D.projection(m)
                c=D.NesMPU(memory=m,pc=p['symbols'][f'DwRead{ptr:02X}']);c.a,c.x,c.y,c.p,c.sp=0xa7,0x59,y,flags,253
                list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
                for _ in range(100):
                    if(c.pc,c.sp)==(0x7f00,255):break
                    m.current_pc=c.pc;c.step()
                else:raise AssertionError('Dual-window reader bound')
                expected=(flags&0x4d)|(value&128)|(2 if value==0 else 0)
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,0x59,y,expected,255),('Fast reader allP',ptr,flags,virtual,y)
                assert D.projection(m)==before and (m[0x1fe],m[0x1ff])==(255,0x7e)
                assert not m.low_maps and not m.a_maps
                costs[c.processorCycles]+=1;count+=1
    return dict(passed=True,cases=count,all256P=True,physical_flags='CZIDVN; virtualB/U only excluded',
        positions=positions,cycles=dict(costs),header_all68_bytes_retained=True,full_effective_Y_carry=True,
        both7Fxx_and80xx_base_guards=True,source160_untouched=True,X_Y_live_stack_exact=True,no_mapper_writes=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=512);args=ap.parse_args();assert 1<=args.calls<=1024
    p=program();paths=[__file__,Base.__file__,Base.Layout.__file__,D.__file__,Joint.__file__,p['source_path'],D.PLAN]
    bindings={Path(path).resolve().relative_to(ROOT).as_posix():H(Path(path).read_bytes())for path in paths}
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,central_edited=False,
        APIs=p['APIs'],pointer_ZP=POINTER_ZP,source_state=[0x7400,0x74a0],helpers=[0x74a0,0x74a4],
        existing_E_bridge_borrow=[0xde,0xec],borrowed03_04=[3,4],host_tracks=p['host_tracks'],bindings=bindings,
        IRQ_clone=dict(bytes=68,SHA256=H(p['fixed_irq']),source_bank=126,CPU=[0x8000,0x8044],target_bank=49),
        displaced_original_head=dict(bytes=68,CPU=p['symbols']['DwOriginalHead'],SHA256=H(p['source_payload'][:68])),
        assembled={name:dict(bytes=len(blob),SHA256=H(blob))for name,blob in p['images'].items()},
        raw49=dict(bytes=len(p['raw49']),SHA256=H(p['raw49'])),raw50=dict(bytes=len(p['raw50']),SHA256=H(p['raw50'])),
        full_original16256B_retained=True,core_lifetime='5114=B1 and5115=B2 insideAPI;5114=FE before return; no source/mixer8000 helper calls.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['readers']=reader_flags(p);save();print('DW_DUAL_READERS_PASS',flush=True)
        q['status']=Base.status_flags(p);save();print('DW_DUAL_STATUS_PASS',flush=True)
        q['paired']=pairs(p,args.calls)
        for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest
        q['passed']=True;q['writer_stopped']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('DW_DUAL_CORE '+H(OUT.read_bytes())+' APIs='+json.dumps(p['APIs'],separators=(',',':')),flush=True)


if __name__=='__main__':main()
