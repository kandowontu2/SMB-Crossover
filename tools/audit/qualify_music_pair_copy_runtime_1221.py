"""Separate exact packet transaction and all32 reached-mask qualification."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,time
import qualify_music_pair_copy_context_1221 as Context

Study,Pin,R,T=Context.Study,Context.Pin,Context.Study.R,Context.Study.T
H=lambda b:sha256(b).hexdigest()
KEY='Music_pair_copy_runtime_1221'
DOC=Pin.ROOT/'docs/qa/music-pair-copy-runtime-1221.json'
CONTEXT_SHA='cc37c92b306909bbb5d842e3d3ecf3c70c1a4dcdff902e905a55881efc730654'
ADAPTER_SHA='7be5c2dd1b7071cafcd51d475565ff291b339ab54b9894c1e7ef951c463ea159'


def inputs():
    assert H(Path(Context.__file__).read_bytes())==ADAPTER_SHA
    raw,image,p,binding=Context.inputs()
    path=Pin.ROOT/'docs/qa/music-pair-copy-context-1221.json';assert H(path.read_bytes())==CONTEXT_SHA
    context=json.loads(path.read_bytes());assert context['complete']and context['passed']and not context['failures']
    assert(context['parent_SHA256'],context['candidate_SHA256'])==(H(raw),H(image))
    positive=Pin.ROOT/'docs/qa/music-pair-copy-funded-positive-1221.json';assert H(positive.read_bytes())==Context.POSITIVE_SHA
    evidence=json.loads(positive.read_bytes());assert evidence['passed']and evidence['cases']==32
    assert evidence['source_SHA256']==Context.STUDY_SHA and evidence['source_record']==binding['source_record']
    traces=evidence['selector_stack_and_dead_X_traces'];assert len(traces)==10 and {r['target']for r in traces}==set(range(6,16))
    z=p['after']['symbols'];ops={r['pc']:r['op']for r in p['after']['instructions']}
    for row in traces:
        selector=row['selector'];assert selector['target']==row['target']and selector['SP_at_pop']==selector['SP_before']-1
        assert row['stack']==[]and row['heads']>0
        assert row['first_nonpreserving_kill_PC']in(z['ReadSite0']+5,z['Loaded']+1)
        assert ops[row['first_nonpreserving_kill_PC']]=='TAX'
    for key in Context.REQUIRED[1:]:
        row=context['stages'][key];assert row['extra_selector_stack_exact']and row['selector_retired_before_every_reenable']
        assert row['selector_seen']==row['selector_retired']and row['enabled_normal_NMIs']>0
    binding.update(source_contexts=dict(path=path.relative_to(Pin.ROOT).as_posix(),SHA256=CONTEXT_SHA),
        first_use_evidence=dict(path=positive.relative_to(Pin.ROOT).as_posix(),SHA256=Context.POSITIVE_SHA,
            source_SHA256=Context.STUDY_SHA,actual_trace_targets=[r['target']for r in traces],
            scope='Frozen executed taint traces and actual fourStart selector-retirement witnesses, not a new finite-domain claim.'))
    source=Path(__file__).resolve();binding['sources'][source.relative_to(Pin.ROOT).as_posix()]=H(source.read_bytes())
    return raw,image,p,binding


def recipe(raw,image,p,binding,save):
    at,old,new=p['record'];assert len(old)==len(new)==512
    hook=Study.Study.S.Token.Reader.L.W.Routes.S.M.off(14,0xa2ec)
    def local(data,reverse=False):
        data=bytes(data);assert len(data)==2097168 and data[at:at+512]in(old,new)
        assert data[hook:hook+660]==p['before']['images']['HOOK']
        return data[:at]+(old if reverse else new)+data[at+512:]
    assert local(raw)==image and local(image,True)==raw
    assert local(image)==image and local(raw,True)==raw
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    for original,reverse in((raw,False),(image,True)):
        for i in range(512):
            bad=bytearray(original);bad[at+i]^=1
            try:local(bad,reverse)
            except AssertionError:pass
            else:raise AssertionError(('Foreign packet accepted',i,reverse))
    installed=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(installed)==binding['installed_input_SHA256']
    rebased=local(installed);assert local(rebased,True)==installed and local(rebased)==rebased
    assert installed[:at]==rebased[:at]and installed[at+512:]==rebased[at+512:]
    return dict(passed=True,source_record=binding['source_record'],foreign_packet_rejections=1024,
        exact_inverse=True,idempotent_both_directions=True,outside512_literal=True,E55_outside512_literal=True,
        E55_in_memory_child_SHA256=H(rebased),HOOK660_literal=True,AUX25_literal=True,EXT466_exact=True,
        original_bootstrap_readbacks_literal=True,no_ROM_files=True,source_contexts=binding['source_contexts'],first_use_evidence=binding['first_use_evidence'])


def runtime(raw,image,p,binding,save):
    run=Study.Study.F.runner();active={};heads=set();selectors=[];base=R.CPU
    class CPU(base):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.selector=None
        def step(self):
            m=self.memory;pc=self.pc;z=p['after']['symbols'];retire=False
            if active.get('new')and not active.get('warm')and active.get('target')and m.rawtags[2]==4 and 0xda2c<=pc<0xdbfe:
                assert not(m.ppuctrl&128)and self.p&4
                heads.add((active['target'],pc,self.sp,m.low_bank))
                if pc==z['SelectorSave']:
                    assert self.selector is None and m[0x101+self.sp]==active['target']
                    self.selector=(self.sp,self.a,active['target'])
                if pc==z['SelectorPop']:
                    outer,value,target=self.selector;assert self.sp==outer-1 and m[0x101+self.sp]==value;retire=True
                if pc==z['Loaded']:assert self.selector is None
            result=super().step()
            if retire:
                outer,value,target=self.selector;assert self.sp==outer and self.a==value and m[0x101+self.sp]==target
                selectors.append(dict(target=target,outer_SP=outer,selector=value));self.selector=None
            return result
    rows=[]
    with T.context(),patch.object(R,'CPU',CPU):
        for target in range(16):
            for warm in(False,True):
                active.update(new=False,target=target,warm=warm);a,parent=run(raw,p['before'],target,warm,True)
                active.update(new=True,target=target,warm=warm);b,child=run(image,p['after'],target,warm,True)
                assert a==b,('Runtime32 exact public state',target,warm,[k for k in a if a[k]!=b[k]])
                rows.append(dict(target=target,warm=warm,parent=parent,child=child,saved_cycles=parent['cycles']-child['cycles']))
                save(dict(passed=False,rows=rows));print('PAIR_RUNTIME',target,warm,rows[-1]['saved_cycles'],flush=True)
    assert len(selectors)==10 and {r['target']for r in selectors}==set(range(6,16))
    assert {target for target,_,_,_ in heads}==set(range(1,16))
    return dict(passed=True,cases=32,rows=rows,private_head_contexts=len(heads),all_private_heads_hardware_NMI_off_I1=True,
        public_raw_AXYP_SP_exact=True,all8RAM_maps_PPU_CHR_orderedIO_readcount_exact=True,every_emitted_EXT_byte_verified=True,
        logical_Index_Meta_Lower_callback_exact=True,selector_retirements=selectors,
        source_contexts=binding['source_contexts'],first_use_evidence=binding['first_use_evidence'])


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',choices=('recipe','runtime'),required=True);a=ap.parse_args()
    raw,image,p,binding=inputs();start=time.monotonic();path=a.output/'receipt.json'
    def save(row):
        outer=json.loads(path.read_bytes());q=outer.setdefault(KEY,dict(stages={},failures=[]))
        if q.get('parent_SHA256'):assert all(q[k]==v for k,v in binding.items()),'Runtime bindings changed'
        q.update(binding,schema='music-pair-copy-runtime-1221/v1',source_only=True,Mesen=False,ROM_files=0,source_qualified=False,native_qualified=False,installed=False)
        q['stages'][a.stage]=row;q['complete']=q['passed']=set(q['stages'])=={'recipe','runtime'}and all(v['passed']is True for v in q['stages'].values())
        if row.get('error'):q['failures'].append(dict(stage=a.stage,error=row['error']))
        outer[KEY]=q;temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(path)
        DOC.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False))
    try:
        row=globals()[a.stage](raw,image,p,binding,save);Context.finish(raw,binding)
        assert H((Pin.ROOT/'docs/qa/music-pair-copy-context-1221.json').read_bytes())==CONTEXT_SHA
        row['seconds']=round(time.monotonic()-start,3);save(row);print('PAIR_GATE',a.stage,row['seconds'],flush=True)
    except BaseException as error:save(dict(passed=False,error=repr(error)));raise


if __name__=='__main__':main()
