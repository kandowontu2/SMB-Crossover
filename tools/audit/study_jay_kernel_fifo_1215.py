"""Private FIFO child of the frozen compact Jay header. No native hook/install.

The producer uses only the existing FIFO, context cursor, and 1280-byte mount.
Its $0146 publication assumes the exact Mode1 Jay/Steve producer and no $81
reload marker. Real NMI CHR/t/v/latch/scroll restoration remains unqualified.
"""
from pathlib import Path
from hashlib import sha256
import argparse, inspect, json
from unittest.mock import patch
import study_jay_kernel_space_1215 as Base
import study_jay_fifo_transport_1215 as Protocol

H=lambda b:sha256(b).hexdigest()
BASE_SHA256='60250ff8e295cf64b274e7eb7f24f118d9209491f77af8d87410e531f4170949'
PROTOCOL_SHA256='bcb79e9f06ba7df58f8f2f22863fba66bddf62cd41c703fc1be9652678aa75ee'
COUNT,LOW,HIGH,PAGE,LIMIT=0xbfc0,0xbfc4,0xbfc5,0xbfc6,0xbfc9

CONSUMER='''ReadByte:
Wait:
 lda $bfc0
 bne Ready
 php
WaitCall:
 jsr Yield
 plp
 jmp Wait
Ready:
Read:
 lda $bd00
 dec Read+1
 dec $bfc0
 ora #0
 rts
'''

PUMP='''Yield:
 jmp ColdSuspend
Pump:
 lda $bfc0
 bne Blocked
 lda $bfc6
 beq Blocked
 cmp #10
 bcc PumpActive
Blocked:
 rts
PumpActive:
 cmp #9
 bne FullQuantum
 lda $bfc5
 cmp #3
 bne FullQuantum
 lda #251
 sec
 sbc $bfc4
 beq Blocked
 cmp #64
 bcc Chosen
FullQuantum:
 lda #64
Chosen:
 sta $bfc9
 txa
 pha
 jsr MapInput
 ldx $bfc9
 dex
PumpCopy:
 lda $2007
 sta $bd00,x
 dex
 bpl PumpCopy
 lda $bfc4
 clc
 adc $bfc9
 sta $bfc4
 bcc SamePage
 inc $bfc5
 lda $bfc5
 and #3
 sta $bfc5
 bne SamePage
 inc $bfc6
 lda $bfc6
 cmp #9
 bne SamePage
 lda #192
 sta $bfc4
SamePage:
 ldx $bfc9
 dex
 stx Read+1
 inx
PublishReload:
 stx $0146
PublishCount:
 stx $bfc0
PumpDone:
 pla
 tax
 rts
ColdSuspend:
'''


def adapt(function,changes,extra=None):
    source=inspect.getsource(function)
    for old,new in changes:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    scope=dict(vars(Base));scope.update(extra or {})
    exec(compile(source,str(Path(__file__))+'::'+function.__name__,'exec'),scope)
    return scope[function.__name__]


