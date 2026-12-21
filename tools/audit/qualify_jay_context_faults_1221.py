"""Fresh reached faults/interrupts for the private context/quota child.

Reuses unchanged source fixtures with normalized current input in memory.
All results share the existing one-file aggregate; no ROM or emulator.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from types import SimpleNamespace
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import study_jay_menu_deadline_1215 as D
import qualify_jay_mount_marker4_1215 as M
import check_jay_joined_interrupts_1215 as I

J=I.J;F=J.F;S=J.S;H=lambda b:sha256(b).hexdigest()


def run(output,stage,name,spec,limit):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    class Clock(S.Current.CPU):
        cycletime=list(S.Current.CPU.cycletime);cycletime[0xce]=6
    with patch.object(S.T,'ROM',Input),patch.object(F,'ROM',Input),patch.object(S.Current,'CPU',Clock):
        image=C.compose(raw);_,_,info=C.reference();assert C.inverse(image,raw)==raw
        if stage=='isr':
            old_ranges=I.ranges
            def reader_ranges(labels):
                result=old_ranges(labels);result['consumer']=(labels['ReadByte'],labels['MapInput']);return result
            with patch.object(I,'ranges',reader_ranges):
                adapt=J.clone(I.run,[
                    ("q=json.loads(path.read_text())if path.exists()else dict(rows=[])","outer=json.loads(path.read_text());q=outer.setdefault('SMC_quota92_ISR_with_reader',dict(rows=[]))"),
                    ("path.write_text(json.dumps(q,indent=2)+'\\n')","path.write_text(json.dumps(outer,separators=(',',':'))+'\\n')"),
                    ('m.ram[1][0x1fc0]==0,self.sp>=128)', 'm.ram[1][0x1fc0]==0,self.sp,self.p)'),
                    ('passive=a.passive,full_interrupt_closure=False)', 'passive=a.passive,wrapper_source_SHA256=wrapper_sha,actual_SP_and_P_in_cut_key=True,full_interrupt_closure=False)'),
                ],dict(wrapper_sha=H(Path(__file__).read_bytes())))
            adapt(SimpleNamespace(component=C.__name__,output=output,name=name,passive=False,fault=True))
        else:
            path=output/'receipt.json';outer=json.loads(path.read_bytes())
            q=outer.setdefault('SMC_quota92_fresh_failures',dict(rows=[],mount=[],lifecycle=[],source_only=True,Mesen=False,ROM_files=0,installable=False))
            if q.get('candidate_SHA256'):assert q['candidate_SHA256']==H(image)
            q.update(candidate_SHA256=H(image),component_SHA256=H(Path(C.__file__).read_bytes()),harness_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed)
            def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
            if stage=='mount':
                row=M.mount_fault(image,info,name,spec,True);q['mount'].append(row);save()
                print('CONTEXT_MOUNT',name,spec,row['clean_retry']['Main_updates'],flush=True)
            elif stage=='lifecycle':
                with J.fixture(info):row=J.lifecycle(image,info,name)
                q['lifecycle'].append(row);save();print('CONTEXT_LIFECYCLE',name,flush=True)
            else:
                done=0
                with J.fixture(info):
                    seed=F.menu_start(image,name)
                    for cut in J.SPECS:
                        if any(r['name']==name and r['fault']==list(cut)for r in q['rows']):continue
                        row,m=F.run_case(seed,cut,True,info['cookie'],True)
                        row['retry']['both_decoded_passes_exact_SHA256']=m.joined_success_SHA256
                        q['rows'].append(dict(name=name,fault=list(cut),result=row));save();done+=1
                        print('CONTEXT_DECODE',name,cut,row['retry']['frames'],flush=True)
                        if limit and done>=limit:break
            q['complete']=len(q['rows'])==16 and len(q['mount'])==6 and len(q['lifecycle'])==2
            q['scope']='Genuine initialized Menu/Start/Main/ContinueGame source paths, fresh current child faults/retries. Separate reached ISR result records actual I0 IRQ/RTI and naturally busy NMI; arbitrary normal/nested NMI and native timing remain open.'
            save()
    assert H(D.ROM.read_bytes())==installed


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--stage',required=True,choices=('mount','decode','lifecycle','isr'))
    p.add_argument('--name',required=True,choices=('JAY MCCRAY','STEVE HERMANN'));p.add_argument('--spec',choices=('initial','fifth-store','fifth-reread'),default='fifth-store');p.add_argument('--limit',type=int,default=0)
    a=p.parse_args();run(a.output,a.stage,a.name,a.spec,a.limit)
