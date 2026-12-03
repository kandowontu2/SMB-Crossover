"""Complete FF HotDraw return proof, separate from frozen prefix admission.

One optional aggregate writer; no ROM or per-case fixture outputs. Retired
stack differences remain literal and require the independent future-reader
gate. Only three source-bound completed old callback maps are normalized.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import sys

import check_shared_ff_hot_draw_callback_1203 as B
import compose_shared_ff_window_once_1203 as Window

C,T,Clone=B.C,B.T,B.Clone
ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/'build/shared-ff-window-once-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
SOURCE=Path(__file__).read_bytes()


def bindings():
    files={Path(m.__file__).resolve()for name,m in tuple(sys.modules.items())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or name.startswith('py65'))}
    files.add(C.SOURCE)
    return {str(p):H(p.read_bytes())for p in sorted(files)}


def flush(name,result,before):
    assert Path(__file__).read_bytes()==SOURCE
    assert all(H(Path(p).read_bytes())==h for p,h in before.items())
    data=json.loads(OUTPUT.read_text())
    assert data['component']=='ff-hot-draw-1203'and data['candidate_SHA256']==C.CANDIDATE
    assert name not in data['stages'],'Completed stage is immutable'
    data['stages'][name]=dict(result=result,executed_checker_SHA256=H(SOURCE),
        executed_checker_source=SOURCE.decode(),bindings=before,pre_post_python_dependencies_verified=True)
    with OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_CALLBACK_STAGE '+json.dumps(dict(stage=name,SHA256=H(OUTPUT.read_bytes()),
        bytes=OUTPUT.stat().st_size,pairs=result['pairs'],pending=result['retired_pending_union'])),flush=True)


def qualify(raw,name='FF FIGHTER'):
    image=C.compose(raw);completed,trace,entry=B.capture(raw,name)
    seed=trace.seeds[0];stop,saved=B.callback_stop(seed)
    assert seed.memory.bundle['raw']==raw
    old_cookie=Window.cookie(Window.inverse(raw))
    stale=tuple((i,a^b)for i,(a,b)in enumerate(zip(Window.cookie(raw),old_cookie))if a!=b)
    assert stale
    cases=[('natural',None,None,())]
    cases +=[('all_P',p,None,())for p in range(256)]
    cases +=[('varied_AXY',0xf5,a,())for a in(0,1,22,85,127,128,167,255)]
    cases +=[('header_fault',0xf5,None,((i,1),))for i in range(16)]
    cases +=[('stale_build_cookie',0xf5,None,stale)]
    costs=Counter();counts=Counter();pending=set();removed=Counter();examples=[]
    with T.context():
        for index,(kind,status,arg,edits)in enumerate(cases):
            pair=[Clone.clone(seed,code)for code in(raw,image)]
            reached=[]
            for cpu in pair:
                T.clear(cpu.memory)
                if status is not None:cpu.p=status
                if arg is not None:cpu.a,cpu.x,cpu.y=arg,(arg*17+index)&255,(arg*43+index)&255
                for offset,value in edits:cpu.memory.ram[3][0x1fe0+offset]^=value
                private=[]
                def watch(c):
                    if T.point(c)[0]==3:private.append(c.pc)
                T.execute(cpu,stop,watch);reached.append(bool(private))
            assert reached[0]==reached[1]==(not edits),(kind,reached)
            cells,maps=B.endpoint(pair,(name,kind,index),saved)
            pending.update(cells);removed.update(tuple(q)for q in maps)
            counts[kind]+=1;costs[pair[0].processorCycles-pair[1].processorCycles]+=1
            if edits:assert not(pair[0].p|pair[1].p)&1
            if kind=='natural':examples.append(dict(kind=kind,endpoints=[T.regs(c)for c in pair],
                cycles=[c.processorCycles for c in pair],retired_cells=cells,removed_mapper_events=maps))
    assert sum(counts.values())==282
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),name=name,pairs=sum(counts.values()),
        cases=dict(counts),cycle_saving_histogram=dict(costs),natural_entry=entry,examples=examples,
        full_AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_IO_PPU_OAM=True,
        removed_mapper_event_histogram={f'{address:04X}:{value:02X}':count for(address,value),count in sorted(removed.items())},
        removed_mapper_oracle='For each completed genuine selected22 callback, remove only old first5115=FC,second5115=CF,andpenultimate5115=CF; oldfinalmap andnewfinalmap equal original savedA bank. Every other orderedI/O read/write and private write remains strict.',
        public_all16_header_byte_faults_and_stale_cookie_reject_without_private_execution=True,
        retired_pending_union=sorted(pending),retired_history_not_claimed_overwritten=True,
        future_stack_reader_gate_required=True,
        scope='Actual completed-world FF callback plus allP, variedAXY and explicitly mutated header API cases. No ISR, nextMain or native-cadence claim.',
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,B.__file__,C.__file__,Window.__file__)})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',default='FF FIGHTER')
    parser.add_argument('--save',action='store_true');args=parser.parse_args()
    raw=B.parent_input();before=bindings();result=qualify(raw,args.name)
    if args.save:flush('callbacks_'+args.name.replace(' ','_'),result,before)
    else:print('FF_HOT_CALLBACKS '+json.dumps(result,separators=(',',':')),flush=True)
