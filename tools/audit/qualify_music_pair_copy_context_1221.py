"""Separate physical-header and genuine Start contexts for frozen paired Copy."""
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
import argparse,inspect,json,sys,time
import study_music_pair_copy_funded_1221 as Study
import qualify_music_literal_batch_context_1221 as Previous
import qualify_music_literal_inline_admission_1221 as Admission

Pin,ROOT=Study.Pin,Study.Pin.ROOT
H=lambda b:sha256(b).hexdigest()
KEY='Music_pair_copy_context_1221'
DOC=ROOT/'docs/qa/music-pair-copy-context-1221.json'
REQUIRED=('admission','start-BURNS','start-MINI','start-JAY','start-STEVE')
STUDY_SHA='c44ad65433d9a3dc3d987fbf1c1e6e1f31503daf12247c22bba69efb3adf0c1a'
POSITIVE_SHA='e29aeaff4c787f886c7e8815053c2d5ca5d3437fb9c0bc35ca45735eabcab041'
CHILD='3da9e942c710ce4268df429e65a0fddab2021bca2cd5db22db06f399c231d7f5'


def inputs():
    assert H(Path(Study.__file__).read_bytes())==STUDY_SHA
    positive=ROOT/'docs/qa/music-pair-copy-funded-positive-1221.json';assert H(positive.read_bytes())==POSITIVE_SHA
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    inverse=ROOT/'docs/qa/karnov-header-hint-nightly-qualification-1221.json';journal=json.loads(inverse.read_bytes())
    assert journal['qualified']and journal['parent_SHA256']==Study.PARENT
    assert H(raw)==journal['image_SHA256'];raw=Pin.reverse(raw,journal);assert H(raw)==Study.PARENT
    parentproof=ROOT/'docs/qa/music-literal-batch-qualification-1221.json';assert H(parentproof.read_bytes())==Study.PARENT_SEAL
    sources=dict(json.loads(parentproof.read_bytes())['source_seal']['sources']);assert len(sources)==28
    p=Study.program();at,old,new=p['record'];assert raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:];assert H(image)==CHILD
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    for module in(Study,Previous,Admission,Previous.Prior.Frozen,Previous.Prior.Frozen.Frames):
        source=Path(module.__file__).resolve();sources[source.relative_to(ROOT).as_posix()]=H(source.read_bytes())
    source=Path(__file__).resolve();sources[source.relative_to(ROOT).as_posix()]=H(source.read_bytes())
    for name,digest in sources.items():assert H((ROOT/name).read_bytes())==digest,name
    return raw,image,p,dict(parent_SHA256=H(raw),candidate_SHA256=H(image),installed_input_SHA256=installed,
        observed_Pin_SHA256=H(Path(Pin.__file__).read_bytes()),inverse_input=dict(path=inverse.relative_to(ROOT).as_posix(),SHA256=H(inverse.read_bytes())),
        parent_source_seal_SHA256=Study.PARENT_SEAL,positive_SHA256=POSITIVE_SHA,sources=sources,
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()))


def save(output,binding,stage,row,observer):
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault(KEY,dict(stages={},failures=[]))
    if q.get('parent_SHA256'):assert all(q[k]==v for k,v in binding.items()),'Context source binding changed'
    q.update(binding,schema='music-pair-copy-context-1221/v1',required_stages=list(REQUIRED),source_only=True,Mesen=False,ROM_files=0,
        native_qualified=False,installed=False,source_qualified=False)
    q['stages'][stage]=dict(row,observed_qualifier_SHA256=H(Path(observer).read_bytes()))
    q['passed']=q['complete']=set(q['stages'])==set(REQUIRED)and all(v['passed']is True for v in q['stages'].values())
    if row.get('error'):q['failures'].append(dict(stage=stage,error=row['error']))
    q['fault_scope']='Actual physical-RAM4 version/header refusal and full clean retry; old generic loader has no payload checksum/readback-fault or malformed-zero-fragment API.'
    outer[KEY]=q;temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(path)
    DOC.write_text(json.dumps(q,separators=(',',':'))+'\n')


def finish(raw,binding):
    assert H(Path(Study.__file__).read_bytes())==STUDY_SHA
    assert H((ROOT/'docs/qa/music-pair-copy-funded-positive-1221.json').read_bytes())==POSITIVE_SHA
    for name,digest in binding['sources'].items():assert H((ROOT/name).read_bytes())==digest,name
    assert H(Path(Pin.__file__).read_bytes())==binding['observed_Pin_SHA256']
    current=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert Pin.normalize(current)==Pin.normalize(raw)


