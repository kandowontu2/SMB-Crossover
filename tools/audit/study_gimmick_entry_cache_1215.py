"""Observe real initialized first-area Gimmick score-cache demands in memory.

No emulator, candidate, new allocation or score/driver mutation. Source
normal-NMI and Main calls are explicit; these timings are not hardware frames.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import study_lives_entry_music_source_1215 as Binding
import study_cf_main_hot_lag_1214 as Profile

T,N=Profile.Main.T,Profile.Main.T.N
H=lambda b:sha256(b).hexdigest()


def phase(m):return tuple(list.__getitem__(m,a)for a in(0x771,0x773,0x73f))


def run(output):
    raw=Binding.ROM.read_bytes();assert H(raw)==Binding.PIN
    contract=Binding.review(raw);heads=contract['C_view_entry_heads'];models=[]
    class Bus(Profile.Bus64):
        def __init__(self,*a,**kw):
            self.cache_clock=0;self.cache_reads=Counter();self.cache_misses=[];self.cache_decodes=[]
            self.cache_decode_active=None;self.cache_first_stage=None;self.cache_events=[]
            super().__init__(*a,**kw);models.append(self)
    class CPU(T.AuditCPU):
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            active=m.cache_decode_active
            if active and(self.pc,self.sp)==tuple(active['return']):
                active['cycles']=m.cache_clock-active.pop('clock')
                active['output_SHA256']=H(bytes(m.ram[5][active['slot']*256:(active['slot']+1)*256]))
                m.cache_decodes.append(active);m.cache_decode_active=None
            here=T.point(self)
            if here[0]==6 and bytes(m.ram[6][0x1600:0x1606])==bytes.fromhex('8e53de8c54de'):
                state=phase(m);page=m.ram[6][0x1e51]
                if here[1]==heads['CacheHit']:
                    m.cache_reads[state,page]+=1
                elif here[1]==heads['CacheMiss']:
                    m.cache_misses.append(dict(phase=list(state),page=page,next=m.ram[6][0x1e50],
                        tags=list(m.ram[6][0x1e40:0x1e48]),touch=list(m.ram[6][0x1e48:0x1e50])))
                elif here[1]==heads['DecodePage']:
                    assert m.cache_decode_active is None
                    ret=1+m[0x100+((self.sp+1)&255)]+256*m[0x100+((self.sp+2)&255)]
                    m.cache_decode_active=dict(phase=list(state),page=page,slot=m.ram[6][0x1e52],
                        clock=m.cache_clock,**{'return':[ret,(self.sp+2)&255]})
            if m.cache_first_stage is None and phase(m)[0:2]==(1,3):
                m.cache_first_stage=dict(clock=m.cache_clock,tags=list(m.ram[6][0x1e40:0x1e48]),
                    page_slots=list(m.ram[6][0x1eb0:0x1ef1]),source_state_SHA256=H(bytes(m.ram[6][0x1c00:0x1e21])),
                    source_cue=m.ram[6][0x1e30],active_slot=m.ram[6][0x1e32])
            before=self.processorCycles;answer=super().step();m.cache_clock+=self.processorCycles-before
            return answer
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        m=T.Q.P.start(raw,'MR GIMMICK')
        # The normal start fixture reaches initialized stage and performs four
        # more Main updates. Observe a further eight ordinary idle updates.
        extra=[]
        for _ in range(8):extra.append(T.B.main_step(m,0,Profile.Main.Calls()))
    assert models==[m]and m.cache_decode_active is None and m.cache_first_stage is not None
    reads=[dict(phase=list(state),page=p,calls=n)for(state,p),n in sorted(m.cache_reads.items())]
    bypage={}
    for d in m.cache_decodes:
        row=bypage.setdefault(d['page'],dict(calls=0,cycles=[],phases=[],output_SHA256=d['output_SHA256']))
        assert row['output_SHA256']==d['output_SHA256'];row['calls']+=1;row['cycles'].append(d['cycles']);row['phases'].append(d['phase'])
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),binding_source_SHA256=H(Path(Binding.__file__).read_bytes()),
        current_music_banks_SHA256=contract['decoded_bank_SHA256'],heads=heads,
        source_reads=reads,misses=m.cache_misses,decode_calls=m.cache_decodes,per_page_decode=bypage,
        first_Task3=m.cache_first_stage,extra_idle_Main_NMI_cycles=extra,
        source_explicit_CPU_cycles=m.cache_clock,
        scope='Genuine initialized current menu/Select/Start through settled stage plus8ordinary source Main updates. Complete actual cache demands and page-copy costs in this bounded entry sequence; explicit atomic Main/normalNMI fixture, not native cadence or allfuture-song closure.',
        no_mutations_or_allocations=True)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Gimmick_entry_cache_study_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('GIMMICK_ENTRY_CACHE',json.dumps(dict(reads=sum(m.cache_reads.values()),misses=len(m.cache_misses),
        decoded_pages={p:r['cycles']for p,r in bypage.items()},first_Task3=m.cache_first_stage,extra=extra)),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);args=ap.parse_args();run(args.output)
