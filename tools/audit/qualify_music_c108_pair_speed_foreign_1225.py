"""Exact3172 serial BGM Main adapter; immutable bc observer support.

Only the three already verified helper loans and one Loaded A14 restoration
replace the old observer's four-loan/per-bank restoration contracts.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json
import qualify_music_c108_foreign_contexts_1225 as B
import qualify_music_c108_pair_speed_1225 as Speed
import observe_music_c108_pair_speed_periodic_1225 as Gate
import qualify_music_c108_nonadmitted_1225 as Store

H=Store.H
BASE='c2639b84cb9599838190db2e101711409a475fe9f98a20c867802401b76d0be5'
SPEED='3cdd3c7a07b2ae6a947546989df1102fce76fd59b386f3c8e10bc93b2cf2fd64'
KEY='Music_C108_paired_speed_foreign_callers_1225'


def save(path,q):
    with patch.object(Store,'KEY',KEY):Store.save(path,q)


def derive(p,raw):
    assert H(Path(B.__file__).read_bytes())==BASE
    assert H(Path(Speed.__file__).read_bytes())==SPEED
    expected={(r['tag'],r['bank']):r['output_SHA256']for r in Speed.S.zero_low_data(raw,p)['rows']}
    scope=dict(vars(B));scope.update(__file__=__file__,KEY=KEY,Speed=Speed,expected=expected,save=save)
    scope['C']=SimpleNamespace(__file__=Speed.S.__file__,A=Speed.S.B.A,program=Speed.S.program,
        local_records=Speed.S.B.local_records,apply=Speed.S.B.apply)
    scope['F']=SimpleNamespace(CANDIDATE_SOURCE=Gate.SOURCE,CANDIDATE=Gate.CHILD,KEY=Gate.FALLBACK_KEY)
    derived={}
    def emit(fn,replacements):
        source=inspect.getsource(fn)
        for old,new in replacements:
            assert source.count(old)==1,(fn.__name__,old)
            source=source.replace(old,new)
        derived[fn.__name__]=H(source.encode())
        exec(compile(source,__file__+'::'+fn.__name__,'exec'),scope)
    speed_scope=dict(vars(Speed));speed_source=inspect.getsource(Speed.observers)
    for old,new in(('if pc==inx:assert','if tag==0x8e and pc==inx:assert'),
                    ('if pc==tags_pc:m.speed_window=False','if tag==4 and pc==tags_pc:m.speed_window=False'),
                    ('if armed and isinstance(at,int)and 0xa000<=at<0xc000 and self.rawtags[1]in(5,6):',
                     'if armed and self.speed_window and isinstance(at,int)and 0xa000<=at<0xc000 and self.rawtags[1]in(5,6):')):
        assert speed_source.count(old)==1;speed_source=speed_source.replace(old,new)
    exec(compile(speed_source,__file__+'::tagged-speed-observer','exec'),speed_scope)
    derived['tagged_speed_observers']=H(speed_source.encode());scope['speed_observers']=speed_scope['observers']
    emit(B.classes,[('Bus0,CPU0=F.observers(p,active)','Bus0,CPU0=speed_observers(p,active,expected)'),
        ("active['kind']=='C108'","active['kind']=='paired'")])
    emit(B.project,[("    io=[]", "    if len(obj['images'].get('HELPER',b''))==119:\n        assert z['MusicGate']==0xaf7c and z['Fetch']==0xda7c\n        restore={z['Loaded']+5}\n    io=[]"),
        ('helper_counts=dict(m.helper_counts)',"helper_counts=dict(m.speed_helper if len(obj['images'].get('HELPER',b''))==119 else m.helper_counts)"),
        ('    return state,summary',"    if len(obj['images'].get('HELPER',b''))==119:\n        summary.update(initial04=m.speed_initial,INX=m.speed_inx,banks=m.speed_banks,Awindow_read_classes=dict(m.speed_reads),helper_coherent_RTS=m.speed_exits,Loaded_entry=m.speed_loaded,map_transitions=m.map_rows)\n        assert not m.speed_window and m.speed_bank is None\n    return state,summary")])
    emit(B.compare,[("if kind=='C108':","if kind=='paired':"),
        ("assert m.helper_counts['gate_refuse']==cold and len(m.loan_rows)==4*cold", "assert m.speed_helper['refuse']==cold and len(m.loan_rows)==3*cold")])
    emit(B.run,[("('C108',image,p['obj'],True,records[-1][2])","('paired',image,p['obj'],True,records[-1][2])"),
        ("q['passed']=set(q['stages'])=={'browser','gameplay'}and all(s['passed']for s in q['stages'].values())", "q['passed']=stage=='browser'and len(results)==4 and all(r['passed']for r in results)"),
        ("            save(path,q)","            q['adapter_bindings']=adapter_bindings\n            q['retained_natural_Mode1_availability']=natural_mode1\n            q['scope']='Actual serial Mode8 cold/warm complete Main for scores10/11 against exactAEC2/A-window. Three verified helper loans, once-per-Loaded A14 restoration and original validated storage projections only. No admitted Pulse, NMI injection, fabricated gameplay caller, native or install.'\n            save(path,q)")])
    reset=scope['reset_observer']
    def reset_observer(m):
        reset(m)
        m.speed_banks=[];m.speed_bank=None;m.speed_window=False;m.speed_writes=0;m.speed_reads=Counter()
        m.speed_initial=[];m.speed_inx=[];m.speed_loaded=[];m.speed_helper=Counter();m.speed_exits=[]
        m.speed_gate_frame=None;m.speed_prepare_frame=None;m.speed_exit_frame=None;m.speed_X_wait=False;m.speed_X_rows=[]
    scope['reset_observer']=reset_observer
    return scope,derived


def run(args):
    raw,image,p,facade,binding=Gate.reviewed(args)
    path=args.output/'receipt.json';initial=json.loads(path.read_bytes())
    frozen={k:H(Gate.O.COMPACT(v))for k,v in initial.items()if k!=KEY}
    prior=initial[B.KEY]
    assert prior['stages']['browser']['passed']and prior['stages']['gameplay']['passed']
    natural=dict(qualification='Retained prior AEC2 availability observation only, not a3172 gameplay test.',
        receipt_key=B.KEY,receipt_SHA256=H(Gate.O.COMPACT(prior)),
        unavailable=prior['stages']['gameplay']['unavailable'])
    scope,derived=derive(p,raw)
    scope.update(adapter_bindings=dict(binding,frozen_foreign_observer_source_SHA256=BASE,
        frozen_speed_observer_source_SHA256=SPEED,new_derived_function_SHA256=derived,
        storage_projection='Unchanged EXT466/AUX25/SPLIT19 after full static-mount validation; no new state masks.'),natural_mode1=natural)
    scope['run'](args.output,'browser')
    after=json.loads(path.read_bytes())
    assert {k:H(Gate.O.COMPACT(v))for k,v in after.items()if k!=KEY}==frozen
    assert after[KEY]['passed']and after[KEY]['candidate_SHA256']==Gate.CHILD
    assert H(Path(B.__file__).read_bytes())==BASE and H(Path(Speed.__file__).read_bytes())==SPEED
    print('SPEED_FOREIGN_FROZEN',KEY,H(Gate.O.COMPACT(after[KEY])),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path)
    a.add_argument('--root-reviewed-sha',required=True);run(a.parse_args())