def program(old,quantum=64):
    assert quantum in(16,32,64)
    assert H(Path(Base.__file__).read_bytes())==BASE_SHA256
    assert H(Path(Protocol.__file__).read_bytes())==PROTOCOL_SHA256
    main=Base.MAIN
    raw_reader=main.split('ReadByte:\n',1)[1].split('MapInput:\n',1)[0]
    main=main.replace('ReadByte:\n'+raw_reader,CONSUMER)
    for before,after in (
        (' sty InputHigh',' sty $bfc5'),
        (' sta $07\n lda DirectRows+2,x',' sta $bfc6\n lda DirectRows+2,x'),
        (' sta $0a\n beq DirectZero',' sta $bfc4\n beq DirectZero'),
        ('Suspend:\n jsr Yield','Suspend:\n sty $bfc6\n jsr Yield'),
        ('ContinueCold:\n jmp DirectNext','ContinueCold:\n jmp DirectNext\nSynchronous:\n lda #0\n sta WaitCall+1\n jmp ContinueCold'),
        (' lda $bfcb\n beq ContinueCold',' lda $bfcb\n beq Synchronous'),
        (' lda #0\n sta $07\n sta BitsLeft',' lda #0\nInitInput:\n sta $bfc6\n sta BitsLeft'),
        (' sta $0a\n sta Value',' sta $bfc4\n sta $bfc0\n sta Read+1\n sta Value'),
        (' tay\n inc $07\n lda #1\n sta InputHigh\n jsr MapInput',' tay\n lda #1\n sta $bfc5\nPublishInput:\n sta $bfc6'),
        ('MapInput:\n txa\n pha\n ldx $07','MapInput:\n ldx $bfc6'),
        (' lda InputHigh\n ora #12',' lda $bfc5\n ora #12'),
        (' lda $0a\n sta $2006',' lda $bfc4\n sta $2006'),
        (' lda $2007\n pla\n tax\n rts\nPutByte:',' lda $2007\n rts\nPutByte:'),
        ('Complete:\n bcc ReturnCold\n lda #128\n sta $bfcb\nReturnCold:\n lda #2\n jsr SetC\nReturnInstruction:\n rts',
         'Complete:\n lda $bfcb\n ror a\n sta $bfcb\n asl a\nReturnCold:\n lda #2\nReturnInstruction:\n jmp SetC'),
    ):
        assert main.count(before)==1,before
        main=main.replace(before,after)
    decode='''DecodeDestination:
 pha
 and #31
 ora #192
 sta $04
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
'''
    body=decode.split('DecodeDestination:\n',1)[1]+' jsr SetC\n'
    assert main.count(body)==2
    main=main.replace(body,' jsr DecodeDestination\n')
    context=Base.CONTEXT.replace('Yield:\n',PUMP.replace('#64',f'#{quantum}'))
    assert context.count(' dec $bfcb\n jmp Failed')==1
    context=context.replace(' dec $bfcb\n jmp Failed',' inc $bfcb\n jmp Failed')
    make=adapt(Base.program,[
        ("' nop\\n'*155","' nop\\n'*154"),
        ('ComparePass=labels[\'BootstrapState\']+2,InputHigh=data_origin','ComparePass=labels[\'BootstrapState\']+2,InputHigh=0xbfc5'),
        ('DirectRows=data_origin+1,SourceLow=data_origin+19,SourceHigh=data_origin+35','DirectRows=data_origin,SourceLow=data_origin+18,SourceHigh=data_origin+34'),
        ('Blocks=data_origin+51,Expected=data_origin+139','Blocks=data_origin+50,Expected=data_origin+138'),
        ('data=bytes(1)+bytes(compact_direct)','data=bytes(compact_direct)'),
        ('len(data)==155','len(data)==154'),
        ('code[at:at+155]=data','code[at:at+154]=data'),
        ('code=len(code)-158','code=len(code)-160'),
        ("prefix=resume+set_c+'BootstrapState:\\n nop\\n nop\\n nop\\n'", "prefix=decode+set_c+'BootstrapState:\\n nop\\n nop\\n nop\\n nop\\n nop\\n nop\\n'"),
        ("+'Yield:\\n'+context_tail+copier", "+resume+'Yield:\\n'+context_tail+copier"),
        ("labels['BootstrapState']==0xb84d", "labels['BootstrapState']==0xb84a"),
    ],dict(MAIN=main,CONTEXT=context,decode=decode))
    head,labels,fit=make(old)
    assert labels['Pump']==labels['Yield']+3
    assert labels['Pump']>>8==labels['Yield']>>8,('Low-only fallback target',labels)
    head=bytearray(head)
    where=labels['Synchronous']-0xb800
    assert head[where:where+2]==b'\xa9\x00'
    head[where+1]=labels['Pump']&255
    fit.update(consumer_bytes=labels['MapInput']-labels['ReadByte'],
        pump_bytes=labels['ColdSuspend']-labels['Pump'],shared_absolute_map_bytes=labels['PutByte']-labels['MapInput'],
        context_bytes=162,pump_never_uses_Y=True,consumer_PHP_PLP_preserves_sync_fallback_C=True,
        shared_destination_decode_bytes=13,decode_additional_stack_bytes=2,
        failure_job_cleanup='Initial2->3 then Complete(3,C0)->1; failure(1,C0)->0; success(1,C1)->128; C restored',
        source_phase='Page0 invalid; only1..9 valid; direct rows10..15 invalid; Page1 published last',
        native_reload='STX0146 with positive Limit1..64 before Count-last; exact Mode1/no81 producer only')
    return bytes(head),labels,fit