def admission_runner():
    text=inspect.getsource(Admission.runner);scope=dict(vars(Admission));scope.update(S=Study.Study.S,Context=sys.modules[__name__],__file__=__file__)
    exec(compile(text,__file__+'::physical-pair-runner','exec'),scope);return scope['runner']()


def admission(output):
    text=inspect.getsource(Admission.run);scope=dict(vars(Admission));scope.update(Context=sys.modules[__name__],runner=admission_runner,__file__=__file__)
    exec(compile(text,__file__+'::physical-pair-admission','exec'),scope);scope['run'](output)


def actual(output,stage):
    raw,image,p,binding=inputs();start=time.monotonic();save(output,binding,stage,dict(passed=False),__file__)
    text=inspect.getsource(Previous.Prior.Frozen.actual)
    substitutions=(
        ('minimum=255;enabled=0','minimum=255;enabled=0;selector_seen=0;selector_retired=0;selector_minimum=255'),
        ('self.cycletime[0xce]=6','self.cycletime[0xce]=6;self.selector_extra=None'),
        ('nonlocal minimum,enabled','nonlocal minimum,enabled,selector_seen,selector_retired,selector_minimum'),
        ("                if tag==4 and 0xda2c<=pc<0xdbfe:","""                if tag==4 and pc==z['SelectorSave']:
                    assert self.selector_extra is None
                    target=m[0x101+self.sp];assert 6<=target<=15
                    self.selector_extra=(self.sp,self.a,target);selector_seen+=1
                if self.selector_extra is not None:
                    selector_minimum=min(selector_minimum,self.sp)
                    assert not(m.ppuctrl&128)and self.p&4
                if tag==4 and pc==z['SelectorPop']:
                    assert self.selector_extra is not None
                    outer,value,target=self.selector_extra
                    assert self.sp==outer-1 and m[0x101+self.sp]==value
                if tag==4 and 0xda2c<=pc<0xdbfe:"""),
        ("                    nmi(self);enabled+=1","                    assert self.selector_extra is None\n                    nmi(self);enabled+=1"),
        ('            return super().step()',"""            result=super().step()
            if isinstance(m,Bus)and not m.shared_probe and tag==4 and pc==z['SelectorPop']:
                outer,value,target=self.selector_extra
                assert self.sp==outer and self.a==value and m[0x101+self.sp]==target
                self.selector_extra=None;selector_retired+=1
            return result"""),
        ('return dict(passed=True,name=name,','return dict(passed=True,selector_seen=selector_seen,selector_retired=selector_retired,selector_minimum_SP=selector_minimum,extra_selector_stack_exact=True,selector_retired_before_every_reenable=True,name=name,'))
    for old,new in substitutions:assert text.count(old)==1,old;text=text.replace(old,new)
    scope=dict(vars(Previous.Prior.Frozen));scope.update(C=Study,__file__=__file__)
    exec(compile(text,__file__+'::genuine-pair-Start','exec'),scope)
    names={'start-BURNS':'BURNS','start-MINI':'MINI MARIO','start-JAY':'JAY MCCRAY','start-STEVE':'STEVE HERMANN'}
    row=scope['actual'](image,names[stage],lambda r:save(output,binding,stage,r,__file__))
    assert row['selector_seen']==row['selector_retired']
    assert bool(row['selector_seen'])==(stage in('start-JAY','start-STEVE'))
    assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
    row.update(seconds=round(time.monotonic()-start,3),instantiated_observer_SHA256=H(text.encode()),
        current_labels={n:p['after']['symbols'][n]for n in('Restore','SelectorSave','SelectorPop','Copy','Advance')},full_raw_public_flags=True)
    finish(raw,binding);save(output,binding,stage,row,__file__)
    print('PAIR_CONTEXT',stage,row['reached_private_heads'],row['selector_seen'],row['minimum_SP'],row['seconds'],flush=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',choices=REQUIRED,required=True);a=ap.parse_args()
    try:admission(a.output)if a.stage=='admission'else actual(a.output,a.stage)
    except BaseException as error:
        _,_,_,binding=inputs();save(a.output,binding,a.stage,dict(passed=False,error=repr(error)),__file__);raise


if __name__=='__main__':main()
