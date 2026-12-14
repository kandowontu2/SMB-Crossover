"""Private current CF four-byte paired-header experiment, memory only.

The full loader copy/verify, full published fingerprint and variant check
remain. Only recurring initialized CF admission reads stop after identity
bytes0..3. Corrupted/stale header tails and arbitrary raw tuples are outside
this proposed typed lifetime contract; qualification is a separate stage.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json

import study_cf_main_hot_lag_1214 as Profile

T=Profile.Main.T;H=lambda b:sha256(b).hexdigest()
PARENT='d97a43f79298d25f0666b2df50f061d12cda4ae8317644e8f9ac3c10b5d4ed81'
PAYLOAD=2006032;BYTES=24576;INNER=2022048;OUTER=573315
OLD_PAYLOAD='c16790d3d286d2c0042c443527ed42d568a9739fdd7c27e5b6d923e829260779'
OLD_COOKIE=bytes.fromhex('a71f0005c16790d3d286d2c0042c4435')


def program(raw):
    # Normalize the sole owned carrier byte before binding the entire old
    # payload. This works from parent or installed candidate and never reads
    # a mutable ROM path or a historical reconstruction graph.
    payload=bytearray(raw[PAYLOAD:PAYLOAD+BYTES]);assert len(payload)==BYTES
    assert payload[INNER-PAYLOAD]in(15,3)
    payload[INNER-PAYLOAD]=15;assert H(payload)==OLD_PAYLOAD
    payload[INNER-PAYLOAD]=3
    cookie=bytes.fromhex('a71f0005')+sha256(payload).digest()[:12]
    return ((OUTER,b'\x0f',b'\x03'),(INNER,b'\x0f',b'\x03'),
            (573373,OLD_COOKIE,cookie),(642966,OLD_COOKIE,cookie))


def transform(raw,reverse=False):
    edits=program(raw);states=[]
    for at,old,new in edits:
        actual=raw[at:at+len(old)];assert actual in(old,new),('Foreign CF envelope',at,actual.hex())
        states.append(actual==new)
    assert len(set(states))==1,('Partial CF header layer',states)
    if states[0]==(not reverse):return bytes(raw)
    out=bytearray(raw)
    for at,old,new in edits:out[at:at+len(old)]=old if reverse else new
    return bytes(out)


def compose(raw):
    image=transform(raw);assert H(transform(image,True))==PARENT
    return image


def inverse(image):
    raw=transform(image,True);assert H(raw)==PARENT
    return raw


def normal(m):
    state=list(T.J.state(m));private=[bytearray(v)for v in state[3]]
    private[2][0x1e90]=15
    private[2][0x1fe4:0x1ff0]=OLD_COOKIE[4:16]
    state[3]=tuple(map(bytes,private));return tuple(state)


def run(output):
    raw=inverse(T.ROM.read_bytes());image=compose(raw);assert inverse(image)==raw
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,Mesen=False,
           ROM_files=0,new_RAM=0,families=[],
           journal=[dict(offset=at,before=a.hex(),after=b.hex())for at,a,b in program(raw)],
           payload_SHA256=H(image[PAYLOAD:PAYLOAD+BYTES]),
           source_SHA256=H(Path(__file__).read_bytes()),profile_source_SHA256=H(Path(Profile.__file__).read_bytes()))
    path=output/'receipt.json';combined=json.loads(path.read_bytes());combined['CF_header_trial']=q
    def save():path.write_text(json.dumps(combined,separators=(',',':'))+'\n')
    save();print('CF_HEADER_CANDIDATE',q['candidate_SHA256'],q['payload_SHA256'],flush=True)
    with T.context(),patch.object(T.W,'ControllerBus',Profile.Bus64),\
         patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        for name in('BURNS','SMITH','IRON','BEANS'):
            pair=[T.Q.P.start(source,name)for source in(raw,image)]
            assert normal(pair[0])==normal(pair[1]),(name,'Cold state excluding only deliberate code/fingerprint')
            costs=Counter();nmi_costs=Counter()
            for phase,pad in(('idle',0),('walk',1),('attack',64),('B+A',192),('release',0)):
                for tick in range(4):
                    traces=[Profile.Main.Calls(),Profile.Main.Calls()]
                    for m in pair:T.clear(m)
                    clocks=[T.B.main_step(m,pad,t)for m,t in zip(pair,traces)]
                    assert normal(pair[0])==normal(pair[1]),(name,phase,tick,'State')
                    assert traces[0].end==traces[1].end,(name,phase,tick,'Raw registers')
                    assert T.peek(pair[0],0x100,0x17b)==T.peek(pair[1],0x100,0x17b),(name,phase,tick,'Native queues/SMC')
                    assert T.peek(pair[0],0x101+traces[0].end[4],0x200)==T.peek(pair[1],0x101+traces[1].end[4],0x200)
                    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
                        assert getattr(pair[0],field)==getattr(pair[1],field),(name,phase,tick,field)
                    assert not pair[0].blocked and not pair[1].blocked
                    costs[clocks[0][0]-clocks[1][0]]+=1;nmi_costs[clocks[0][1]-clocks[1][1]]+=1
            q['families'].append(dict(name=name,Main_pairs=20,source_savings=dict(costs),NMI_savings=dict(nmi_costs)))
            save();print('CF_HEADER_FAMILY',name,dict(costs),dict(nmi_costs),flush=True)
    q['passed']=True
    q['scope']='Private finite current4-class80 Main/NMI pair comparison with active current music. Full initialized paired-header lifetime, raw flags/admission faults and exact IRQ/NMI cuts remain separate gates.'
    save();print('CF_HEADER_TRIAL_COMPLETE',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    run(ap.parse_args().output)