def prototype(raw):
    make=adapt(Base.prototype,[
        ("b'Jay compact header source1215\\0'","b'Jay compact FIFO child1215\\0'"),
    ],dict(program=program))
    return make(raw)


def save(output,result):
    output.mkdir(parents=True,exist_ok=True)
    path=output/'receipt.json'
    old=json.loads(path.read_bytes())if path.exists()else {}
    old['FIFO_child']=result
    path.write_text(json.dumps(old,separators=(',',':'))+'\n')


def layout(output):
    raw=Base.P.Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,source_only=True,layout_only=True,qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        compact_base_source_SHA256=BASE_SHA256,protocol_source_SHA256=PROTOCOL_SHA256,
        fit=info['fit'],labels=info['labels'],packet_used=10043,packet_spare=5,
        scope='Private byte layout only. No native NMI hook, visible read/CHR/PPU restoration or installation qualification.')
    save(output,q)
    print('JAY_FIFO_LAYOUT',json.dumps(info['fit'],separators=(',',':')),flush=True)
    return q


def units(output):
    raw=Base.P.Inputs.current();image,info=prototype(raw)
    _,old=Base.P.prototype(raw,quotas=(225,98))
    header=old['header'];rows=[]
    for quantum in(16,32,64):
        code,labels,fit=program(header,quantum)
        labels['ReadFifo']=labels['ReadByte']
        labels['MapLo'],labels['MapHi']=labels['SourceLow'],labels['SourceHigh']
        def emitted(*_):return code,labels
        with patch.object(Protocol,'program',emitted),patch.object(Protocol,'YIELD',labels['Yield']):
            for schedule in('interleaved','only_after_yield'):
                row=Protocol.verify(image,header,info['encoded'],quantum,schedule)
                row.update(consumer_bytes=fit['consumer_bytes'],producer_bytes=fit['pump_bytes'],
                    shared_map_bytes=41,code_and_mapping_bytes=len(code))
                rows.append(row)
    code,labels,fit=program(header)
    bus=Protocol.Bus(image)
    bus[0xb800:0xb800+len(code)]=code
    cpu=Protocol.MPU(memory=bus);cpu.sp=0xbe
    cpu.a=0;cpu.pc=labels['InitInput']
    bus[LOW],bus[HIGH],bus[PAGE],bus[COUNT]=201,3,15,23
    bus[labels['Read']+1]=137
    stages=[]
    while True:
        before=len(bus.source_reads)
        Protocol.invoke(cpu,labels['Pump'],True)
        assert len(bus.source_reads)==before,'Source read before publish-last page'
        stages.append(cpu.pc)
        if cpu.pc==labels['PublishInput']:
            assert (bus[LOW],bus[HIGH],bus[COUNT],bus[labels['Read']+1])==(0,1,0,0)
            cpu.step()
            assert bus[PAGE]==1
            break
        cpu.step()
        assert len(stages)<24
    Protocol.invoke(cpu,labels['Pump'],True)
    assert (bus[PAGE],bus[HIGH],bus[LOW],bus[COUNT],bus[labels['Read']+1])==(1,1,64,64,63)
    assert bus[0x146]==64
    # The actual fallback executes Pump through the consumer's PHP/PLP JSR,
    # with no modeled interrupt register restoration around that direct call.
    bus=Protocol.Bus(image);bus[0xb800:0xb800+len(code)]=code
    bus[LOW],bus[HIGH],bus[PAGE]=0,1,1
    bus[labels['WaitCall']+1]=labels['Pump']&255
    cpu=Protocol.MPU(memory=bus);cpu.sp=0xbe
    result=bytearray();minimum=cpu.sp
    for index in range(len(info['encoded'])):
        cpu.a=91;cpu.x=index&255;cpu.y=(index*3)&255
        cpu.p=0x34|(index&1)
        saved=(cpu.x,cpu.y,cpu.sp,cpu.p&0x41)
        bus[0x4200:0x4203]=[0x20,labels['ReadByte']&255,labels['ReadByte']>>8]
        cpu.pc=0x4200;steps=0;inside=False
        while cpu.pc!=0x4203:
            if cpu.pc==labels['Pump']:inside=True
            bus.in_nmi=inside
            if cpu.pc==labels['PublishReload']:assert bus[0x146]!=0x81
            cpu.step();minimum=min(minimum,cpu.sp);steps+=1
            if cpu.pc==labels['WaitCall']+3:inside=False
            assert steps<1400
        assert (cpu.x,cpu.y,cpu.sp,cpu.p&0x41)==saved
        assert (cpu.p&0x82)==((cpu.a&0x80)|(2 if cpu.a==0 else 0))
        result.append(cpu.a)
    bus.in_nmi=False
    assert result==info['encoded'] and bus[COUNT]==0
    assert (bus[PAGE],bus[HIGH],bus[LOW])==(9,3,251)
    cleanup_cases=0
    for job in range(256):
        for carry in(0,1):
            cpu.x,cpu.y,cpu.p=173,62,0x70|carry
            bus[0xbfcb]=job
            Protocol.invoke(cpu,labels['Complete'],False)
            assert bus[0xbfcb]==((carry<<7)|(job>>1)) and cpu.p&1==carry
            assert cpu.p&0x40
            cleanup_cases+=1
    q=layout(output)
    q.update(layout_only=False,protocol_cases=rows,
        phase_init=dict(instruction_cuts=stages,no_PPU_read_before_page_publish=True,
            low_high_count_read_operand_initialized_before_page1=True),
        synchronous_fallback=dict(bytes=len(result),SHA256=H(result),minimum_SP=minimum,
            no_external_NMI_register_restore=True,C_V_X_Y_SP_preserved=True,Z_N_match_return_byte=True),
        cleanup_byte_cases=cleanup_cases)
    save(output,q)
    print('JAY_FIFO_UNITS',len(rows),len(result),max(row['max_producer_CPU']for row in rows),flush=True)
    return q


