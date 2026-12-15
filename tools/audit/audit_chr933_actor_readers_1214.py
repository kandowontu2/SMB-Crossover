"""Rebind current native actor domains for the proposed CHR933 suffix.

This is a reader exclusion, not an allocation. Zelda/music ownership remains
the separate current audio audit's obligation.
"""
from pathlib import Path
from hashlib import sha256
import inspect,json,argparse
import audit_cf_carrier_readers_1214 as A
import compose_bowser_ff_carrier_alias_1214 as B

H=lambda b:sha256(b).hexdigest()

def review(raw):
    # Reuse only the exact54 current-table rebinding prefix. Do not restore
    # or execute the historical CF payload/compiler/dependency graph.
    text=inspect.getsource(A.review).split('    # The preexisting graphics publisher',1)[0]
    text+='    return dict(tables=tables,more=more,domains=domains)\n'
    scope=dict(vars(A),TARGET={933});exec(compile(text,__file__+'::current54tables','exec'),scope)
    result=scope['review'](raw);domains=result['domains']
    expected=bytearray(B.OLD);expected[B.CHANGE-B.START]=0x9d
    assert raw[B.off(B.START):B.off(B.END)]==expected
    before={name:values for name,values in domains.items()if 933 in values}
    assert set(before)=={'Bowser cold','Bowser exact original cold'},before
    actual=[927,928,929,930,931,932,925,934]
    for name in before:domains[name]=actual
    intersections={name:values for name,values in domains.items()if 933 in values}
    assert not intersections
    # The later CF carrier/atlas replacement is entirely above this target.
    domains['Current CF exact code source']=list(range(935,950))
    domains['Current CF all body/shot publications']=list(range(950,959))
    assert not any(933 in values for values in domains.values())
    tail=raw[1048592+933*1024+613:1048592+934*1024]
    assert tail==b'\xff'*411
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,allocation_granted=False,
        current_SHA256=H(raw),proposed_physical_CHR=933,proposed_offsets=[613,1024],
        suffix_SHA256=H(tail),current_table_bindings=54,retained_native_domains=len(domains),
        former_Bowser_only_intersections=before,actual_current_Bowser_pages=actual,
        mapper=dict(bank=36,CPU=[B.START,B.END],bytes=bytes(expected).hex(),source_SHA256=H(Path(B.__file__).read_bytes())),
        native_actor_foreign_intersections=intersections,
        scope='Normal initialized typed actor/publication domains and current54table rebinding. Current Bowser row6 aliases925;933 is excluded from native actor code/graphics reads. CHR933 Zelda archive/music readers and RAM4 workspace are not qualified here, and this grants no storage.',
        bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,A.__file__,A.LEDGER,A.Keepers.__file__)})

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=A.Resident.M.ROM.read_bytes();q=review(raw);path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['CHR933_actor_reader_exclusion_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n');print(json.dumps({k:q[k]for k in('passed','current_table_bindings','retained_native_domains','native_actor_foreign_intersections')},separators=(',',':')))
