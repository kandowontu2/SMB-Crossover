"""Same-size private frontend sharing Task7 admission with the NMI caller."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
import study_jay_pending_portrait_1215 as portrait
from qualify_cf_history_cursor_1215 import adapt

pending=portrait.pending
H=lambda b:sha256(b).hexdigest()


def source(text):
    text=portrait.source(text)
    old='ScreenGate:\n php\n pha\n lda $073f\n cmp #7\n bne Standard\n jsr Identity\n'
    new='ScreenGate:\n php\n pha\n jsr ScreenIdentity\n'
    assert text.count(old)==1
    text=text.replace(old,new)
    old='Identity:\n lda $6002\n'
    new='ScreenIdentity:\n lda $073f\n cmp #7\n bne No\nIdentity:\n lda $6002\n'
    assert text.count(old)==1
    return text.replace(old,new)


def program():
    make=adapt(pending,portrait.ORIGINAL_PROGRAM,[
        ('    front,fl=Mount.assemble(source,ORIGIN)',
         '    source=fix_source(source)\n    front,fl=Mount.assemble(source,ORIGIN)')])
    make.__globals__['fix_source']=source
    result=make()
    assert len(result[2])==len(portrait.program()[2])==205
    assert result[3]['ScreenIdentity']==portrait.program()[3]['Identity']
    return result


def paired_gates(new_code,new_labels):
    def call(code,labels,selected,variant,mode,task,job,status):
        m=[0]*65536
        m[pending.ORIGIN:pending.ORIGIN+len(code)]=code
        m[0x80c2:0x80c9]=bytes.fromhex('8da17d8d165160')
        m[0x4000:0x4003]=[0x20,labels['ScreenGate']&255,labels['ScreenGate']>>8]
        m[0x6002],m[0x730b],m[0x771],m[0x73f]=selected,variant,mode,task
        m[0x7da1]=m[0x5116]=0xf4
        m[0xdfcb]=job
        m[0x15a:0x17b]=range(33)
        m[0x16a]=0x55
        m[0x1e1:0x200]=range(31)
        cpu=MPU(memory=m,pc=0x4000)
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0x55,0x73,0x97,status,0xe0
        for _ in range(256):
            if cpu.pc==0x15a:break
            cpu.step()
        else:raise AssertionError(('ScreenGate boundary',hex(cpu.pc)))
        return ((cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp),bytes(m[:256]),
                bytes(m[0x15a:0x17b]),m[0x7da1],m[0x5116],bytes(m[0x1e1:0x200]))
    old=portrait.program()
    cases=0
    for selected in (0,16):
        for variant in (0,32,64,96):
            for mode in (0,1,2,3):
                for task in range(16):
                    for job in (0,1,2,128):
                        for status in (0x34,0x35,0x74,0x75):
                            args=(selected,variant,mode,task,job,status)
                            assert call(old[2],old[3],*args)==call(new_code,new_labels,*args),args
                            cases+=1
    return dict(cases=cases,exact_public_AXYP_SP_ZP_SMC_C_mapping_live_stack=True,
        scope='Real JSR to frontend, exact retained native C mapper, stop before existing tail FarCall. Flat source field fixture; complete constructors and actual ISR/native NMI remain separate.')


def main(output):
    _,_,code,labels,fit=program()
    m=[0]*65536
    m[pending.ORIGIN:pending.ORIGIN+len(code)]=code
    m[0x4000:0x4003]=[0x20,labels['ScreenIdentity']&255,labels['ScreenIdentity']>>8]
    m[0x1e1:0x200]=range(31)
    cpu=MPU(memory=m)
    cases=admitted=maximum=0
    def check(selected,variant,mode,task,status):
        nonlocal cases,admitted,maximum
        m[0x6002],m[0x730b],m[0x771],m[0x73f]=selected,variant,mode,task
        cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0x4000,0x55,0x73,0x97,status,0xe0
        start=cpu.processorCycles
        for _ in range(32):
            if cpu.pc==0x4003:break
            cpu.step()
        else:raise AssertionError('identity bound')
        valid=selected==16 and variant&96 in (32,64) and mode==1 and task==7
        assert bool(cpu.p&1)==valid,(selected,variant,mode,task)
        assert (cpu.x,cpu.y,cpu.sp)==(0x73,0x97,0xe0)
        assert cpu.p&0x40==status&0x40
        assert bytes(m[0x1e1:0x200])==bytes(range(31))
        if valid:assert cpu.a==1
        cases+=1;admitted+=valid
        maximum=max(maximum,cpu.processorCycles-start)
    for selected in range(256):
        for variant in (0,32,64,96):
            for mode in (0,1,2,3):
                for task in range(16):
                    for status in (0x34,0x35,0x74,0x75):check(selected,variant,mode,task,status)
    for variant in range(256):
        for mode in range(256):
            for status in (0x34,0x35,0x74,0x75):check(16,variant,mode,7,status)
    result=dict(passed=True,source_only=True,installable=False,Mesen=False,
        source_SHA256=H(Path(__file__).read_bytes()),frontend_SHA256=H(code),
        frontend_bytes=len(code),labels=labels,cases=cases,admitted=admitted,
        max_leaf_cycles=maximum,valid_return_A=1,fit=fit,
        scope='Pure real-JSR leaf validation only. No ROM composed. ScreenGate continuations, ISR and native caller qualification remain required.')
    result['paired_ScreenGate']=paired_gates(code,labels)
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('SCREEN_IDENTITY',cases,admitted,labels['ScreenIdentity'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
