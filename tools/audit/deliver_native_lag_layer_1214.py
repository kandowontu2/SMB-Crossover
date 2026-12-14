"""Deliver a qualified memory-only lag layer and replay its actual launch path."""
import importlib
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import nightly_patch_guard_v1 as Guard


def main(module_name):
    layer=importlib.import_module(module_name)
    path=Path('build/global-lag-1214/dispatch.json')
    q=json.loads(path.read_bytes())
    raw=T.B.ROM.read_bytes();image=layer.transform(raw)
    assert layer.transform(image,reverse=True)==raw
    native=q['component_native'][module_name]
    assert native['parent']==T.H(raw) and native['image']==T.H(image)
    incomplete=[]
    for name,modes in native['rows'].items():
        for mode in ('opening','ability','populated'):
            pair=modes[mode]
            if not pair['baseline']['passed']:
                assert module_name=='compose_fast_music_boot_1214'and name=='CELESTE MARIO'and mode=='populated'
                assert not pair['candidate']['passed']and pair['baseline']['reason']==pair['candidate']['reason']
                terminal=lambda tag:{k:v for k,v in pair[tag]['terminal'].items()if k!='frame'}
                assert terminal('baseline')==terminal('candidate')
                assert pair['baseline']['measured_Main']==194 and terminal('baseline')['engine']==11 and terminal('baseline')['x']==301
                incomplete.append(dict(name=name,mode=mode,reason='Both builds enter the death engine at the same194th update/worldX301; this uniform approach is incomplete, not a level-clear test.'))
            else:
                assert pair['candidate']['passed']
            for a,b in zip(pair['baseline']['phases'],pair['candidate']['phases']):
                assert a.keys()==b.keys()
                for edge in ('before','after'):
                    if edge not in a:
                        assert not pair['baseline']['passed']and edge=='after'
                        continue
                    assert {k:v for k,v in a[edge].items()if k not in('frame','skipped')}=={k:v for k,v in b[edge].items()if k not in('frame','skipped')},(name,mode,edge)
    rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    delivery=dict(passed=False,parent=T.H(raw),image=T.H(image),before_guard=Guard.check(T.B.ROM),
                  inverse_exact=True,logical_phase_endpoints_equal=True,unchanged_incomplete_observations=incomplete,installed={})
    if module_name=='compose_fast_music_boot_1214':
        assert q['boot_music_menu']['matched']
        assert q['native_boot_profile'][T.H(image)]['passed']
    q.setdefault('native_layer_delivery',{})[module_name]=delivery
    def save():path.write_text(json.dumps(q))
    save()
    try:
        T.B.ROM.write_bytes(image);target.write_bytes(image)
        assert T.B.ROM.read_bytes()==target.read_bytes()==image
        delivery['after_guard']=Guard.check(T.B.ROM)
        for name in native['rows']:
            with T.patch.object(T.Q,'WATCH','qm={}\n'):
                scene=T.Q.controller(image,rows[name],0x25)
            scene=scene.replace('right=pad&1~=0','a=ticks>=48 and ticks<52,b=ticks>=8 and ticks<40,right=pad&1~=0')
            script.write_text(scene,encoding='utf8')
            response=T.B.Native.run(script,T.B.ROM,T.B.SHARED/'capture',T.H(image),320,long_no_capture=True)
            observed=response['receipt'];observed.pop('audio',None)
            assert response['passed']and not response['images']
            assert observed==native['rows'][name]['ability']['candidate'],name
            delivery['installed'][name]=observed;save()
            print('DOWNLOADS',name,'exact',flush=True)
        delivery['passed']=True;q['latest_delivered_image']=T.H(image);save()
    finally:
        if not delivery['passed']:T.B.ROM.write_bytes(raw)
        target.write_bytes(image if delivery['passed']else raw);script.write_bytes(idle)
    print('DELIVERED',T.H(image),flush=True)


if __name__=='__main__':main(sys.argv[1])
