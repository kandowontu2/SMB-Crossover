"""Current CF context/mapping transport census after header candidate.

One aggregate only. Genuine current boot/menu/music, no ROM or emulator.
Existing accepted CF header source is consumed without editing its files.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter,deque
from unittest.mock import patch
import argparse,json

import compose_cf_header_lag_1214 as Header

Profile=Header.Profile;T=Header.T;H=lambda b:sha256(b).hexdigest()


class Calls(Profile.Main.Calls):
    def __init__(self):
        super().__init__();self.routes=Counter();self.context_cycles=Counter();self.context_ops=Counter();self.previous=deque(maxlen=6)
    def run(self,c,stop):
        step=c.step
        def observed():
            where=T.point(c);m=c.memory
            if where==(2,0xca0b):
                meta=m.ram[2];target=meta[0x2ec]|meta[0x2ed]<<8;bank=meta[0x2ee]
                self.routes[m.rawtags[1],bank,target,self.previous[-1]if self.previous else(-1,0)]+=1
            before=c.processorCycles;out=step()
            if where[0]==2 and 0xca0b<=where[1]<=0xca43:
                self.context_cycles[where[1]]+=c.processorCycles-before;self.context_ops[where[1]]+=1
            self.previous.append(where);return out
        with patch.object(c,'step',observed):super().run(c,stop)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    raw=T.ROM.read_bytes();image=Header.transform(raw)
    q=dict(passed=False,installed_SHA256=H(raw),profiled_SHA256=H(image),source_only=True,Mesen=False,ROM_files=0,rows=[],
           bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,Header.__file__,Profile.__file__)})
    path=args.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['CF_context_transport']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.W,'ControllerBus',Profile.Bus64),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        for name in('BURNS','IRON'):
            m=T.Q.P.start(image,name)
            for _ in range(4):T.clear(m);T.B.main_step(m,0,Profile.Main.Calls())
            for phase,pad,warm in(('idle',0,0),('attack',64,8)):
                for _ in range(warm):T.clear(m);T.B.main_step(m,pad,Profile.Main.Calls())
                T.clear(m);calls=Calls();main,nmi=T.B.main_step(m,pad,calls)
                routes=[dict(origin=o,target_bank=b,target=f'{p:04X}',entry_caller=list(caller),calls=n,same_bank=o==b)
                        for(o,b,p,caller),n in sorted(calls.routes.items())]
                row=dict(name=name,phase=phase,Main=main,NMI=nmi,routes=routes,transport_cycles=sum(calls.context_cycles.values()),
                         transport_instructions=[dict(PC=f'{p:04X}',cycles=n,calls=calls.context_ops[p])for p,n in sorted(calls.context_cycles.items())],
                         completed=Profile.Main.summary(calls.closed,60))
                q['rows'].append(row);save();print('CF_CONTEXT_TRANSPORT',name,phase,row['transport_cycles'],json.dumps(routes,separators=(',',':')),flush=True)
    q['passed']=True;save()


if __name__=='__main__':main()
