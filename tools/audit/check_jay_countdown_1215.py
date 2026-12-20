"""Check the two decoded passes, busy interrupts and natural restarts."""
import json
from unittest.mock import patch
from pathlib import Path
import study_jay_countdown_1215 as build

test=build.test
S=test.S
out=Path('build/global-lag-1214/dispatch.json')

def check():
    raw=S.T.ROM.read_bytes()
    image=build.compose(raw)
    assert build.inverse(image)==raw
    cookie=build.pages.P.P.carrier(image)[0x39d:0x3ad]
    assert test.Q.header_leaf(image,(cookie,cookie))
    key=test.H(image)
    data=json.loads(out.read_bytes())
    results={}
    class CPU(S.CPU):
        def step(self):
            m=self.memory
            pc=self.pc
            if (0xba0c<=pc<0xba36 or 0xbaab<=pc<=0xbacd or pc==0xba8c) and m.rawtags[1]==1:
                assert self.y==0
                phase=m.ram[1][0x1836]
                if pc==0xba8c:
                    counts[phase]+=1
                point=(pc,phase)
                if point not in cuts:
                    left,a=test.probe(self,False)
                    right,b=test.probe(self,True)
                    assert left==right and a==b
                    cuts[point]=a['minimum_SP']
            return super().step()
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        cuts={}
        counts=[0,0]
        a,x=S.cold(raw,name)
        with patch.object(S,'Bus',test.Bus),patch.object(S,'CPU',CPU):
            b,y=S.cold(image,name)
        assert x['returns']==y['returns'] and a.ppu_reads==b.ppu_reads
        test.Q.equal(a,b,build.OLD,cookie)
        assert counts[0]==counts[1]>9000 and len(cuts)>60
        pair=[]
        for sha in (test.H(raw),key):
            item=data['lives_native_foot'][sha][name]
            r=item['receipt']
            q=r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256']==sha
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            pair.append(dict(delay=q['confirm_to_lives_frames'],exit=q['lives_to_stage_frames'],
                misses=q['controller_frame_phases']['before_lives']['input_free_frames'],
                pictures=[i['SHA256'] for i in item['images']]))
        assert pair[0]['pictures']==pair[1]['pictures'] and len(pair[0]['pictures'])==2
        assert pair[0]['exit']==pair[1]['exit']
        assert all(pair[0][k]-pair[1][k]==14 for k in ('delay','misses'))
        maps=data['lives_init_repeat'][key][name]['maps']
        assert [m['lives'] for m in maps]==[2,1,0]
        assert all(m['early']==0 and m['written']==[416]*5 for m in maps)
        assert all(m['dead']>0 for m in maps[:2]) and maps[-1]['play']==120
        results[name]=dict(saved=x['total_CPU']-y['total_CPU'],cuts=len(cuts),minimum_sp=min(cuts.values()),
                           counts=counts,timings=pair,cards=[m['card'] for m in maps])
        print(name,counts,len(cuts),results[name]['saved'],flush=True)
    data['jay_countdown_1215']=dict(parent=test.H(raw),image=key,results=results,
        source=test.H(Path(build.__file__).read_bytes()),test=test.H(Path(__file__).read_bytes()))
    out.write_text(json.dumps(data))

if __name__=='__main__':
    check()
