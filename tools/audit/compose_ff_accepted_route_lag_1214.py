"""Current FF accepted-key routing candidate; no ROM writer or emulator.

The retained fifteen-key membership/trap completes before the FF route.
Current18-edit source-owned layout comes from the earlier unfitted study;
this new module binds82ae and measures its actual current effect.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
import argparse,json

import study_shared_ff_accepted_route_1203 as Study
import study_shared_main_calls_1203 as Main

ROOT=Path(__file__).resolve().parents[2]
PARENT='82ae8f9fa4fdecca3f4206654092ed3532ee9827f9aeaada44fa6f660da80807'
H=lambda data:sha256(data).hexdigest()
T=Main.T


@lru_cache(None)
def program():
    raw=T.ROM.read_bytes();assert H(raw)==PARENT
    rows=Study.ledger(raw)['edits'];assert len(rows)==18
    return tuple(dict(row,offset=16+row['bank']*8192+(int(row['PC'],16)&8191))for row in rows)


def compose(raw):
    assert H(raw)==PARENT;image=bytearray(raw)
    for row in program():
        at=row['offset'];old,new=(bytes.fromhex(row[k])for k in('before','after'))
        assert raw[at:at+len(old)]==old
        image[at:at+len(new)]=new
    return bytes(image)


def inverse(image):
    raw=bytearray(image)
    for row in program():
        at=row['offset'];old,new=(bytes.fromhex(row[k])for k in('before','after'))
        assert image[at:at+len(new)]==new
        raw[at:at+len(old)]=old
    assert H(raw)==PARENT
    return bytes(raw)


def equal(pair,clocks,label):
    a,b=pair
    assert T.J.state(a)==T.J.state(b),(label,'Full application/WRAM/hardware state',
       [(hex(i),list.__getitem__(a,i),list.__getitem__(b,i))for i in range(0x8000)
        if not 0x17b<=i<0x200 and list.__getitem__(a,i)!=list.__getitem__(b,i)][:16])
    assert a.joint_last_Main==b.joint_last_Main,(label,'Raw endpoint AXYP/SP/PC')
    sp=a.joint_last_Main[4]
    assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200),(label,'Live stack')
    for field in('joint_reads','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(a,field)==getattr(b,field),(label,field)
    retained=lambda m:[r for r in m.joint_io_writes if not 0x5114<=r[0]<=0x5117]
    assert retained(a)==retained(b),(label,'Retained ordered hardware writes')
    assert not a.blocked and not b.blocked
    assert clocks[0][1]==clocks[1][1],(label,'NMI unchanged')
    return clocks[0][0]-clocks[1][0]


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();raw=T.ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),
           candidate_SHA256=H(image),new_RAM=0,journal=program(),families=[],
           bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,Study.__file__,Main.__file__)})
    args.output.mkdir(parents=True,exist_ok=True)
    def save():(args.output/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();print('FF_ACCEPTED_CANDIDATE',q['candidate_SHA256'],flush=True)
    try:
        with T.context():
            for name in('FF WHITE MAGE','FF FIGHTER','FF BLACK MAGE','FF THIEF','MARIO','PRINCE PERSIA'):
                pair=[T.Q.P.start(code,name)for code in(raw,image)]
                assert T.J.state(pair[0])==T.J.state(pair[1]),(name,'Independent cold/menu/Start')
                savings=Counter();phases=[]
                for phase,pad in(('idle',0),('walk',1),('ability',64),('jump',129),('release',0)):
                    costs=[]
                    for tick in range(4):
                        clocks=[T.B.main_step(m,pad,Main.Calls())for m in pair]
                        delta=equal(pair,clocks,(name,phase,tick));costs.append(delta);savings[delta]+=1
                    phases.append(dict(phase=phase,Main_pairs=4,saving_range=[min(costs),max(costs)],mean_saved=sum(costs)/4))
                q['families'].append(dict(name=name,phases=phases,saving_histogram=dict(savings)))
                save();print('FF_ACCEPTED_FAMILY',name,dict(savings),flush=True)
        q.update(passed=True,scope='Complete current paired Main and normal NMI from independent initialized cold/menu/Start for four FF classes plus Mario/Prince. Full endpoint/application state and retained hardware/PPU/APU/private WRAM events exact. Removed mapper transactions are not yet individually normalized; finite raw API/fault/all-data-reader and IRQ/busy-NMI gates remain pending. No native cadence or install qualification.')
    except BaseException as error:
        q['failure']=repr(error);raise
    finally:save()


if __name__=='__main__':main()
