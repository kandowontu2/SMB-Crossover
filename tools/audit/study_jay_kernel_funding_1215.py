"""Private funding descendant of the frozen 1272-byte Jay FIFO experiment.

No EarlyShow/native hook/install is composed. This source uses the existing
rawFE:$80C2 API, existing R0..7 context, and the same header/FIFO packet.
"""
from pathlib import Path
from hashlib import sha256
import inspect,json,argparse
from unittest.mock import patch
import study_jay_kernel_fifo_1215 as F

H=lambda b:sha256(b).hexdigest()
PARENT_SOURCE='66d3f6486ba002a72e7a8e916e15d0f6c0c881e37bace8e296566b072557a822'
NATIVE_SET_C=bytes.fromhex('8da17d8d165160')


def clone(function,changes=(),extra=None):
    source=inspect.getsource(function)
    for old,new in changes:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    scope=dict(function.__globals__);scope.update(extra or {})
    exec(compile(source,str(Path(__file__))+'::'+function.__name__,'exec'),scope)
    return scope[function.__name__]


def base_adapt(function,changes,extra=None):
    assert function is F.Base.program
    extra=dict(extra)
    extra['native_prefix']=extra['decode']+'''DestinationSetC:
 jmp $80c2
BootstrapState:
 nop
 nop
 nop
DirectFailure:
 jmp Failed
ReturnCold:
 lda #2
ReturnInstruction:
 bne DestinationSetC
'''
    more=[
        ("prefix=decode+set_c+'BootstrapState:\\n nop\\n nop\\n nop\\n nop\\n nop\\n nop\\n'",'prefix=native_prefix'),
        ("labels['BootstrapState']==0xb84a","labels['BootstrapState']==0xb846"),
        ("' nop\\n'*154","' nop\\n'*152"),
        ('SourceLow=data_origin+18,SourceHigh=data_origin+34','SourceLow=data_origin+17,SourceHigh=data_origin+32'),
        ('Blocks=data_origin+50,Expected=data_origin+138','Blocks=data_origin+48,Expected=data_origin+136'),
        ("**{name:state+i for i,name in enumerate(('BlockIndex','Flags','BitsLeft','Value',\n                'OffsetLow','OffsetHigh','MatchLeft'))},Dict=state+7,",
         'BlockIndex=state,Flags=0x0a,BitsLeft=state+1,Value=state+2,OffsetLow=state+3,OffsetHigh=state+4,MatchLeft=7,Dict=state+5,'),
        ('bytes(compact_direct)+source+bytes(compact_blocks)','bytes(compact_direct)+source[1:16]+source[17:32]+bytes(compact_blocks)'),
        ('len(data)==154','len(data)==152'),
        ('code[at:at+154]=data','code[at:at+152]=data'),
        ('code=len(code)-160','code=len(code)-155'),
        (' sta $d3e0,y\nMountCompare:\n cmp $d3e0,y',' sta ($03),y\nMountCompare:\n cmp ($03),y'),
        ("labels['MountFailure']-state==23","labels['MountFailure']-state==21"),
    ]
    return F.adapt(function,[*changes,*more],extra)


def program(old,quantum=64):
    assert H(Path(F.__file__).read_bytes())==PARENT_SOURCE
    inserted='''
    main=main.replace(' jsr SetC',' jsr $80c2')
    main=main.replace('ReturnCold:\\n lda #2\\nReturnInstruction:\\n jmp SetC\\n',' jmp ReturnCold\\n')
    main=main.replace(' beq DirectGood\\n jmp Failed\\nDirectGood:',' bne DirectFailure\\nDirectGood:')
    main=main.replace(' sta $d3bf,y',' sta ($03),y')
    main=main.replace(' ldy #32\\n ldx #12\\n jsr MountCopy',' ldy #32\\n ldx #12\\n lda #224\\n sta $03\\n jsr MountCopy')
    main=main.replace(' inc MountStore+2\\n inc MountCompare+2',' inc $04')
    main=main.replace('MatchLeft','$07').replace('Flags','$0a')
    main=main.replace(' ldx #0\\nDictionary:',' ldx #240\\nDictionary:').replace(' inx\\n cpx #16\\n bne Dictionary',' inx\\n bne Dictionary')
'''
    pump=F.PUMP.replace(' cmp #10\n bcc PumpActive\nBlocked:\n rts\nPumpActive:',
                        ' cmp #10\n bcs Blocked\nPumpActive:')
    pump=pump.replace('PumpDone:\n pla\n tax\n rts\nColdSuspend:',
                      'PumpDone:\n pla\n tax\nBlocked:\n rts\nColdSuspend:')
    make=clone(F.program,[
        ("    context=Base.CONTEXT.replace('Yield:\\n',PUMP.replace('#64',f'#{quantum}'))",inserted+"    context=Base.CONTEXT.replace('Yield:\\n',PUMP.replace('#64',f'#{quantum}'))"),
    ],dict(adapt=base_adapt,PUMP=pump))
    head,labels,fit=make(old,quantum)
    head=bytearray(head)
    where=labels['Dictionary']-0xb800+3
    assert head[where]==0x9d
    head[where+1:where+3]=(labels['Dict']-240).to_bytes(2,'little')
    assert [labels['Dict']-240+x for x in range(240,256)]==list(range(labels['Dict'],labels['Dict']+16))
    for index in range(1,16):
        assert head[labels['SourceLow']-0xb800+index]==old[0x317+index]
        assert head[labels['SourceHigh']-0xb800+index]==old[0x327+index]
    labels['SetC']=0x80c2
    fit.update(source_tables_literal=False,source_entries_1_to_15_literal=True,
        index0_scope='Never admitted by typed direct rows or Pump; native bootstrap CHR371 staging is independent.',
        native_SetC=dict(physical_PRG=126,raw_tag=254,CPU=0x80c2,bytes=NATIVE_SET_C.hex()),
        existing_ZP_reuse=dict(MatchLeft=7,Flags=10,scope='Cold R0..7 context; caller writes both before any read at C1:AED5'),
        dictionary_store_X_half_open=[240,256],shared_copy_decoder_state_bytes=21,
        funding_only=True,EarlyShow=False)
    return bytes(head),labels,fit