def source_run(image,info,name,variant=None,*,logical_service=False):
    """Genuine constructor/coroutine stacks, with an explicit producer model."""
    S=Base.P.Inputs.S;bus_type=S.Bus
    stats=dict(calls=0,CPU=0,PPU_reads=0,minimum_SP=255,first_native_access={})
    class Bus(bus_type):
        watching=False
        def observe(self,address,kind):
            if self.watching and isinstance(address,int) and address in(7,10) and address not in self.first_access:
                self.first_access[address]=[kind,self.jay_point]
        def __getitem__(self,address):
            self.observe(address,'read')
            return super().__getitem__(address)
        def __setitem__(self,address,value):
            self.observe(address,'write')
            return super().__setitem__(address,value)
    def watch(m):
        m.watching=True;m.first_access={}
    def service(main):
        if not logical_service:return
        m=main.memory
        assert m[0x771]==1 and m[0x6002]==16 and m[0x730b]&96 in(32,64)
        assert m.rawtags[1]==1
        live=bytes(m[0x101+main.sp:0x200]);zp=bytes(m[3:11]);smc=bytes(m[0x15a:0x17b])
        cpu=Protocol.MPU(memory=m);cpu.pc=info['labels']['Pump']
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=main.a,main.x,main.y,main.p,main.sp
        cpu.stPushWord(0x5aff)
        reads=m.ppu_reads
        while cpu.pc!=0x5b00:
            if cpu.pc==info['labels']['PublishReload']:assert m[0x146]!=0x81
            cpu.step();stats['minimum_SP']=min(stats['minimum_SP'],cpu.sp)
            assert cpu.processorCycles<3000
        assert cpu.sp==main.sp and (cpu.x,cpu.y)==(main.x,main.y)
        assert live==bytes(m[0x101+main.sp:0x200]) and zp==bytes(m[3:11]) and smc==bytes(m[0x15a:0x17b])
        stats['calls']+=1;stats['CPU']+=cpu.processorCycles;stats['PPU_reads']+=m.ppu_reads-reads
        m.jay_cycles+=cpu.processorCycles
    run=adapt(Base.source_run,[
        ("if self.pc==labels['Entry']:m.jay_active=True", "if self.pc==labels['Resume']:service(self)\n                    if self.pc==labels['Entry']:m.jay_active=True"),
        ('m.jay_active=False;m.jay_after=True', 'm.jay_active=False;m.jay_after=True\n                            watch(m)'),
    ],dict(service=service,watch=watch))
    with patch.object(S,'Bus',Bus):
        memory,result=run(image,info['labels'],name,variant,info.get('header'))
    stats['first_native_access']=getattr(memory,'first_access',{})
    result['producer_fixture']=stats
    return memory,result


