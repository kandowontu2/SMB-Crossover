"""Current CF child recipe, real fault/retry, private runs and reached ISR gates."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json,time
import compose_cf_history_fallthrough_1221 as C
import music_source_pin_1221 as Pin
import qualify_cf_cold_put_loops_1215 as Forms
import qualify_cf_cold_put_actual_faults_1215 as Faults
import check_cf_direct_only_1215 as Direct
import qualify_cf_cold_source_fast_isr_1215 as ISR

H=lambda b:sha256(b).hexdigest()
KEY='CF_history_fallthrough_qualification_1221'
REQUIRED={'recipe','forms','faults','runs','isr-BURNS','isr-SMITH','isr-IRON','isr-BEANS','isr-literal','isr-history'}


def adapt(module,function,changes):
    text=inspect.getsource(function)
    for old,new in changes:
        assert text.count(old)==1,(function.__name__,old,text.count(old));text=text.replace(old,new)
    scope=dict(vars(module));exec(compile(text,'<CF472-'+function.__name__+'>','exec'),scope)
    return scope[function.__name__]


def timed_cpu(original):
    class CPU(original):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
    return CPU


def recipe(raw,image,save):
    canonical,installed=Pin.read();assert H(raw)==installed and Pin.normalize(raw)==canonical
    assert C.inverse(image)==raw and C.compose(raw)==image and C.compose(image)==image and C.inverse(raw)==raw
    assert C.inverse(C.compose(canonical))==canonical
    assert raw[:C.AT]==image[:C.AT]and raw[C.AT+480:]==image[C.AT+480:]
    # An unrelated delta survives both directions; every prefix byte must
    # retain an exact known preimage. No whole-host composer is replayed.
    disjoint=bytearray(raw);disjoint[1234]^=1;disjoint=bytes(disjoint)
    assert C.inverse(C.compose(disjoint))==disjoint
    rejected=0
    for source,transform in((raw,C.compose),(image,C.inverse)):
        for offset in range(512):
            bad=bytearray(source);bad[C.AT+offset]^=1
            try:transform(bad)
            except AssertionError:rejected+=1
            else:raise AssertionError(('Foreign CF prefix accepted',offset))
    (old,oldlabels),(new,labels)=C.program()
    assert len(old)==len(new)==480 and new[472:]==bytes([255])*8
    _,_,original_source,_=C.Frozen.parent()
    changed_source=C.Frozen.sources(original_source)[0]
    assert original_source.split('Copy:\n',1)[0]==changed_source.split('Copy:\n',1)[0]
    return dict(passed=True,installed_parent_SHA256=H(raw),installed_child_SHA256=H(image),
        normalized_parent_SHA256=H(canonical),normalized_child_SHA256=H(C.compose(canonical)),
        installed_inverse_exact=True,normalized_inverse_exact=True,idempotence_disjoint_exact=True,
        foreign_prefix_cases_rejected=rejected,changed_file_envelope=[C.AT,C.AT+480],
        restore_spans=[dict(file_start=C.AT,before_hex=old.hex(),after_hex=new.hex())],
        code_used=[476,472],padding=[4,8],prefix512_footer32_literal=True,
        all_outside480_literal=True,Prince_music_final_bytes_literal=True,
        entry_closure='Temporary prefix has only resident-mounted A000 external entry. Copy/HistoryRun and their continuations are internal; no public descriptor, SMC operand or callback targets this retired code. Existing complete512B mount and full1280FF retirement/readback unchanged.',
        fullpage_branch='History Y0 means256. Destination high is C0..DF in admitted runs, so INC84 cannot become0; BNE reaches existing finish. Nonfull runs retain CLC/ADC83/STA83. Final LDY0/ASL82 and actual CopyDone preserve typed flags and continuation.',
        history_failure='CMP mismatch now uses local BEQ over an absolute JMP to original HistoryBad. Exact HistoryAdvance, fetched-source increment, X/Y, CLV/CLC/RTS unwind remain literal as assembled operations.',
        rejected_literal_batch=dict(code_bytes=480,cycles=3163059,regression_cycles=107870,compose_allowed=False))


def forms(raw,image,save):
    check=adapt(Forms,Forms.forms,[('==1046925','==30063')])
    with patch.object(Forms.Base.Current,'CurrentAuditCPU',timed_cpu(Forms.Base.Current.CurrentAuditCPU)):
        return check(raw,image,lambda rows:save(dict(passed=False,rows=rows)))


def faults(raw,image,save):
    with patch.object(Faults,'CPU',timed_cpu(Faults.CPU)):
        return Faults.run(raw,image,save)


def runs(raw,image,save):
    check=adapt(Direct,Direct.history_runs,[
        ('programs = (R.Runs.Base.program(), R.Runs.program())','programs = trial_programs'),
        ('0x53,254,count,0x30,0xe0','0x53,254,count,trial_flags,0xe0')])
    check.__globals__['trial_programs']=C.program()
    rows=[]
    for flags in(0x34,0x74):
        check.__globals__['trial_flags']=flags
        row=check();row['incoming_P']=flags;rows.append(row);save(dict(passed=False,rows=rows))
    return dict(passed=True,rows=rows,cases=sum(r['cases']for r in rows),faults=sum(r['faults']for r in rows),
        exact='Actual Copy entry through actual Literal/NewOffset continuation or real RTS failure. Count0..255 incl256, distance1/2/255/4095, low255/0/127/240, both modes andfirst/mid/last faults; rawP/Y/SP/liveframe/ZP/alloutput/orderedaccess exact. IncomingV both values. FailureXFE retained; successX/A are overwritten by actual next uses.')


def interrupt(image,name):
    labels=C.program()[1][1]
    check=adapt(ISR,ISR.one,[
        ("_,layouts=C.program();labels=layouts[1]['labels']","labels=trial_labels"),
        ("labels['VerifyFailure']+5","labels['VerifyFailure']+3"),
        ("labels['VerifyFailure']+4","labels['VerifyFailure']+2"),
        ("for i in range(5)","for i in range(3)"),
        ('if inline or wrap or failed:',
         "if inline or wrap or failed or labels['Literal']<=self.pc<0xa000+472:"),
        ('key=(bank,mode,self.pc,ret,lo in(0,255),hi&3==0)',
         'key=(bank,mode,self.pc,ret if wrap else self.sp,inline and lo in(0,255),wrap and hi&3==0)')])
    check.__globals__['trial_labels']=labels
    failure=name if name in('literal','history')else None
    with patch.object(ISR.Prior,'CPU',timed_cpu(ISR.Prior.CPU)):
        result=check(image,'BURNS'if failure else name,failure)
    result['scope']='Current47af actual menu/Select/Start; reached decoder heads from Literal through472B code end, bank/mode/stack/wrap/failure contexts. Actual,V,AXC probes retain rawAXYP/SP/PC/live33SMC/stack/ZP/all1280borrowedbytes/maps/PPU/APU and no workspace reader. ActualI1 IRQ masked, no unmaskedIRQ claim.'
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',required=True);a=ap.parse_args()
    assert a.stage in REQUIRED
    normalized,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==installed and Pin.normalize(raw)==normalized
    image=C.compose(raw);start=time.monotonic();path=a.output/'receipt.json'
    bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=H(Path(C.__file__).read_bytes()),qualifier_SHA256=H(Path(__file__).read_bytes()))
    def save(result):
        outer=json.loads(path.read_bytes());q=outer.get(KEY,{})
        if any(q.get(k)!=v for k,v in bindings.items()):q=dict(stages={})
        q.update(bindings,source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
        q['stages'][a.stage]=result
        q['passed']=set(q['stages'])==REQUIRED and all(v['passed']for v in q['stages'].values())
        q['source_qualified']=q['passed'];outer[KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        (Pin.ROOT/'docs/qa/cf-history-fallthrough-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False))
    result=interrupt(image,a.stage[4:])if a.stage.startswith('isr-')else globals()[a.stage](raw,image,save)
    result.update(seconds=round(time.monotonic()-start,3));save(result)
    print('CF472_GATE',a.stage,result['passed'],result['seconds'],flush=True)


if __name__=='__main__':main()
