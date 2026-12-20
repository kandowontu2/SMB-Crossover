"""Cold-stage machine, transfer counts, busy interrupt and image checks."""
import json
from pathlib import Path
from unittest.mock import patch
import study_prince_stage_pages_1215 as build

I=build.isr
OUT=Path('build/global-lag-1214/dispatch.json')

def run():
    raw=I.T.ROM.read_bytes()
    image=build.compose(raw)
    assert build.inverse(image)==raw
    old,new=map(build.inspect,(raw,image))
    assert old['chunks']==new['chunks'] and old['packed']==new['packed']
    assert tuple(map(build.H,new['chunks']))==build.codec.CHUNKS
    counts={}
    checked={}
    class CPU(I.Base.CPU):
        def step(self):
            m=self.memory
            if m.rawtags[2]==2 and 0xc174<=self.pc<0xc215 and I.Cold.monitor and len(I.Cold.monitor.completed)<4:
                row=m.ram[2][0x215]
                op=m.ram[2][0x17a]
                if self.pc==0xc177:
                    assert op in (0x91,0xd1)
                    key=(row,op)
                    counts[key]=counts.get(key,0)+1
                if self.pc<0xc1a7 or self.pc>=0xc1d0:
                    key=self.pc,op,row==32
                    if key not in checked:
                        a,x=I.probe(self,0)
                        b,y=I.probe(self,1)
                        assert a==b and x==y
                        checked[key]=x['minimum_SP']
            return super().step()
    a,x=build.cold(raw)
    with patch.object(I.Base,'CPU',CPU),patch.object(I.Base,'Bus',I.Bus):
        b,y=build.cold(image)
    I.Base.compare(a,b,old,new)
    sizes=[r[2] for r in new['rows']]+[254]
    assert counts=={(8*i,op):n for i,n in enumerate(sizes) for op in (0x91,0xd1)},counts
    assert len(checked)>80 and (0xc1e8,0xd1,True) in checked
    results=[]
    d=json.loads(OUT.read_bytes())
    for rom in (raw,image):
        item=d['lives_native_foot'][build.H(rom)]['PRINCE PERSIA']
        r=item['receipt']
        q=r['qm']
        assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
        assert r['native_execution']['ROM_SHA256']==build.H(rom)
        assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
        results.append(dict(delay=q['confirm_to_lives_frames'],exit=q['lives_to_stage_frames'],
            misses=q['controller_frame_phases']['before_lives']['input_free_frames'],
            pictures=[i['SHA256'] for i in item['images']]))
    assert results[0]['pictures']==results[1]['pictures'] and len(results[0]['pictures'])==2
    assert results[0]['exit']==results[1]['exit']
    assert all(results[0][k]-results[1][k]==42 for k in ('delay','misses'))
    rec=dict(parent=build.H(raw),image=build.H(image),checks=len(checked),minimum_sp=min(checked.values()),
        bytes_each_pass=sizes,saved=x['total_source_CPU_cycles']-y['total_source_CPU_cycles'],
        timings=results,source=build.H(Path(build.__file__).read_bytes()),test=build.H(Path(__file__).read_bytes()))
    print(rec)
    d['prince_stage_pages_1215']=rec
    OUT.write_text(json.dumps(d))

if __name__=='__main__':
    run()
