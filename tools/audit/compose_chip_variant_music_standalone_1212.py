"""Current-safe, byte-diff Chip/Dale playlist journal for the 06f source image."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/audit'))
import component_chip_variant_music_1212 as Variant
import study_shared_chip_host_adapter_1204 as Old

H=lambda b:sha256(b).hexdigest()
OFF=Old.C.off
CURRENT=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0'
EXPECTED='d8e1140aee471a39c5d77898856d76b64efc0993c389d9577b9b982e931c2e83'
BASE_HOST_PC=0xddc7
HOST_LEASE=313
HOST_END=BASE_HOST_PC+HOST_LEASE
ENTRY_PC=0xa176
ENTRY_LEASE=31
_LAST_ROWS=None

def diff_rows(raw,bank,pc,before,after,component):
    assert len(before)<=len(after) or component!='host'
    start=OFF(bank,pc);old=raw[start:start+len(after)]
    assert len(old)==len(after),(component,len(old),len(after))
    rows=[];i=0
    while i<len(after):
        if old[i]==after[i]:
            i+=1;continue
        j=i+1
        while j<len(after) and old[j]!=after[j]:
            j+=1
        rows.append(dict(bank=bank,PC=pc+i,offset=start+i,component=component,
            before=old[i:j],after=after[i:j]))
        i=j
    return rows

def plan(raw06f):
    """Return only changed contiguous byte runs, with exact 06f preimages."""
    global _LAST_ROWS
    raw=bytes(raw06f);assert H(raw)==PARENT,('Expected exact current parent',H(raw))
    old=Old.program();new=Variant.component()
    assert len(old['host']['images']['ENTRY'])==23
    assert old['host']['images']['ENTRY']==new['host']['images']['ENTRY']
    oldhost=old['host']['images']['HOST'];newhost=new['host']['images']['HOST']
    assert len(oldhost)==263 and len(newhost)==281 and len(newhost)<=HOST_LEASE
    host_at=OFF(101,BASE_HOST_PC)
    assert raw[host_at:host_at+len(oldhost)]==oldhost
    rows=diff_rows(raw,101,BASE_HOST_PC,oldhost,newhost,'Chip/Dale host')
    # Existing original executable is the source preimage, then relinked only
    # for the new host callback addresses. Jump tables remain literal.
    for name in ('CH23_ORIGINAL_CODE','CH23_ORIGINAL_JUMP_SOURCE','CH23_ORIGINAL_JUMP_TARGET'):
        before=old['core']['images'][name];after=new['core']['images'][name]
        orig=next(k for k,v in Old.Chip.SEGMENTS.items() if v==name)
        pc=Old.Chip.Core.LAYOUT[orig][0];bank=100 if pc<0xc000 else 101
        at=OFF(bank,pc);assert raw[at:at+len(before)]==before,(name,'current source preimage')
        rows.extend(diff_rows(raw,bank,pc,before,after,name))
    assert len(new['core']['images']['CH23_ORIGINAL_CODE'])==2676
    assert sum(len(r['after']) for r in rows if r['component']=='CH23_ORIGINAL_CODE')==5
    assert not any(r['component'].endswith('JUMP_SOURCE') or r['component'].endswith('JUMP_TARGET') for r in rows)
    rows.sort(key=lambda r:r['offset'])
    for a,b in zip(rows,rows[1:]):
        assert a['offset']+len(a['before'])<=b['offset'],('overlapping source diff',a,b)
    _LAST_ROWS=tuple(rows)
    candidate=apply(raw)
    assert H(candidate)==EXPECTED,('Variant candidate binding',H(candidate))
    return _LAST_ROWS

def _rows():
    global _LAST_ROWS
    if _LAST_ROWS is None:
        raw=CURRENT.read_bytes();assert H(raw)==PARENT
        plan(raw)
    return _LAST_ROWS

def apply(image):
    """Apply the current component's minimal byte diff to a matching image."""
    raw=bytes(image);out=bytearray(raw)
    for r in _rows():
        a=r['offset'];z=a+len(r['before'])
        assert raw[a:z]==r['before'],('Chip variant source preimage',r['component'],hex(r['PC']))
        out[a:z]=r['after']
    return bytes(out)

def inverse(image):
    """Undo only the Chip/Dale diffs; preserve unrelated composed bytes."""
    raw=bytes(image);out=bytearray(raw)
    for r in reversed(_rows()):
        a=r['offset'];z=a+len(r['after'])
        assert raw[a:z]==r['after'],('Chip variant source postimage',r['component'],hex(r['PC']))
        out[a:z]=r['before']
    return bytes(out)

def verify():
    raw=CURRENT.read_bytes();rows=plan(raw);candidate=apply(raw);restored=inverse(candidate)
    assert restored==raw and H(restored)==PARENT
    old=Old.program();new=Variant.component()
    entry=OFF(115,ENTRY_PC)
    assert old['host']['images']['ENTRY']==new['host']['images']['ENTRY']==raw[entry:entry+23]
    assert raw[entry:entry+ENTRY_LEASE]==candidate[entry:entry+ENTRY_LEASE]
    assert 'jmp $bd79' in old['host']['source']
    # 281 bytes end at $DEE0. Keep the 32 host-tail bytes and the adjacent
    # $DF00 byte literal as requested by the owner (33 bytes total).
    tail_start=OFF(101,BASE_HOST_PC+len(new['host']['images']['HOST']))
    tail_end=OFF(101,0xdf01)
    assert raw[tail_start:tail_end]==candidate[tail_start:tail_end]
    target=OFF(101,0xdf00)
    assert raw[target:target+43]==candidate[target:target+43]
    rows_json=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],component=r['component'],
        before_hex=r['before'].hex(),after_hex=r['after'].hex()) for r in rows]
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(candidate),restored_SHA256=H(restored),
        inverse_exact=True,changed_bytes=sum(len(r['after']) for r in rows),diff_runs=len(rows),
        rows=rows_json,host_old_bytes=263,host_new_bytes=281,host_lease_bytes=HOST_LEASE,
        preserved_tail_half_open_PC=[BASE_HOST_PC+281,0xdf01],preserved_tail_bytes=33,
        entry_bytes=31,entry_fallback_unchanged=True,core_code_bytes=2676,
        core_callback_changed_bytes=5,jump_tables_unchanged=True,
        changed_components=['bank101:$DDC7 host','bank101:$D1B0 original callback operands'],
        build_file_outputs=0)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    q=verify();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CHIP_VARIANT_JOURNAL '+json.dumps({k:q[k] for k in ('passed','candidate_SHA256','changed_bytes','diff_runs','inverse_exact','preserved_tail_bytes')},separators=(',',':')),flush=True)

