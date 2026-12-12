"""Fast original TMNT mixer component, V2 roles; conditional source only.

Two temporary raw windows, literal280B C tail, original68B IRQ-displaced
prefix,14-cell ZP loan. No ROM/host/RAM/E110 grant or emulator output.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback

import relocate_tmnt_original_music_1211 as T
import propose_tmnt_music_roles_v2_1211 as Roles
import compose_kirby_smb3_host_1211 as Joint

ROOT,H=T.ROOT,T.H
OUT=ROOT/'build/tmnt-fast-mixer-1211/receipt.json'
SOURCE_SHA='0e041df40d71afb9524888304cce7df8596eab9b96c5e8eda57d17e6b1afba6d'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
ROLE_SHA='6a3ccebbb6df918622d9d1cc48b82eb8535febb5b18b706c0f67b7ce18c394cf'
ZP={at:0xde+at-0xe0 for at in range(0xe0,0xee)}


def one(body,before,after):
    assert body.count(before)==1,(before,body.count(before))
    return body.replace(before,after,1)


@lru_cache(None)
def program(tags=(0x80,0x81)):
    assert H(Path(T.__file__).read_bytes())==SOURCE_SHA
    _,raw,data,spec=T.original();old=T.build(data);body=old['source'];code=old['code'];s=Joint.symbols()
    assert not old['mapper']
    assert not any(r['mode']in('zpx','zpy')or r['mode']in('abs','abx','aby')and r['value']<0x100 for r in code.values())
    for at,native in ZP.items():body=body.replace(f'${T.private(at):04x}',f'${native:02x}')
    body=one(body,'\nTnRead'+f'{old["pointers"][0]:02X}:','\n.segment "TN_HELPERS"\nTnRead'+f'{old["pointers"][0]:02X}:')
    for ptr in old['pointers']:
        z=ZP[ptr]
        before='\n'.join((f'TnRead{ptr:02X}:',' php',f' lda ${z:02x}',' sta $03',f' lda ${z+1:02x}',' sta $04',
            ' lda ($03),y',' sta $74bc',' plp',' lda $74bc',' rts'))
        after='\n'.join((f'TnRead{ptr:02X}:',f' lda ${z+1:02x}',' eor #$80',f' bmi TnHead{ptr:02X}',f' beq TnHead{ptr:02X}',
            f' lda (${z:02x}),y',' rts',f'TnHead{ptr:02X}:',' php',' tya',' pha',' clc',f' adc ${z:02x}',' sta $03',
            f' lda ${z+1:02x}',' adc #0',' sta $04',' jsr TnReadEffective',' pla',' tay',' plp',' lda $74bc',' rts'))
        body=one(body,before,after)
    # All typed virtual targets have unique lowbytes within each table.
    # Preserve source A/P and X/Y; no linear index scan or new lookup page.
    for site,values in old['tables'].items():
        targets=sorted(set(values));assert len({v&255 for v in targets})==len(targets)
        before=[f'TnResolve{site:04X}:',' php',' pha',' txa',' pha',' ldx #0',f'TnFind{site:04X}:',
            f' lda ${ZP[0xe2]:02x}',f' cmp TnOldLo{site:04X},x',f' bne TnNext{site:04X}',
            f' lda ${ZP[0xe3]:02x}',f' cmp TnOldHi{site:04X},x',f' beq TnFound{site:04X}',
            f'TnNext{site:04X}:',' inx',f' cpx #{len(targets)}',f' bne TnFind{site:04X}',' brk',
            f'TnFound{site:04X}:',f' lda TnNewLo{site:04X},x',' sta $03',f' lda TnNewHi{site:04X},x',' sta $04',
            ' pla',' tax',' pla',' plp',' jmp ($0003)',f'TnOldLo{site:04X}:','.byte '+','.join(f'${v&255:02x}'for v in targets),
            f'TnOldHi{site:04X}:','.byte '+','.join(f'${v>>8:02x}'for v in targets),
            f'TnNewLo{site:04X}:','.byte '+','.join(f'<TnP{v:04X}'for v in targets),
            f'TnNewHi{site:04X}:','.byte '+','.join(f'>TnP{v:04X}'for v in targets)]
        after=[f'TnResolve{site:04X}:',' php',' pha',f' lda ${ZP[0xe2]:02x}']
        for target in targets:after += [f' cmp #${target&255:02x}',f' beq TnTarget{site:04X}_{target:04X}']
        after += [' brk']
        for target in targets:after += [f'TnTarget{site:04X}_{target:04X}:',' pla',' plp',f' jmp TnP{target:04X}']
        body=one(body,'\n'.join(before),'\n'.join(after))
    for pc,name,at,mode in old['writers']:
        assert name=='STA';suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        before='\n'.join((f'TnWrite{pc:04X}:',f' sta ${0x7500+at-0x4000:04x}{suffix}',' php',' pha',' lda #1',
            f' sta ${0x7520+at-0x4000:04x}{suffix}',' pla',' plp',' rts'))
        if pc==0xc008:
            assert at==0x4000 and mode=='aby'
            after='\n'.join((f'TnWrite{pc:04X}:',' php',' pha',' cpy #16',' bcs TnInitDmc',' pla',' sta GuestNativeApu,y',' pha',
                ' lda #1',' sta GuestNativeDirty,y',' jmp TnInitDone','TnInitDmc:',' cpy #18',' beq TnInitAddress',
                ' pla',' sta $4000,y',' pha',' jmp TnInitDone','TnInitAddress:',' pla',' pha',' clc',' adc #$f2',' sta $4012',
                'TnInitDone:',' pla',' plp',' rts'))
        elif at<0x4010:
            after='\n'.join((f'TnWrite{pc:04X}:',f' sta GuestNativeApu+{at-0x4000}{suffix}',' php',' pha',' lda #1',
                f' sta GuestNativeDirty+{at-0x4000}{suffix}',' pla',' plp',' rts'))
        elif at==0x4012:
            assert mode=='abs'
            after='\n'.join((f'TnWrite{pc:04X}:',' php',' pha',' clc',' adc #$f2',' sta $4012',' pla',' plp',' rts'))
        elif at==0x4015:
            assert mode=='abs'
            after='\n'.join((f'TnWrite{pc:04X}:',' php',' pha',' sta GuestNativeEnable',' lda GuestMixMask',' and #8',' ora GuestNativeEnable',
                ' sta GuestCombinedEnable',' sta $4015',' pla',' plp',' rts'))
        else:
            assert at in(0x4010,0x4011,0x4013)and mode=='abs'
            after=f'TnWrite{pc:04X}:\n sta ${at:04x}\n rts'
        body=one(body,before,after)
    for kind,entry in(('Init',0xc000),('Play',0x8644)):
        before='\n'.join((f'TnNative{kind}:',' php',' pha',' lda $03',' sta $74bd',' lda $04',' sta $74be',
            ' pla',' plp',f' jsr TnP{entry:04X}',' php',' pha',' lda $74bd',' sta $03',' lda $74be',' sta $04',' pla',' plp',' rts'))
        pre=[f' lda #${tags[0]:02x}',' sta $5114',f' lda #${tags[1]:02x}',' sta $5115'];post=[]
        for at,native in ZP.items():
            pre += [f' lda ${T.private(at):04x}',f' sta ${native:02x}']
            post += [f' lda ${native:02x}',f' sta ${T.private(at):04x}']
        after='\n'.join((f'TnNative{kind}:',' php',' pha',' lda $03',' sta $74bd',' lda $04',' sta $74be',*pre,
            ' pla',' plp',f' jsr TnP{entry:04X}',' php',' pha',*post,' lda #$fe',' sta $5114',
            ' lda $74bd',' sta $03',' lda $74be',' sta $04',' pla',' plp',' rts'))
        body=one(body,before,after)
    body+='''
TnReadEffective:
 lda $04
 cmp #$80
 bne TnReadDirect
 lda $03
 cmp #68
 bcs TnReadDirect
 tay
 lda TnOriginalHead,y
 sta $74bc
 rts
TnReadDirect:
 ldy #0
 lda ($03),y
 sta $74bc
 rts
TnNativePoll:
 php
 pha
 lda GuestNativeEnable
 and #16
 beq TnPollDone
 lda $4015
 and #16
 bne TnPollDone
 lda GuestNativeEnable
 and #15
 sta GuestNativeEnable
 lda GuestCombinedEnable
 and #15
 sta GuestCombinedEnable
TnPollDone:
 pla
 plp
 rts
TnOriginalHead:
 .byte '''+','.join(str(v)for v in data[:68])+'\n.segment "TN_TAIL"\nTnOriginalTail:\n .byte '+','.join(str(v)for v in data[0x4000:])+'\n'
    for pc,r in code.items():
        if r['name']not in('JSR','JMP')and r['mode']in('abs','abx','aby')and r['value']>=0x8000:
            assert r['value']>=0x8044,('Direct IRQ-prefix data read needs helper',hex(pc),r)
    fields={name:s[name]for name in('GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=T.assemble(Joint.declarations(fields)+body,{'TN_CORE':(0xd000,4096),'TN_HELPERS':(0xc200,0xcc13-0xc200),'TN_TAIL':(0xc000,280)})
    for key in('code','tables','indirect','pointers','writers','source_payload'):p[key]=old[key]
    parent=Joint.ROM.read_bytes();irq=parent[Joint.off(126,0x8000):Joint.off(126,0x8000)+68];assert H(irq)==IRQ_SHA
    p.update(source=body,tags=tags,fields=fields,fixed_irq=irq,raw_images=(irq+data[68:8192],data[8192:16384]),
        APIs={kind:p['symbols']['TnNative'+kind]for kind in('Init','Play','Poll')},role_plan=Roles.ROLES,
        source_path=T.original()[0],source_NSF=raw)
    assert p['images']['TN_TAIL']==data[0x4000:]
    assert p['images']['TN_HELPERS'][p['symbols']['TnOriginalHead']-0xc200:]==data[:68]
    assert data==data[:68]+p['raw_images'][0][68:]+p['raw_images'][1]+p['images']['TN_TAIL']
    return p


class Memory(T.Memory):
    def __init__(self,data,p,status=0):
        super().__init__(data);self.port=True;self.p=p;self.status=status;self.low=126;self.bank=p['tags'][1]
        self.low_maps=[];self.a_maps=[];self.io_reads=Counter();self.physical_APU=[];self.dirty_events=[];self.polling=False
        for name,pc in(('TN_CORE',0xd000),('TN_HELPERS',0xc200),('TN_TAIL',0xc000)):
            blob=p['images'][name];list.__setitem__(self,slice(pc,pc+len(blob)),blob)
    def __getitem__(self,at):
        if not isinstance(at,int):return list.__getitem__(self,at)
        self.reads.add(at)
        if at==0x4015:self.io_reads[at]+=1;return self.status
        if 0x8000<=at<0xa000:
            if self.low==126:assert at<0x8044;return self.p['fixed_irq'][at-0x8000]
            assert self.low==self.p['tags'][0]&127;return self.p['raw_images'][0][at-0x8000]
        if 0xa000<=at<0xc000:
            assert self.bank==self.p['tags'][1];return self.p['raw_images'][1][at-0xa000]
        s=self.p['fields'];allowed=at in(3,4,s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask'])or 0xde<=at<=0xeb or 0x100<=at<0x200 or 0x7400<=at<0x74c0
        allowed|=s['GuestNativeApu']<=at<s['GuestNativeApu']+16 or s['GuestNativeDirty']<=at<s['GuestNativeDirty']+16
        allowed|=any(pc<=at<pc+len(self.p['images'][name])for name,pc in(('TN_CORE',0xd000),('TN_HELPERS',0xc200),('TN_TAIL',0xc000)))
        assert allowed,('TMNT fast read domain',hex(self.current_pc),hex(at))
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        value&=255;s=self.p['fields'];self.writes.add(at)
        if at==0x5114:
            assert value in(self.p['tags'][0],0xfe);self.low=value&127;self.low_maps.append(value);return
        if at==0x5115:
            assert value==self.p['tags'][1];self.bank=value;self.a_maps.append(value);return
        if at in(s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask']):
            if at==s['GuestNativeEnable']and not self.polling:self.record(0x4015,value)
            return list.__setitem__(self,at,value)
        if s['GuestNativeApu']<=at<s['GuestNativeApu']+16:self.record(0x4000+at-s['GuestNativeApu'],value);return list.__setitem__(self,at,value)
        if s['GuestNativeDirty']<=at<s['GuestNativeDirty']+16:self.dirty_events.append((at-s['GuestNativeDirty'],value));return list.__setitem__(self,at,value)
        if 0x4000<=at<=0x4017:
            assert at in(0x4010,0x4011,0x4012,0x4013,0x4015)
            self.physical_APU.append((at,value))
            if at!=0x4015:self.record(at,(value-0xf2)&255 if at==0x4012 else value)
            return list.__setitem__(self,at,value)
        assert at in(3,4)or 0xde<=at<=0xeb or 0x100<=at<0x200 or 0x7400<=at<0x74c0,('TMNT fast write domain',hex(self.current_pc),hex(at))
        return list.__setitem__(self,at,value)


def fragment(m,p,entry,registers,stop=(0x7f00,255)):
    c=T.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p=registers;c.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
    for _ in range(1000):
        if(c.pc,c.sp)==stop:return c
        m.current_pc=c.pc;c.step()
    raise AssertionError(('TMNT finite fragment bound',hex(c.pc)))


def finite(data,p):
    m=Memory(data,p);dispatch=0;readers=0;writers=0;polls=0
    for site,targets in p['tables'].items():
        for target in targets:
            for flags in range(256):
                for at in T.STATE:list.__setitem__(m,T.private(at),(at*73+11)&255)
                for at,native in ZP.items():list.__setitem__(m,native,list.__getitem__(m,T.private(at)))
                m[ZP[0xe2]],m[ZP[0xe3]]=target&255,target>>8
                c=fragment(m,p,p['symbols'][f'TnP{site:04X}'],(0x35,0xa7,0x59,flags),(p['symbols'][f'TnP{target:04X}'],253))
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(0x35,0xa7,0x59,flags&0xcf,253)
                dispatch+=1
    positions=((0x8000,0),(0x8000,67),(0x8043,1),(0x7fff,1),(0x80ff,255),(0x9fff,1),(0xbfff,1),(0xc0ff,24),(0xc117,0))
    m.low=p['tags'][0]&127
    for ptr in p['pointers']:
        for flags in range(256):
            for virtual,y in positions:
                m[ZP[ptr]],m[ZP[ptr+1]]=virtual&255,virtual>>8;before=T.projected(m)
                c=fragment(m,p,p['symbols'][f'TnRead{ptr:02X}'],(0xa7,0x59,y,flags));value=data[virtual+y-0x8000]
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,0x59,y,(flags&0x4d)|(value&128)|(2 if value==0 else 0),255)
                assert T.projected(m)==before;readers+=1
    s=p['fields']
    for pc,name,at,mode in p['writers']:
        indices=range(20)if pc==0xc008 else range(16-(at-0x4000))if mode in('abx','aby')else(0,)
        for index in indices:
            for flags in range(256):
                for value in(0,11,15,16,31,127,255):
                    mask=(flags*37+value+index*53)&255;list.__setitem__(m,s['GuestMixMask'],mask)
                    m.events=[];m.physical_APU=[];m.dirty_events=[]
                    x=index if mode=='abx'else 0x59;y=index if mode=='aby'else 0x83;effective=at+(index if mode in('abx','aby')else 0)
                    c=fragment(m,p,p['symbols'][f'TnWrite{pc:04X}'],(value,x,y,flags))
                    assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,x,y,flags&0xcf,255)
                    assert m.events==[(effective,value)]
                    if effective<0x4010:assert not m.physical_APU and m.dirty_events==[(effective-0x4000,1)]
                    else:
                        hardware=(value+0xf2)&255 if effective==0x4012 else value|(mask&8)if effective==0x4015 else value
                        assert m.physical_APU==[(effective,hardware)]
                    writers+=1
    m.polling=True
    inputs=[(enable,status,0xa5,(enable|8))for enable in range(256)for status in range(256)]
    inputs += [(enable,status,flags,(extra&0xef)|(enable&16))for enable in(0,15,16,31,255)for status in(0,16)for flags in range(256)for extra in(0,15,128,255)]
    for enable,status,flags,combined in inputs:
        list.__setitem__(m,s['GuestNativeEnable'],enable);list.__setitem__(m,s['GuestCombinedEnable'],combined)
        m.status=status;m.events=[];m.physical_APU=[];m.io_reads.clear();m[3],m[4]=0xa7,0x59
        c=fragment(m,p,p['APIs']['Poll'],(0xa7,0x59,0x83,flags));ended=bool(enable&16)and not(status&16)
        assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(0xa7,0x59,0x83,flags&0xcf,255)
        assert m[s['GuestNativeEnable']]==(enable&15 if ended else enable)
        assert m[s['GuestCombinedEnable']]==(combined&15 if ended else combined)
        assert m.io_reads[0x4015]==bool(enable&16)and not m.events and not m.physical_APU and(m[3],m[4])==(0xa7,0x59)
        polls+=1
    return dict(passed=True,allP_typed_dispatch_cases=dispatch,allP_boundary_reader_cases=readers,allP_writer_cases=writers,
        status_DAC_cases=polls,all256_actual_status_and_enables=True,poll_preserves_AXYP_03_04_and_DAC=True,
        poll_no_hardware_write_or_sample_retrigger=True,source4011_busvalue_exact=True,reader_positions=positions,
        typed_dispatch_only=True,no_malformed_pointer_or_foreign_owner_grant=True)


def pairs(data,p,calls=256):
    rows=[];total=0;stores=0
    for song in sorted(set(Roles.ROLES.values())):
        old=T.Memory(data);new=Memory(data,p);new[3],new[4]=0xa7,0x59;cost=[]
        for tick in range(calls+1):
            list.__setitem__(new,p['fields']['GuestMixMask'],(0,8,15,255)[tick&3])
            a,_,_=T.call(old,0xc000 if not tick else 0x8644,song-1 if not tick else 0)
            b,_,_=T.call(new,p['APIs']['Init'if not tick else'Play'],song-1 if not tick else 0)
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('TMNT fast source AXYP',song,tick)
            assert T.projected(old)==T.projected(new)and old.events==new.events and old.apu==new.apu,('TMNT fast source state/APU',song,tick)
            assert(new[3],new[4])==(0xa7,0x59)and new.low==126
            total+=1;stores+=len(old.events)
            if tick:cost.append((a.processorCycles,b.processorCycles))
        row=dict(song=song,play_calls=calls,source_peak=max(a for a,b in cost),fast_peak=max(b for a,b in cost),
            fast_mean=sum(b for a,b in cost)/calls,all188_source_RAM_AXYP_SP_logical_APU_exact=True,borrowed03_04_restored=True,
            only_three_maps_per_API=True)
        assert new.low_maps==[v for _ in range(calls+1)for v in(p['tags'][0],0xfe)]and new.a_maps==[p['tags'][1]]*(calls+1)
        rows.append(row);print('TMNT_FAST_PAIR '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,paired_calls=total,ordered_APU_stores=stores,rows=rows)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,host_qualified=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        role=ROOT/'build/tmnt-music-roles-v2-1211/receipt.json';assert H(role.read_bytes())==ROLE_SHA
        path,raw,data,_=T.original();p=program()
        q['assembled']={name:dict(bytes=len(blob),SHA256=H(blob))for name,blob in p['images'].items()}
        q['APIs']=p['APIs'];q['role_plan']=Roles.ROLES;q['state']=dict(source188=True,canonical=[0x7400,0x74bc],helpers=[0x74bc,0x74c0],loan=[0xde,0xec],borrowed03_04=True)
        q['storage']=dict(full16664B_payload_retained=True,raw_windows=[8192,8192],literal_C_tail=280,literal_displaced_head=68,
            core_and_helpers_bytes=sum(len(p['images'][name])for name in('TN_CORE','TN_HELPERS')),
            total_before_host_with129B_E_duplicate=16384+sum(len(b)for b in p['images'].values())+129,
            proposed_DMC_overlay=[0xfcc0,0xfd41],tags_fixture_only=p['tags'])
        save();print('TMNT_FAST_LINK '+json.dumps(q['assembled'],separators=(',',':')),flush=True)
        q['finite']=finite(data,p);save();print('TMNT_FAST_FINITE_PASS',flush=True)
        q['paired']=pairs(data,p);save()
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(T.__file__),Path(Roles.__file__),Path(Joint.__file__),role,path,T.PLAN)}
        q['scope']='Actualsource algorithm/score and real mixer fields, finite readers/typeddispatch/writers/localstatus-DAC, V2role prefixes. No central typedowner/Epublisher/ISR/NMI/native/fulltune-waveform or physicalgrant.'
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('TMNT_FAST_MIXER_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
