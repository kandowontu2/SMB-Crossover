"""Check the private history cursor against installed CF480."""
import inspect,json,sys
from unittest.mock import patch
from pathlib import Path
from hashlib import sha256
import study_cf_history_cursor_1215 as Trial
import qualify_cf_cold_put_actual_faults_1215 as Faults
import qualify_cf_cold_batch_1215 as History
import qualify_cf_cold_source_fast_isr_1215 as ISR

def adapt(module,func,changes):
    src=inspect.getsource(func)
    for old,new in changes:
        assert src.count(old)==1,old
        src=src.replace(old,new)
    scope=dict(vars(module))
    exec(compile(src,__file__+'::'+func.__name__,'exec'),scope)
    return scope[func.__name__]

def leaves(raw,image,save):
    # Successful copies leave the source pointer at the run start.
    # Assert this explicitly before normalizing it for the paired comparison.
    # On failure compare all bytes, including the fetched-source pointer.
    leaf=adapt(History,History.leaf,[
        ('assert(m.data[0x87]|m.data[0x88]<<8)==src+progress+(1 if failed else 0)',
         '''if info['trial'] and not failed:
        assert int.from_bytes(m.data[0x87:0x89],'little')==src
        m.data[0x87:0x89]=(src+n).to_bytes(2,'little')
    else:
        assert int.from_bytes(m.data[0x87:0x89],'little')==src+progress+int(failed)'''),
        ('bytearray((i*37+(i>>5)*13+7)&255 for i in range(65536))','bytearray(pattern)')])
    leaf.__globals__['pattern']=bytes((i*37+(i>>5)*13+7)&255 for i in range(65536))
    values=[dict(prefix=data[Trial.AT:Trial.AT+512],labels=labels,trial=trial)
            for data,labels,trial in [(raw,Trial.Parent.program()[1][1]['labels'],False),
                                      (image,Trial.program()[1],True)]]
    with patch.object(History,'leaf',leaf):
        q=History.leaves(values,save)
    q.pop('exact')
    q.update(success_cursor='Source stays at start until next Copy. Destination, typed flags, live stack and ordered accesses match. Failure cursors match both bytes.',
             scope='History runs only, no literal or hardware claims.')
    return q

def interrupts(image,name,failure):
    one=adapt(ISR,ISR.one,[
        ("_,layouts=C.program();labels=layouts[1]['labels']","labels=trial_labels"),
        ('if inline or wrap or failed:',"""if inline or wrap or failed or labels['Copy']<=self.pc<labels['NewOffset'] or labels['PutByte']<=self.pc<labels['HistoryBad'] or labels['HistoryAdvance']<=self.pc<=labels['PutExit']+3:"""),
        ('key=(bank,mode,self.pc,ret,lo in(0,255),hi&3==0)',
         'key=(bank,mode,self.pc,ret if wrap else self.sp,inline and lo in(0,255),wrap and hi&3==0)')])
    one.__globals__['trial_labels']=Trial.program()[1]
    q=one(image,name,failure)
    q['scope']='Bank/mode/PC/stack cuts including Copy, literal and history loops, wrap return, failure unwind. Three foreground variants per cut. IRQ masked.'
    return q

def run(stage):
    raw=Faults.T.ROM.read_bytes()
    image=Trial.compose(raw)
    assert Trial.inverse(image)==raw
    assert Faults.H(image)=='44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1'
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    result=data.setdefault('CF_history_cursor_1215',{}).setdefault(Faults.H(image),{})
    def save(record):
        result[stage]=dict(record,parent=Faults.H(raw),composer=sha256(Path(Trial.__file__).read_bytes()).hexdigest())
        path.write_text(json.dumps(data))
    if stage=='faults':
        save(Faults.run(raw,image,save))
    elif stage=='forms':
        forms=adapt(Faults.Q,Faults.Q.forms,[('==1046925','==245878')])
        save(forms(raw,image,lambda rows:save(dict(rows=rows,passed=False))))
    elif stage=='leaves':
        q=leaves(raw,image,save)
        save(q);print(q)
    elif stage.startswith('isr-'):
        name=stage[4:]
        failure=name if name in ('literal','history') else None
        q=interrupts(image,'BURNS' if failure else name,failure)
        save(q);print(stage,q['reached_cuts'],q['minimum_SP'])
    else:raise ValueError(stage)

if __name__=='__main__':run(sys.argv[1])
