"""Private late-decode early-display/reblank child. No native hook/install.

Early display is after raw direct transport, copy and font construction. Only
job1 may enable it; synchronous job0 continues all PPU reads while blanked.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_kernel_funding_1215 as G

H=lambda b:sha256(b).hexdigest()
PARENT_SOURCE='1c5dd5ce763cb68da29f0b35d0d641902f2bbebf86517964a2edbb3d25c6dc0d'

EARLY='''EarlyCheck:
 lda $bfcb
 beq EarlyDone
EarlyGate:
 lda $04af
 ora $0146
 bne EarlyDone
 ldx #16
 lda #248
EarlyHide:
 sta $01fc,x
 dex
 dex
 dex
 dex
 bne EarlyHide
EarlyEnable:
 stx $0775
EarlyDone:
'''

MAPPER_OLD='''MapInput:
 ldx $bfc6
 lda SourceHigh,x
 sta $5130
 lda SourceLow,x
 sta $5123
'''
MAPPER_NEW='''MapInput:
 ldx $bfc6
 lda SourceLow,x
 tax
 asl a
 lda #0
 rol a
 eor #1
 cpx #227
 bne PublishUpper
 lda #2
PublishUpper:
 sta $5130
 stx $5123
'''


def base_adapt(function,changes,extra=None):
    more=[
        ("' nop\\n'*152","' nop\\n'*137"),
        ('Blocks=data_origin+48,Expected=data_origin+136','Blocks=data_origin+33,Expected=data_origin+121'),
        ('source[1:16]+source[17:32]+bytes(compact_blocks)','source[1:16]+bytes(compact_blocks)'),
        ('len(data)==152','len(data)==137'),
        ('code[at:at+152]=data','code[at:at+137]=data'),
        ('code=len(code)-155','code=len(code)-140'),
        ("fields['SourceHigh']+16<=0xbc00","fields['SourceLow']+16<=0xbc00"),
    ]
    make=G.clone(G.base_adapt,[
        ('return F.adapt(function,[*changes,*more],extra)','return F.adapt(function,[*changes,*more,*early_more],extra)'),
    ],dict(early_more=more))
    return make(function,changes,extra)


def program(old,quantum=64):
    assert H(Path(G.__file__).read_bytes())==PARENT_SOURCE
    for low,high in zip(old[0x317:0x327],old[0x327:0x337]):
        assert high==(2 if low==227 else int(low<128)),(low,high)
    insertion='\n'+f'''    main=main.replace({MAPPER_OLD!r},{MAPPER_NEW!r})
    main=main.replace('PublishInput:\\n sta $bfc6\\n ldx #240\\nDictionary:',{'PublishInput:\n sta $bfc6\n'+EARLY+' ldx #240\nDictionary:'!r})
    main=main.replace(' sta $bfcb\\n asl a',' sta $bfcb\\n ora #1\\n sta $0775\\n asl a')
'''
    make=G.clone(G.program,[
        ('    pump=F.PUMP.replace(', '    inserted += early_insertion\n    pump=F.PUMP.replace('),
        ("assert head[labels['SourceHigh']-0xb800+index]==old[0x327+index]",
         "assert (2 if old[0x317+index]==227 else int(old[0x317+index]<128))==old[0x327+index]"),
    ],dict(base_adapt=base_adapt,early_insertion=insertion))
    head,labels,fit=make(old,quantum)
    labels['SourceHigh']=None
    fit.update(source_entries_1_to_15_literal=False,source_low_entries_1_to_15_literal=True,
        source_mapping_values_0_to_15_exact=True,retired_SourceHigh_bytes=15,
        derived_high_rule='low E3 ->2; all other typed lows ->NOT bit7(low); all16 prior values independently checked',
        shared_absolute_map_bytes=labels['PutByte']-labels['MapInput'],
        early_bytes=labels['EarlyDone']-labels['EarlyCheck'],early_payload_bytes=24,early_job_gate_bytes=5,
        early_phase='After Page1 publication and before dictionary X setup; direct/copy/font complete',
        reblank_bytes=5,EarlyShow=True,funding_only=False,
        early_only_job1_under_DecodeInit_0_or_1_contract=True)
    assert fit['early_bytes']==29 and fit['header_used']==1279
    return head,labels,fit


def prototype(raw):
    make=G.clone(G.prototype,[
        ('Jay FIFO funding source1215','Jay late early reblank1215'),
    ],dict(program=program))
    return make(raw)


def save(output,result):
    output.mkdir(parents=True,exist_ok=True)
    path=output/'receipt.json';old=json.loads(path.read_bytes())if path.exists()else {}
    old['FIFO_early_descendant']=result
    path.write_text(json.dumps(old,separators=(',',':'))+'\n')


def layout(output):
    raw=G.F.Base.P.Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,source_only=True,layout_only=True,qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        funding_parent_source_SHA256=PARENT_SOURCE,fit=info['fit'],labels=info['labels'],packet_used=10043,packet_spare=5,
        scope='Late source-only display admission and completion reblank. No native NMI, actual rendering/timing or installation qualification.')
    save(output,q)
    print('JAY_EARLY_LAYOUT',json.dumps(info['fit'],separators=(',',':')),flush=True)
    return q


def units(output):
    run=G.clone(G.units,extra=dict(program=program,prototype=prototype,layout=layout,save=save))
    q=run(output)
    raw=G.F.Base.P.Inputs.current();image,info=prototype(raw)
    _,old=G.F.Base.P.prototype(raw,quotas=(225,98))
    code,labels,fit=program(old['header'])
    bus=G.F.Protocol.Bus(image);bus[0xb800:0xb800+len(code)]=code
    bus[0x80c2:0x80c9]=G.NATIVE_SET_C
    cpu=G.F.Protocol.MPU(memory=bus);cpu.sp=0xbe
    mapping=[]
    for index in range(1,16):
        bus[G.F.LOW],bus[G.F.HIGH],bus[G.F.PAGE]=0,0,index
        bus[0x4100:0x4103]=[0x20,labels['MapInput']&255,labels['MapInput']>>8]
        cpu.pc=0x4100;cpu.x,cpu.y=139,77
        bus.in_nmi=True
        while cpu.pc!=0x4103:cpu.step()
        bus.in_nmi=False
        expected=old['header'][0x317+index]+256*old['header'][0x327+index]
        assert bus.bank==expected and bus.upper==0 and cpu.y==77 and cpu.sp==0xbe
        mapping.append([index,expected])
    early_cases=0;admitted=0
    for job in(0,1):
        for head in(0,1,255):
            for reload in(0,1,64,129):
                for flags in(0x30,0x31,0x70,0x71):
                    for x in(0,37,255):
                        bus[0xbfcb],bus[0x4af],bus[0x146],bus[0x775]=job,head,reload,1
                        initial=bytes((i*13+7)&255 for i in range(256))
                        bus[0x200:0x300]=initial
                        cpu.pc=labels['EarlyCheck'];cpu.x,cpu.y,cpu.p=x,93,flags
                        while cpu.pc!=labels['EarlyDone']:cpu.step()
                        enabled=job==1 and head==reload==0
                        expected=bytearray(initial)
                        if enabled:
                            for at in(0,4,8,12):expected[at]=248
                        assert bytes(bus[0x200:0x300])==expected
                        assert bus[0x775]==(0 if enabled else 1)
                        assert cpu.y==93 and cpu.x==(0 if enabled else x) and cpu.sp==0xbe
                        assert cpu.p&0x41==flags&0x41
                        early_cases+=1;admitted+=enabled
    reblank_cases=0
    for job in range(256):
        for carry in(0,1):
            bus[0xbfcb],bus[0x775]=job,42
            cpu.x,cpu.y,cpu.p=137,81,0x70|carry
            G.F.Protocol.invoke(cpu,labels['Complete'],False)
            expected=(carry<<7)|(job>>1)
            assert bus[0xbfcb]==expected and bus[0x775]==(expected|1)
            assert cpu.p&1==carry and cpu.p&0x40
            reblank_cases+=1
    q.update(layout_only=False,actual_mapper_indices=mapping,
        early_admission_matrix=dict(cases=early_cases,admitted=admitted,
            sync_job0_never_enables=True,Y_SP_C_V_preserved=True,only_four_OAM_Y_bytes_hidden=True),
        reblank_byte_cases=reblank_cases)
    for row in q['protocol_cases']:row['map_bytes']=15
    save(output,q)
    print('JAY_EARLY_UNITS',early_cases,reblank_cases,mapping,flush=True)
    return q


def observe_early(cpu,labels,proof):
    m=cpu.memory
    if cpu.pc==labels['Dictionary']:
        assert 240<=cpu.x<256
        proof['minimum_dictionary_X']=min(proof['minimum_dictionary_X'],cpu.x)
        proof['maximum_dictionary_X']=max(proof['maximum_dictionary_X'],cpu.x)
    if cpu.pc==labels['MountCopy'] and(cpu.x,cpu.y)==(12,32):
        assert (m[3],m[4])==(0xe0,0xd3)
        proof['indirect_mount_entries']+=1
    if cpu.pc==labels['EarlyCheck']:
        job=m.ram[1][0x1fcb]
        assert job in(0,1)
        proof.setdefault('early_checks',[]).append(dict(phase=m.ram[1][labels['ComparePass']&8191],
            job=job,head=m[0x4af],reload=m[0x146],disable=m[0x775],Y=cpu.y,
            frame=m[0x0e],admitted=False))
    if cpu.pc==labels['EarlyEnable']:
        row=proof['early_checks'][-1]
        assert row['job']==1 and row['head']==row['reload']==0 and cpu.x==0
        row['admitted']=True
    if cpu.pc==labels['EarlyDone']:
        row=proof['early_checks'][-1]
        assert cpu.y==row['Y']
        if row['job']==0:assert not row['admitted']
        row['disable_after']=m[0x775]


def source_run(image,info,name,variant=None,*,logical_service=False):
    if 'EarlyCheck' not in info['labels']:
        return G.source_run(image,info,name,variant,logical_service=logical_service)
    run=G.clone(G.source_run,[
        ('if m.rawtags[1]!=1:return','if m.rawtags[1]!=1:return\n        observe_early(cpu,labels,proof)'),
    ],dict(observe_early=observe_early))
    return run(image,info,name,variant,logical_service=logical_service)


def whole(output):
    run=G.clone(G.F.whole,extra=dict(prototype=prototype,units=units,source_run=source_run,save=save))
    q=run(output)
    for row in q['constructors']:
        checks=row['candidate']['funding_scope_proof'].get('early_checks',[])
        assert len(checks)==2 and [item['phase']for item in checks]==[0,1]
        if row['variant'] is not None:assert not any(item['admitted']for item in checks)
    save(output,q)
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--units',action='store_true');ap.add_argument('--whole',action='store_true');a=ap.parse_args()
    whole(a.output)if a.whole else units(a.output)if a.units else layout(a.output)