def whole(output):
    raw=Base.P.Inputs.current();image,info=prototype(raw)
    original,parent=Base.prototype(raw)
    q=units(output);q['constructors']=[]
    for name,variant in [('JAY MCCRAY',{0x76e:1}),('STEVE HERMANN',{0x757:1}),
                         ('JAY MCCRAY',None),('STEVE HERMANN',None)]:
        a,before=source_run(original,parent,name,variant)
        b,after=source_run(image,info,name,variant,logical_service=variant is None)
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
            b.ram[bank][0x1fe0:0x1ff0]=parent['cookie']
        differences=[(bank,i,x,y)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y and not(bank==1 and 0x1800<=i<0x1fe0)]
        exceptions=dict(WRAM=[],native=[])
        if variant is None:
            delta=after['quanta']-before['quanta']
            assert b[0x0e]==(a[0x0e]+delta)&255
            for bank,i,x,y in differences:
                assert (bank,i)in((2,0x34),(2,0xd1)) and (x,y)==(a[0x0e],b[0x0e]),differences
            exceptions['WRAM']=differences
            exceptions['elapsed_genuine_Main_quanta']=delta
        else:assert not differences,differences[:32]
        native=[(i,list.__getitem__(a,i),list.__getitem__(b,i))for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        if variant is None:
            tail=[row for row in native if row[0]!=0x0e]
            if tail:
                assert [a[i]for i in(0x4ae,0x4af)]==[b[i]for i in(0x4ae,0x4af)]==[0,0]
                assert all(0x4b0<=i<0x503 for i,_,_ in tail),tail
            exceptions['native']=native
            exceptions['scope']='Only exact FrameCounter-following Epoch/DropSourceClock and inactive VRAM1 bytes past a zero offset/head. No blanket native normalization.'
        else:assert not native,native[:32]
        assert (a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert [v['AXYP_SP'][:5]for v in before['public_return']]==[v['AXYP_SP'][:5]for v in after['public_return']]
        assert before['output_SHA256']==after['output_SHA256']==H(info['decoded'])
        assert all(kind=='write' for kind,_ in after['producer_fixture']['first_native_access'].values())
        q['constructors'].append(dict(name=name,variant=variant,parent=before,candidate=after,
            native_initialized_8WRAM_PPU_CHR_maps_public_AXYP_SP_match_except_explicit_scoped_deltas=True,
            explicit_scoped_deltas=exceptions))
        save(output,q)
        print('JAY_FIFO_CONSTRUCTOR',name,variant,after['quanta'],after['producer_fixture'],flush=True)
    q['actual_fallback_and_logically_serviced_pending_constructors']=True
    q['scope']='Genuine menu/cold/fallback/coroutine/first4Main. Pending producer is an explicit logical callback before real Resume; its modeled ISR return frame is not native NMI qualification. Synchronous fallback uses the actual patched WaitCall and no callback. No visible/raster/CHR t/v/latch restoration or install qualification.'
    save(output,q)
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--units',action='store_true');ap.add_argument('--whole',action='store_true');a=ap.parse_args()
    whole(a.output)if a.whole else units(a.output)if a.units else layout(a.output)