def prototype(raw):
    at=16+126*8192+0xc2
    assert raw[at:at+7]==NATIVE_SET_C
    make=F.adapt(F.Base.prototype,[
        ("b'Jay compact header source1215\\0'","b'Jay FIFO funding source1215\\0'"),
    ],dict(program=program))
    return make(raw)


def save(output,result):
    output.mkdir(parents=True,exist_ok=True)
    path=output/'receipt.json'
    old=json.loads(path.read_bytes())if path.exists()else {}
    old['FIFO_funding_descendant']=result
    path.write_text(json.dumps(old,separators=(',',':'))+'\n')


def layout(output):
    raw=F.Base.P.Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,source_only=True,layout_only=True,qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        parent_source_SHA256=PARENT_SOURCE,fit=info['fit'],labels=info['labels'],packet_used=10043,packet_spare=5,
        scope='Funding descendant only; exact old-helper opcode and typed input indices bound. No EarlyShow, native NMI or installation.')
    save(output,q)
    print('JAY_FIFO_FUNDING_LAYOUT',json.dumps(info['fit'],separators=(',',':')),flush=True)
    return q


def units(output):
    class Bus(F.Protocol.Bus):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self[0x80c2:0x80c9]=NATIVE_SET_C
    run=clone(F.units,extra=dict(program=program,prototype=prototype,layout=layout,save=save))
    with patch.object(F.Protocol,'Bus',Bus):
        return run(output)


def source_run(image,info,name,variant=None,*,logical_service=False):
    proof=dict(native_SetC_calls=0,minimum_context_SP=255,indirect_clear_entries=0,
        indirect_mount_entries=0,minimum_dictionary_X=255,maximum_dictionary_X=0,
        observed_new_native_tail_calls=0)
    previous=None
    def observe(cpu,labels):
        nonlocal previous
        m=cpu.memory
        new_tail=previous==(1,labels.get('DestinationSetC'))
        if cpu.pc==0x80c2 and(new_tail or m.rawtags[0]==254):
            assert m.rawtags[0]==254
            assert bytes(m[0x80c2+i]for i in range(7))==NATIVE_SET_C
            proof['native_SetC_calls']+=1
            if new_tail:proof['observed_new_native_tail_calls']+=1
        previous=m.jay_point
        if m.rawtags[1]!=1:return
        if cpu.pc in(labels['Save'],labels['Load']):
            proof['minimum_context_SP']=min(proof['minimum_context_SP'],cpu.sp)
            assert cpu.sp>=0x7f
        if cpu.pc==labels['ClearScratch']:
            assert (m[3],m[4])==(0xbf,0xd3)
            proof['indirect_clear_entries']+=1
        if cpu.pc==labels['MountCopy'] and(cpu.x,cpu.y)==(12,32) and info['fit'].get('funding_only'):
            assert (m[3],m[4])==(0xe0,0xd3)
            proof['indirect_mount_entries']+=1
        if cpu.pc==labels['Dictionary'] and info['fit'].get('funding_only'):
            assert 240<=cpu.x<256
            proof['minimum_dictionary_X']=min(proof['minimum_dictionary_X'],cpu.x)
            proof['maximum_dictionary_X']=max(proof['maximum_dictionary_X'],cpu.x)
    def guarded(function,changes,extra=None):
        assert function is F.Base.source_run
        return F.adapt(function,[*changes,
            ('m.jay_point=S.T.point(self)','m.jay_point=S.T.point(self)\n                observe(self,labels)')],dict(extra,observe=observe))
    run=clone(F.source_run,extra=dict(adapt=guarded))
    memory,result=run(image,info,name,variant,logical_service=logical_service)
    result['funding_scope_proof']=proof
    return memory,result


def whole(output):
    run=clone(F.whole,extra=dict(prototype=prototype,units=units,source_run=source_run,save=save))
    return run(output)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--units',action='store_true');ap.add_argument('--whole',action='store_true');a=ap.parse_args()
    whole(a.output)if a.whole else units(a.output)if a.units else layout(a.output)
