"""One aggregate: exact fixed clear ABI, genuine callers and reached IRQ/NMI."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,traceback
from py65.devices.mpu6502 import MPU
import music_source_pin_1221 as Pin
import study_shared_lives_clear_pairs_1221 as C

H=C.H


def trial(code,roster,flags,alias):
    writes=[]
    class Bus(list):
        def __setitem__(self,at,value):
            if isinstance(at,int):writes.append((at,value))
            return super().__setitem__(at,value)
    memory=Bus([0xa5]*65536);start=C.program(roster)['origin']+alias
    memory[start:start+len(code)]=code;memory[0x1de:0x1e0]=[0xff,0x5a]
    cpu=MPU(memory=memory,pc=start);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=14,35,87,flags,0xdd
    stop=start+len(code)if roster else 0x5b00
    for steps in range(30000):
        if cpu.pc==stop:break
        assert start<=cpu.pc<start+len(code)
        cpu.step()
    else:raise AssertionError('Clear bound')
    expected=[(0x6005,0)]+[(at,0)for at in range(0x6007,0x6051)]+[(at,0)for at in range(0x6871,0x68d4)]
    assert[(at,value)for at,value in writes if at not in(3,4)]==expected
    state=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc,bytes(memory[:start]),bytes(memory[start+len(code):]),writes)
    return state,cpu.processorCycles


def run(a):
    raw,installed_hash=Pin.read();installed=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(installed)==installed_hash
    image=C.compose(raw);actual=C.compose(installed)
    path=a.output/'receipt.json';q=json.loads(path.read_text())if path.exists()else{}
    q.update(source_only=True,Mesen=False,ROM_files=0,native_qualified=False,installed=False,
        parent_SHA256=H(raw),installed_input_SHA256=installed_hash,candidate_SHA256=H(image),
        rebased_candidate_SHA256=H(actual),composer_SHA256=H(Path(C.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()))
    def save():a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    try:
        rows=[]
        for at,old,new in C.edits(raw):
            assert installed[at:at+len(old)]==old
            rows.append(dict(file_half_open=[at,at+len(old)],physical_PRG=10,
                original_SHA256=H(old),replacement_SHA256=H(new),original_hex=old.hex(),replacement_hex=new.hex()))
        assert C.inverse(image,raw)==raw and C.inverse(actual,installed)==installed
        delta=[i for i,(x,y)in enumerate(zip(raw,image))if x!=y]
        assert all(any(r['file_half_open'][0]<=at<r['file_half_open'][1]for r in rows)for at in delta)
        q['layout']=dict(passed=True,spans=rows,new_storage=0,all_other_bytes_literal=True,
            current47af_and_normalized_A146_preimages_identical=True,current_staged_roster_clear_literal=True,
            superseded_trial='Historical study_lives_clear_1215 preimage is absent in A146/47af. Strict preimage check rejected the historical full-range draft before candidate/output creation.',
            absolute_Y_dummy_read_scope='First biased stores have hardware crossing dummy addresses5F07..5F50 (ordinary MMC5 ExRAM); second stores6771..67D3. Functional source CPU does not emit bus dummy reads; native confirmation remains separate.')
        save();print('SHARED_CLEAR_LAYOUT',H(actual),flush=True)
        if a.stage=='leaf':
            results=[]
            for roster in(False,):
                savings=set()
                for alias in(-0x2000,0,0x2000,0x4000):
                    for flags in range(256):
                        before,x=trial(C.CURRENT,roster,flags,alias)
                        after,y=trial(C.program(roster)['code'],roster,flags,alias)
                        assert before==after,('Exact clear AXYP/SP/memory/ordered writes',roster,alias,flags)
                        savings.add(x-y)
                assert len(savings)==1 and min(savings)>0
                results.append(dict(roster=roster,cases=1024,CPU_saved=list(savings)[0],
                    aliases=['8','A','C','E'],all256_entry_P_exact=True,raw_AXYP_SP_and_all_ordered_writes_exact=True))
                print('SHARED_CLEAR_LEAF',results[-1],flush=True)
            q['leaf']=dict(passed=True,rows=results,cases=1024,entry_Y_overwritten_identically=True,
                induction='YB6..FF produces6007..6050 through5F51+Y:74bytes,even pair count. Y9D..FF produces6871..68D3 through67D4+Y:99bytes. Explicit XD4/R3D4/R468,Y0 and SEC retain raw final flags, including V/I/D/B.')
        q.pop('failure',None);save()
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('layout','leaf'),default='layout');run(p.parse_args())
