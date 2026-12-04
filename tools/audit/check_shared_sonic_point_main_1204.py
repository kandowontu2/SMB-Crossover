"""Current Sonic PointRead genuine cold/Main cost and state controls.

The two fast temporary clears/retry stores differ intentionally; only the
18 declared point output bytes are separated from ordered WRAM comparison.
Their final state is strict and their ISR consumers are a separate gate.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import check_shared_sonic_point_read_1204 as Q
import study_shared_frame_cache_costs_1203 as P

C,T,H,ROOT=Q.C,P.T,Q.H,Q.ROOT
NAMES=('SONIC','SUPER SONIC','MARIO','SAMUS ARAN','MINI MARIO')

def normalized(m,raw,image):
    values=list(T.J.state(m));ram=[bytearray(b)for b in values[3]]
    new=H(m.bundle['raw'])==C.CANDIDATE
    assert H(m.bundle['raw'])in(C.PARENT,C.CANDIDATE)
    expected=(image if new else raw)[C.Packet.COOKIE_AT:C.Packet.COOKIE_AT+16]
    if all(bytes(ram[b][0x1fe0:0x1ff0])==expected for b in(2,3)):
        p=C.program();changes=[(C.START-0xa000,p['old']['image'],p['new'])]
        for pc in(0xb7ea,0xbaeb):changes.append((pc-0xa000,bytes.fromhex('2096b5'),bytes((0x20,p['fast']&255,p['fast']>>8))))
        for at,old,after in changes:
            assert bytes(ram[3][at:at+len(old)])==(after if new else old),('Exact immutable PointRead code',hex(at))
            ram[3][at:at+len(old)]=old
        for bank in(2,3):ram[bank][0x1fe0:0x1ff0]=raw[C.Packet.COOKIE_AT:C.Packet.COOKIE_AT+16]
    values[3]=tuple(bytes(b)for b in ram)
    return tuple(values)

def equal(models,raw,image,label,ends):
    a,z=models
    assert ends[0]==ends[1],(label,'Complete Main AXYP/PC/SP',ends)
    assert normalized(a,raw,image)==normalized(z,raw,image),(label,'Complete app/private state',
        [(b,hex(i),x,y)for b in range(4)for i,(x,y)in enumerate(zip(a.ram[b],z.ram[b]))
         if x!=y and not(b==3 and(C.START-0xa000<=i<C.END-0xa000 or i in range(0x17ea,0x17ed)or i in range(0x1aeb,0x1aee)))][:16])
    assert T.peek(a,0x100,0x17b)==T.peek(z,0x100,0x17b),(label,'All native page1 globals and33SMC')
    sp=ends[0][4];assert T.peek(a,0x101+sp,0x200)==T.peek(z,0x101+sp,0x200),(label,'True live stack')
    assert a.joint_reads==z.joint_reads and a.joint_io_writes==z.joint_io_writes,(label,'Literal ordered I/O')
    assert a.ppu_log==z.ppu_log and a.joint_oam_dma==z.joint_oam_dma,(label,'PPU/OAM')
    def retained(m):return [q for q in m.ram_writes if not(q[0]==2 and 0x104<=q[1]<0x116)]
    assert retained(a)==retained(z),(label,'All ordered non-Point-output WRAM stores')
    assert not a.blocked and not z.blocked and not a.code_data_reads and not z.code_data_reads
    return {i for i in range(0x17b,0x101+sp)if list.__getitem__(a,i)!=list.__getitem__(z,i)}

def cohort(raw,image,name):
    models=[T.Q.P.start(code,name)for code in(raw,image)]
    rows=[];dead=set();counts=Counter()
    schedule=[('warm',0)]*16+[('idle',0)]*3+[('Right',1)]*3+[
        ('Right+A',0x81)]*2+[('release_A',1)]*2+[('B',0x40)]*2+[('release',0)]*4
    for index,(phase,pad)in enumerate(schedule):
        traces=[];costs=[]
        for m in models:
            T.clear(m);tr=P.Cost('Main');costs.append(T.B.main_step(m,pad,tr));traces.append(tr)
        cells=equal(models,raw,image,(name,index,phase),[t.end for t in traces]);dead.update(cells)
        delta=traces[0].cycles-traces[1].cycles;counts[delta]+=1
        rows.append(dict(index=index,phase=phase,pad=pad,source_Main_cycles=[t.cycles for t in traces],
            saving=delta,source_NMI_cycles=[q[1]for q in costs],
            old_Point_calls=sum(q['calls']for key,q in traces[0].closed.items()if key==(3,C.START)),
            new_fast_calls=sum(q['calls']for key,q in traces[1].closed.items()if key==(3,C.program()['fast'])),
            public_retry_calls=sum(q['calls']for key,q in traces[1].closed.items()if key==(3,C.START)),
            DEC_abs_executions=[t.opcodes[0xce]for t in traces],retired_cells=sorted(cells),
            point_output_store_counts=[sum(q[0]==2 and 0x104<=q[1]<0x116 for q in m.ram_writes)for m in models]))
    return dict(passed=True,name=name,separate_cold_menu_Start_images=2,Main_pairs=len(rows),rows=rows,
        cycle_saving_histogram=dict(counts),retired_cells=sorted(dead),
        all18_final_point_outputs_and_all_other_app_state_strict=True,
        only_exact_immutable_component_code_and_cookies_normalized=True,
        intentionally_changed_ordered_WRAM_scope='Exactly physicalRAM2:0104..<0116, the18 PointRead output fields. Final full state is exact; no native/scratch/footer/SP field is removed.',
        source_scope='Actual upstream controller A/B edges in genuine constructed worlds. No forced actors/power/motion, no asynchronous-vector/native-FPS claim.')

def bindings():
    paths={Path(__file__).resolve()}
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    return {str(path):H(path.read_bytes())for path in sorted(paths)}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--names',nargs='+',choices=NAMES,default=['SONIC','SUPER SONIC']);args=ap.parse_args()
    raw=C.ROM.read_bytes();image=C.compose(raw);data=json.loads(Q.OUT.read_text())
    with T.context():
        for name in args.names:
            key='Main_'+name;assert key not in data['stages']
            data['stages'][key]=cohort(raw,image,name)
            current=bindings()
            for path,digest in data['bindings'].items():assert current.get(path,digest)==digest
            data['bindings'].update(current)
            with Q.OUT.open('w',encoding='utf-8',newline='\n')as stream:json.dump(data,stream,separators=(',',':'));stream.write('\n')
            row=data['stages'][key]
            print('SONIC_POINT_MAIN '+json.dumps(dict(name=name,passed=True,Main_pairs=row['Main_pairs'],
                saving=row['cycle_saving_histogram'],retired=row['retired_cells'],receipt_SHA256=H(Q.OUT.read_bytes())),separators=(',',':')),flush=True)
