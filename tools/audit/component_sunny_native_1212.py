"""Authentic Sunny standalone MMC5 music component; no host or ROM writer.

Retain virtual source pointers/state. A single admitted score image is visible
at A000 while its original virtual window remains 8000 in source fields.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import re
import sys
import traceback
from py65.disassembler import Disassembler
from verify_native_relocation import NesMPU
import study_sunny_native_driver_1212 as Source
import study_sunny_component_closure_1212 as Closure
import component_ryu_real_mixer_1211 as Mixer

ROOT=Source.ROOT
H=Mixer.H
OUT=ROOT/'build/sunny-native-component-1212/receipt.json'
STATE=0x7400
ZP={0x1b:0xde,0x1c:0xdf,0x1d:0xe0}
SCRATCH={0x42:0x74f0,0x43:0x74f1,0x44:0x74f2,0x4c:0x74f3,0x2a:0x74f4,0x40:0x74f5,0x2b:0x74f8,0x41:0x74f9}
SCORE_TAG=0x74f6
RAW_BASE=0xc000
SLOTS={'SY_RAW':(RAW_BASE,676),'SY_HELPERS':(0xc2a4,0xcd17-0xc2a4),'SY_CORE':(0xcd17,0xe000-0xcd17)}


def private(at):
    if 0x100<=at<0x1c8:return STATE+at-0x100
    if 0x300<=at<0x31f:return STATE+0xd0+at-0x300
    if at in SCRATCH:return SCRATCH[at]
    if at in ZP:return ZP[at]
    raise AssertionError(('Unadmitted RAM field',hex(at)))


@lru_cache(None)
def inputs():
    raw=Source.ROM_PATH.read_bytes();assert H(raw)==Source.EXPECTED_ROM_SHA
    path=ROOT/'build/sunny-component-closure-1212/receipt.json';data=path.read_bytes();q=json.loads(data)
    assert q['passed']and not q['complete_song_data']['dpcm_payload_needed']
    assert H(Path(Closure.__file__).read_bytes())==q['source_SHA256']
    m=[0]*65536
    for bank,base in((61,0xa000),(62,0xc000),(63,0xe000)):m[base:base+8192]=raw[16+bank*8192:16+(bank+1)*8192]
    d=Disassembler(NesMPU(memory=m));code={}
    for span in q['code_closure']['executed_code_ranges']['61']:
        pc=int(span['start'],16);end=int(span['end'],16)+1
        while pc<end:
            length,text=d.instruction_at(pc);op,mode=NesMPU.disassemble[m[pc]]
            value=m[pc+1]if length==2 else m[pc+1]+256*m[pc+2]if length==3 else None
            if mode=='rel':value=(pc+2+(value if value<128 else value-256))&65535
            code[pc]=dict(op=op,mode=mode,value=value,length=length,text=text);pc+=length
        assert pc==end
    assert sum(r['length']for r in code.values())==2339
    return raw,q,code,path,H(data)


def operand(value,mode):return '$%02x'%value if mode in('zpg','zpx','zpy')else'$%04x'%value


@lru_cache(None)
def component():
    raw,q,code,path,digest=inputs();original=raw[16+61*8192:16+62*8192]
    fields={k:Mixer.Joint.symbols()[k]for k in('GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    imports=dict(fields,SyScoreTag=SCORE_TAG,SyReadValue=0x74f7,**{'SyScratch%02X'%k:v for k,v in SCRATCH.items()})
    body=['.segment "SY_CORE"'];helpers=[];apu=[];reads=[];read_ops=set();pc=0xad17
    def rom_data(v):
        if 0xb700<=v<0xb9a4:return 'SyRawB700+%d'%(v-0xb700)
        assert v not in code,('ROM data aliases executable opcode',hex(v))
        return'SyD%04X'%v
    while pc<0xb9a4:
        if pc not in code:
            if not 0xb700<=pc<0xb9a4:body+=['SyD%04X:'%pc,'.byte %d'%original[pc-0xa000]]
            pc+=1;continue
        r=code[pc];op,mode,v=r['op'],r['mode'],r['value'];body+=['SyP%04X:'%pc]
        suffix=',x'if mode in('abx','zpx')else',y'if mode in('aby','zpy')else''
        if op in Closure.BRANCHES:text=op.lower()+' SyP%04X'%v
        elif op in('JMP','JSR'):
            assert mode=='abs'
            target='SyP%04X'%v if v in code else'SyBank'if v==0xf12c else None
            assert target,('Unknown external code edge',hex(pc),hex(v));text=op.lower()+' '+target
        elif mode in('imp','acc'):text=op.lower()+(' a'if mode=='acc'else'')
        elif mode=='imm':text=op.lower()+' #$%02x'%v
        elif mode=='iny':
            assert op in('LDA','CMP','AND','ORA','EOR','ADC','SBC')and v==0x1b,(pc,r)
            text='jsr SyRead'+(''if op=='LDA'else op);reads.append(pc);read_ops.add(op)
        elif mode in('abs','abx','aby')and 0x4000<=v<=0x4017 and op in('STA','STX','STY'):
            label='SyApu%04X'%pc;text='jsr '+label;apu.append((pc,op,v,mode))
            h=[label+':']
            if v<0x4010:
                h+=['php','pha']
                if op!='STA':h+=['txa'if op=='STX'else'tya']
                h+=['sta GuestNativeApu+%d%s'%(v-0x4000,suffix),'lda #1','sta GuestNativeDirty+%d%s'%(v-0x4000,suffix),'pla','plp','rts']
            elif v==0x4015:
                h+=['php','pha']
                if op!='STA':h+=['txa'if op=='STX'else'tya']
                h+=['sta GuestNativeEnable','lda GuestMixMask','and #8','ora GuestNativeEnable','sta GuestCombinedEnable','sta $4015','pla','plp','rts']
            else:h+=[op.lower()+' $%04x%s'%(v,suffix),'rts']
            helpers+=h
        elif mode in('abs','abx','aby')and v>=0xa000:
            assert op in('LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY')and v<0xb9a4,(pc,r)
            text=op.lower()+' '+rom_data(v)+suffix
        elif v in ZP or v in SCRATCH or mode in('abs','abx','aby')and v<0x2000:
            mapped=private(v);text=op.lower()+' $%04x%s'%(mapped,suffix)
        else:
            assert mode in('abs','abx','aby')and 0x4000<=v<=0x4017,(pc,r)
            text=op.lower()+' $%04x%s'%(v,suffix)
        body+=[text+' ; source%04X'%pc];pc+=r['length']
    # Mapper helper's logical scratch and returned A/NZ are original. The
    # physical A tag comes from the selected, loader-authenticated score view.
    helper='''
.segment "SY_HELPERS"
SyBank:
sta SyScratch42
sta SyScratch44
lda #6
sta SyScratch43
sta SyScratch4C
lda SyScoreTag
sta $5115
lda SyScratch44
rts
SyRead:
lda $df
and #$20
bne SyReadCore
lda $de
sta $e1
lda $df
ora #$20
sta $e2
lda ($e1),y
rts
SyReadCore:
php
lda $de
sta $e1
lda $df
clc
adc #9
sta $e2
plp
lda ($e1),y
rts
'''
    for op in sorted(read_ops-{'LDA'}):
        helpers+=['SyRead'+op+':','pha','jsr SyRead','sta SyReadValue','pla',op.lower()+' SyReadValue','rts']
    source='\n'.join(body)+'\n'+helper+'\n'+'\n'.join(helpers)+'\n.segment "SY_RAW"\nSyRawB700:\n.byte '+','.join(str(v)for v in original[0x1700:0x19a4])+'\n'
    asm=Mixer.Joint.Kirby.V1.assemble;declarations=Mixer.Joint.declarations(imports)
    for i in range(128):
        try:p=asm(declarations+source,SLOTS);break
        except AssertionError as e:
            detail=e.args[0]if len(e.args)==1 else None
            if not isinstance(detail,tuple)or not isinstance(detail[0],dict)or detail[0].get('op')not in Closure.BRANCHES:raise
            row,delta=detail;lines=source.splitlines();at=row['line']-1-declarations.count('\n');label='SyLong%d'%i
            inverse=dict(BCC='bcs',BCS='bcc',BEQ='bne',BNE='beq',BMI='bpl',BPL='bmi',BVC='bvs',BVS='bvc')
            lines[at]=inverse[row['op']]+' '+label+'\njmp '+row['operand']+'\n'+label+':'
            source='\n'.join(lines)+'\n'
    else:raise AssertionError('Branch relaxation bound')
    s=p['symbols'];p.update(source=source,source_code=code,source_ROM_SHA256=Source.EXPECTED_ROM_SHA,
        fields=fields,APU_sites=apu,reader_sites=reads,slots=SLOTS,virtual_state_ranges=[[0x100,0x1c8],[0x300,0x31f]],
        private_state_ranges=[[STATE,STATE+200],[STATE+0xd0,STATE+0xef],[STATE+0xf0,STATE+0xfa]],
        source_ZP=ZP,private_scratch=SCRATCH,borrowed_native_ZP=list(range(0xde,0xe3)),score_tag=SCORE_TAG,
        APIs={name:s['SyP%04X'%pc]for name,pc in(('Init',0xad17),('PlaySong',0xadad),('Update',0xae69),('Stop',0xad6f))},
        closure_receipt_SHA256=digest,complete_data_bytes=q['complete_song_data']['expanded_unique_data_bytes'])
    assert len(p['images']['SY_RAW'])==676 and p['images']['SY_RAW'][-256:]==original[0x18a4:0x19a4]
    return p


class Original(Source.SunnyMemory):
    def __init__(self,raw,status=0):super().__init__(raw);self.events=[];self.status=status;self.status_reads=0
    def __getitem__(self,at):
        if isinstance(at,int)and at==0x4015:self.status_reads+=1;return self.status
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if isinstance(at,int)and 0x4000<=at<=0x4017:self.events.append((at,value&255))
        return super().__setitem__(at,value)


class Memory(list):
    def __init__(self,raw,p,bank,status=0,mask=0):
        super().__init__([0]*65536);self.raw=raw;self.p=p;self.bank=bank;self.status=status;self.tag=5;self.events=[];self.hardware=[];self.dirty=[];self.maps=[];self.C_reads=0
        self.C_domains=[(p['slots'][k][0],p['slots'][k][0]+len(v))for k,v in p['images'].items()]
        for name,blob in p['images'].items():
            at=p['slots'][name][0];list.__setitem__(self,slice(at,at+len(blob)),blob)
        list.__setitem__(self,p['score_tag'],5);list.__setitem__(self,p['fields']['GuestMixMask'],mask)
    def __getitem__(self,at):
        if not isinstance(at,int):return list.__getitem__(self,at)
        if 0xa000<=at<0xc000:
            assert self.tag in(5,6);return self.raw[16+self.bank*8192+at-0xa000]
        if 0xc000<=at<0xe000:
            assert any(a<=at<b for a,b in self.C_domains),('Undeclared C-window read',hex(at))
            self.C_reads+=1
        if at==0x4015:return self.status
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        if not isinstance(at,int):return list.__setitem__(self,at,value)
        value&=255;f=self.p['fields']
        if at==0x5115:assert value in(5,6);self.tag=value;self.maps.append(value);return
        if f['GuestNativeApu']<=at<f['GuestNativeApu']+16:self.events.append((0x4000+at-f['GuestNativeApu'],value))
        if f['GuestNativeDirty']<=at<f['GuestNativeDirty']+16:self.dirty.append((at-f['GuestNativeDirty'],value))
        if at==f['GuestNativeEnable']:self.events.append((0x4015,value))
        if 0x4000<=at<=0x4017:
            self.hardware.append((at,value))
            if at!=0x4015:self.events.append((at,value))
        return list.__setitem__(self,at,value)


def invoke(m,pc,a=None,x=None,y=None,flags=0x24):
    c=NesMPU(memory=m,pc=pc);c.a=0 if a is None else a;c.x=0 if x is None else x;c.y=0 if y is None else y;c.p=flags;c.sp=253;c.stPushWord(0x5afe)
    for _ in range(120000):
        if c.pc==0x5aff:break
        assert m[c.pc]!=0,('BRK',hex(c.pc));c.step()
    else:raise AssertionError(('API bound',hex(c.pc)))
    assert c.sp==253
    return c


def projection(m,relocated=False):
    get=lambda at:m[private(at)]if relocated else m[at]
    return bytes(get(at)for at in(*range(0x100,0x1c8),*range(0x300,0x31f),*ZP,*SCRATCH))


def pairs(p):
    raw,q,code,path,digest=inputs();context=Source.native_play_context();rows=[];total=0;intents=0
    for status in(0,16):
        for cue,(bank,index)in enumerate(zip(Source.CUE_BANKS,Source.CUE_INDICES)):
            old=Original(raw,status);old.regs[6]=bank;old.regs[7]=61;old._map_all();new=Memory(raw,p,bank,status,status>>1)
            for i,v in enumerate(context['ram']):list.__setitem__(old,0x100+i,v);list.__setitem__(new,private(0x100+i),v)
            for at,v in context['scratch'].items():list.__setitem__(old,at,v);list.__setitem__(new,private(at),v)
            costs=[];writes=0
            calls=[('Init',0xad17,128,0,128),('PlaySong',0xadad,index,0,0)]+[('Update',0xae69,None,None,None)]*512+[('Stop',0xad6f,None,None,None)]
            for tick,(kind,pc,a,x,y)in enumerate(calls):
                for at,value in((0x2a,bank),(0x40,index),(0x42,bank)):
                    list.__setitem__(old,at,value);list.__setitem__(new,private(at),value)
                old.events=[];new.events=[];new.hardware=[];new.dirty=[];new.maps=[]
                # Caller register continuity is part of the original API sequence.
                regs=(0,0,0,0x24)if tick==0 else previous
                xo=invoke(old,pc,regs[0]if a is None else a,regs[1]if x is None else x,regs[2]if y is None else y,regs[3])
                xn=invoke(new,p['APIs'][kind],regs[0]if a is None else a,regs[1]if x is None else x,regs[2]if y is None else y,regs[3])
                previous=(xo.a,xo.x,xo.y,xo.p)
                assert(xo.a,xo.x,xo.y,xo.p&0xcf,xo.sp)==(xn.a,xn.x,xn.y,xn.p&0xcf,xn.sp),('AXYP',cue,tick,kind,(xo.a,xo.x,xo.y,xo.p),(xn.a,xn.x,xn.y,xn.p))
                assert projection(old)==projection(new,True),('Fullstate',cue,tick,kind,[(i,a,b)for i,(a,b)in enumerate(zip(projection(old),projection(new,True)))if a!=b][:8])
                assert old.events==new.events,('Intents',cue,tick,kind,old.events,new.events)
                expected=[(at,v|(status>>1)&8 if at==0x4015 else v)for at,v in old.events if at>=0x4010]
                assert new.hardware==expected,('Physical DMC/enable',cue,tick,new.hardware,expected)
                assert all(v==1 for i,v in new.dirty)
                costs.append((xo.processorCycles,xn.processorCycles));writes+=len(old.events);total+=1
            rows.append(dict(cue=cue,bank=bank,index=index,status=status,updates=512,calls=len(calls),ordered_intents=writes,
                source_peak=max(a for a,b in costs),port_peak=max(b for a,b in costs),source_mean=sum(a for a,b in costs)/len(costs),port_mean=sum(b for a,b in costs)/len(costs),
                C_reads_inside_declared_images=new.C_reads))
            intents+=writes;print(json.dumps(rows[-1]),flush=True)
    return dict(passed=True,calls=total,rows=rows,ordered_APU_intents=intents,full231_RAM_3_source_ZP_8_wrapper_scratch_AXYP_SP_exact=True,
        virtual_pointers_unchanged=True,canonical_APU_shadow_dirty_and_physical4015_noise_mix=True,no_DMC_note_or_tick_omission=True,
        all_observed_C_window_reads_inside_declared_component_images=True,decoder_and_input_gaps_unread=True)


def finite(p):
    raw,q,code,path,digest=inputs();old=Original(raw);old.regs[6]=12;old.regs[7]=61;old._map_all();new=Memory(raw,p,12)
    counts=Counter()
    def run(memory,entry,registers,stop=0x5aff):
        c=NesMPU(memory=memory,pc=entry);c.a,c.x,c.y,c.p=registers;c.sp=253
        if stop==0x5aff:c.stPushWord(stop-1)
        for _ in range(1000):
            if c.pc==stop:break
            assert memory[c.pc]!=0,('Fragment BRK',hex(c.pc));c.step()
        else:raise AssertionError(('Fragment bound',hex(c.pc)))
        assert c.sp==253
        return c
    for pc,op,address,mode in p['APU_sites']:
        indices=range(16-(address-0x4000))if mode in('abx','aby')and address<0x4010 else(0,)
        for index in indices:
            for value in(0,15,16,31,128,244,255):
                for flags in range(256):
                    old.events=[];new.events=[];new.hardware=[];new.dirty=[]
                    mask=(flags*37+value+index*13)&255;list.__setitem__(new,p['fields']['GuestMixMask'],mask)
                    x=index if mode=='abx'else value if op=='STX'else 89;y=index if mode=='aby'else value if op=='STY'else 131
                    regs=(167 if op!='STA'else value,x,y,flags)
                    a=NesMPU(memory=old,pc=pc);a.a,a.x,a.y,a.p=regs;a.sp=253;a.step()
                    z=run(new,p['symbols']['SyApu%04X'%pc],regs)
                    assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                    assert old.events==new.events
                    assert new.hardware==[(at,v|(mask&8)if at==0x4015 else v)for at,v in old.events if at>=0x4010]
                    if address<0x4010:assert new.dirty==[(address-0x4000+index,1)]
                    counts['mixer_writer_allP']+=1
    old[0x7f00:0x7f03]=bytes.fromhex('b11b60')
    for ptr,ys in((0x8000,(0,1,127,255)),(0x80ff,(0,1,127,255)),(0x8fff,(0,1,127,255)),(0x9f00,(0,1,127,255)),
                   (0xb700,(0,1,127,255)),(0xb732,(0,1,127,255)),(0xb800,(0,1,127,255)),(0xb900,(0,1,63,127)),(0xb9a3,(0,))):
        for y in ys:
            for flags in range(256):
                list.__setitem__(old,0x1b,ptr&255);list.__setitem__(old,0x1c,ptr>>8)
                list.__setitem__(new,0xde,ptr&255);list.__setitem__(new,0xdf,ptr>>8)
                a=run(old,0x7f00,(167,89,y,flags));z=run(new,p['symbols']['SyRead'],(167,89,y,flags))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp),('Reader',ptr,y,flags)
                assert(new[0xde],new[0xdf])==(ptr&255,ptr>>8)
                counts['admitted_reader_allP']+=1
    for x in range(256):
        for flags in range(256):
            a=run(old,0xb8a0,(167,x,131,flags),0xb8a3)
            z=run(new,p['symbols']['SyPB8A0'],(167,x,131,flags),p['symbols']['SyPB8A3'])
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
            counts['full256X_lookup_allP']+=1
    for bank in(10,11,12,14,33):
        for tag in(5,6):
            for flags in range(256):
                list.__setitem__(new,p['score_tag'],tag)
                a=run(old,0xf12c,(bank,89,131,flags));z=run(new,p['symbols']['SyBank'],(bank,89,131,flags))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                assert all(old[k]==new[private(k)]for k in(0x42,0x43,0x44,0x4c))
                assert new.tag==tag
                counts['single_admitted_bank_mapper_allP']+=1
    return dict(passed=True,cases=dict(counts),source_AXYP_SP_all_physical_flags_and_virtual_pointers_exact=True,
        original_ordered_writes_shadow_dirty_and_all256_noise_masks_exact=True,
        boundary_scope='Complete X byte-domain for B8A4 table. Valid score-window and retained core-data reader classes; malformed source pointers outside admitted initialized data closure not claimed.')


def diagnose(p):
    raw,q,code,path,digest=inputs();context=Source.native_play_context();bank,index=11,1
    old=Original(raw);old.regs[6]=bank;old.regs[7]=61;old._map_all();new=Memory(raw,p,bank)
    for i,v in enumerate(context['ram']):list.__setitem__(old,0x100+i,v);list.__setitem__(new,private(0x100+i),v)
    for at,v in context['scratch'].items():list.__setitem__(old,at,v);list.__setitem__(new,private(at),v)
    calls=[('Init',0xad17,128,0,128),('PlaySong',0xadad,1,0,0)]+[('Update',0xae69,None,None,None)]*392
    reverse={p['symbols']['SyP%04X'%pc]:pc for pc in code};history=[]
    for tick,(kind,pc,a,x,y)in enumerate(calls):
        for at,v in((0x2a,bank),(0x40,index),(0x42,bank)):
            list.__setitem__(old,at,v);list.__setitem__(new,private(at),v)
        regs=(0,0,0,0x24)if tick==0 else previous
        args=(regs[0]if a is None else a,regs[1]if x is None else x,regs[2]if y is None else y,regs[3])
        if tick<393:
            xo=invoke(old,pc,*args);xn=invoke(new,p['APIs'][kind],*args);previous=(xo.a,xo.x,xo.y,xo.p)
            assert projection(old)==projection(new,True),tick
            continue
        xo=NesMPU(memory=old,pc=pc);xn=NesMPU(memory=new,pc=p['APIs'][kind])
        for c in(xo,xn):c.a,c.x,c.y,c.p=args;c.sp=253;c.stPushWord(0x5afe)
        for _ in range(10000):
            history.append([hex(xo.pc),code.get(xo.pc,{}).get('text'),xo.a,xo.x,xo.y,xo.p,list(old[0x1b:0x1e])]);history=history[-12:]
            assert reverse[xn.pc]==xo.pc
            assert(xo.a,xo.x,xo.y,xo.p&0xcf,xo.sp)==(xn.a,xn.x,xn.y,xn.p&0xcf,xn.sp),('BoundaryRegisters',history,(xn.a,xn.x,xn.y,xn.p,xn.sp))
            assert projection(old)==projection(new,True),('BoundaryState',history,[(i,a,b)for i,(a,b)in enumerate(zip(projection(old),projection(new,True)))if a!=b][:12])
            xo.step();xn.step()
            for cpu,m,points in((xo,old,code),(xn,new,reverse)):
                while cpu.pc not in points and cpu.pc!=0x5aff:cpu.step()
            if xo.pc==0x5aff:return dict(unexpected_full_pass=True)
    raise AssertionError('No diagnostic target')


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,host_changes=0,allocator_admission=False)
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(old['failure'])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        p=component();q.update(APIs=p['APIs'],images={k:dict(PC=SLOTS[k][0],bytes=len(v),SHA256=H(v))for k,v in p['images'].items()},
            core_bytes=sum(len(v)for v in p['images'].values()),physical_lookup_full256_retained=True,
            source_core_read_only_copy=[0xb700,0xb9a4],state=p['private_state_ranges'],borrowed_ZP=p['borrowed_native_ZP'],
            default_admitted_score_tag=5,source_RAM_extended_through031E=True,source_SFX_RAM_indexed_reads_retained_through01C7=True);save();print('SUNNY_COMPONENT_LINKED '+json.dumps(q['images']),flush=True)
        if '--diagnose'in sys.argv:q['diagnostic']=diagnose(p);save();return
        q['paired']=pairs(p);save()
        q['finite']=finite(p);save()
        raw,closure,code,path,digest=inputs()
        q.update(passed=True,bindings={str(v):H(Path(v).read_bytes())for v in(Path(__file__),Path(Source.__file__),Path(Closure.__file__),path,Source.NATIVE_API_RECEIPT,Source.ROM_PATH)},
            scope='Standalone original CFG, all256 indexed lookup bytes,14cues×512updates at both4015classes; all256P finite mapper/reader/mixer/lookup boundaries. Full source state/AXYP and ordered writes with real mixer projection. Five native ZP bytes still require public caller preservation; no host, IRQ, loader, retirement, physical bank admission, active original SFX request or native cadence claim.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_NATIVE_COMPONENT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
