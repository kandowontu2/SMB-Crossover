"""Can the faster turtle driver itself link in conditional Darkwing bank-50 gaps?
No physical allocation. Two 8 KiB score views still use the original test fixture.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json

import component_tmnt_fast_mixer_1211 as M
import run_wwf_continuous_1212 as Latest

ROOT,H=M.ROOT,M.H
OUT=ROOT/'build/tmnt-player-1212/receipt.json'
DW=ROOT/'docs/qa/dw-space-1212.json'
FAST=ROOT/'docs/qa/tmnt-fast-mixer-1211.json'
SLOTS={'TN_TAIL':(0xc000,280),'TN_HEAD':(0xccb0,68),'TN_CORE':(0xcf20,2930),'TN_HELPERS':(0xda92,1256)}


@lru_cache(None)
def program():
    raw=Latest.C.compose(Latest.C.parent())
    study=json.loads(DW.read_bytes())
    old=M.program()
    assert study['passed'] and study['current_SHA256']==H(raw)==Latest.PIN and not study['lease_granted']
    assert H(DW.read_bytes())=='536914d50244dbf561c6be8a60c17d4755e1a4263d2f0350742846618f42f309'
    source=M.one(old['source'],'\nTnOriginalHead:','\n.segment "TN_HEAD"\nTnOriginalHead:')
    p=M.T.assemble(M.Joint.declarations(old['fields'])+source,SLOTS)
    bank=M.Joint.off(50,0xc000)
    before=raw[bank:bank+8192]
    view=bytearray(before)
    rows=[]
    for k,(pc,limit) in SLOTS.items():
        blob=p['images'][k]
        end=pc+len(blob)
        assert len(blob)==limit
        assert any(s['bank']==50 and s['C'][0]<=pc and end<=s['C'][1] for s in study['candidate_spans']),k
        assert all(end<=a or pc>=a+n for j,(a,n)in SLOTS.items() if j!=k)
        at=pc-0xc000
        rows.append(dict(section=k,CPU_half_open=[pc,end],file_half_open=[bank+at,bank+at+len(blob)],
                         bytes=len(blob),preimage=H(before[at:at+len(blob)]),assembled=H(blob)))
        view[at:at+len(blob)]=blob
    assert p['images']['TN_HEAD']==old['images']['TN_HELPERS'][-68:]
    assert p['images']['TN_TAIL']==old['images']['TN_TAIL']
    assert len(view)==8192 and view[0x1f80:]==before[0x1f80:]
    return dict({**old,**p},source=source,locations=rows,view=bytes(view),
                APIs={name:p['symbols']['TnNative'+name]for name in ('Init','Play','Poll')})


class LinkedMemory(M.Memory):
    def __init__(self,data,p,status=0):
        super().__init__(data,p,status)
        # Replace the entire old test layout, including any stale instructions.
        list.__setitem__(self,slice(0xc000,0xe000),p['view'])

    def __getitem__(self,at):
        if isinstance(at,int)and 0xc000<=at<0xe000:
            assert any(lo<=at<lo+n for lo,n in SLOTS.values()),('Undeclared C read',hex(self.current_pc),hex(at))
            self.reads.add(at)
            return list.__getitem__(self,at)
        return super().__getitem__(at)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,lease_granted=False,ROM_SHA256=Latest.PIN)
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        p=program()
        baseline=json.loads(FAST.read_bytes())
        assert baseline['passed'] and p['role_plan']==baseline['role_plan']
        _,_,data,_=M.T.original()
        q.update(layout=p['locations'],physical_bank=50,APIs=p['APIs'],requests=p['role_plan'],
                 conditional_bytes=sum(n for a,n in SLOTS.values()),
                 bindings={path.name:H(path.read_bytes())for path in (Path(__file__),Path(M.__file__),Path(M.T.__file__),DW,FAST)})
        print('PLAYER',q['APIs'],q['conditional_bytes'],flush=True)
        save()
        with patch.object(M,'Memory',LinkedMemory):
            q['paired']=M.pairs(data,p)
            assert q['paired']['passed'] and q['paired']['paired_calls']==baseline['paired']['paired_calls']==3084
            assert q['paired']['ordered_APU_stores']==baseline['paired']['ordered_APU_stores']
            save()
            print('PAIRS',q['paired']['paired_calls'],flush=True)
            q['finite']=M.finite(data,p)
            # The fixture uses tuples for position pairs. Compare on the
            # same JSON representation as the previous frozen receipt.
            assert json.loads(json.dumps(q['finite']))==baseline['finite']
        q.update(passed=True,scope='Player-only reassembly. 12 requests at 256 updates each plus init and finite local checks. '
                 'The two 8 KiB score windows are fixtures. No bank, RAM, host route, sample playback, hardware timing, '
                 'IRQ safety or gameplay approval. No ROM written.')
    except Exception as e:
        q['failure']=repr(e)[:450]
        raise
    finally:save()


if __name__=='__main__':main()
