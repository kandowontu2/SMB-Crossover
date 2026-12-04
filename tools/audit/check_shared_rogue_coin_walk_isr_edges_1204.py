"""Missing Rogue changed-head vector cases on explicit typed actor inputs.

Complements, never relabels, the already executed genuine empty-Main stage.
No actor or position fixture is described as controller-generated gameplay.
"""
import json
from collections import Counter

import check_shared_rogue_coin_walk_isr_1204 as Core

Q,C,T,Clone=Core.Q,Core.C,Core.T,Core.Clone

def qualify(raw,image):
    data=json.loads(Q.OUT.read_text());base=data['stages']['ISR_busy_and_normal']
    assert base['passed']and not base['limited']
    covered={r['candidate_PC']for r in base['witnesses']}
    expected={r['pc']for r in C.Study.program()['instructions']
              if C.START<=r['pc']<C.END and r['pc']not in(0xb50d,0xb510)}
    counts=Counter();dead=set();unread=set();rows=[]
    with Core.context():
        _,tr,capture=Q.capture(raw);genuine=tr.seeds[0]
        for name in('page_cross','invisible_rows','first_coin'):
            seed=Clone.clone(genuine)
            if name=='page_cross':
                seed.memory[Q.FIELDS['X']]=0
            elif name=='invisible_rows':
                seed.memory[Q.FIELDS['Y']]=0
            else:
                x=list.__getitem__(seed.memory,Q.FIELDS['X'])-list.__getitem__(seed.memory,Q.FIELDS['RadiusX'])
                y=list.__getitem__(seed.memory,Q.FIELDS['Y'])-list.__getitem__(seed.memory,Q.FIELDS['RadiusY'])
                assert 0<=x<256 and 32<=y<240
                at=T.W.address(seed.memory.bundle,'Block_Buffer_1')+((y&240)-32)+(x//16)
                seed.memory[at]=0xc2
            old,_,reference=Core.trace(seed,raw);new,points,_=Core.trace(seed,image)
            Q.endpoint(old,new,('Typed actor prefix',name))
            missing=sorted((pc,c)for pc,c in points.items()if pc in expected-covered)
            for pc,cut in missing:
                for kind,pending,normal in(('nmi',0,False),('irq',0,False),('irq',128,False),('nmi',0,True)):
                    pair=[Core.snap(reference),Core.snap(cut)]
                    for c in pair:
                        if normal:list.__setitem__(c.memory,0x139,0)
                        T.clear(c.memory);assert Core.interrupt(c,kind,pending)
                        T.execute(c,Q.stop(seed))
                    label=('TypedActorAPI',name,pc,kind,pending,normal)
                    cells,pending_cells=Core.lifetime(pair,tr.stop,label)
                    dead.update(cells);unread.update(pending_cells)
                    counts['synthetic_normal_nmi'if normal else kind+str(pending)]+=1
                    rows.append(dict(fixture=name,candidate_PC=pc,old_PC=reference.pc,vector=kind,
                        pending=pending,synthetic_ND0=normal,retired_cells=sorted(cells),remaining_unread=sorted(pending_cells)))
                covered.add(pc)
    assert expected<=covered,('Unreached source-head vector obligations',sorted(expected-covered))
    return dict(passed=True,source_CPU_only=True,Mesen=False,typed_actor_API_fixture=True,
        scope='Only newly reached page-carry, invisible-row and first-native-coin changed heads. Fixtures clone a genuine actor callback and explicitly alter declared geometry/metatile inputs; not controller-only gameplay.',
        expected_source_heads=sorted(expected),prior_actual_Main_heads=sorted({r['candidate_PC']for r in base['witnesses']}),
        full_changed_head_union=sorted(covered),additional_vector_rows=rows,vectors=dict(counts),
        retired_cells=sorted(dead),remaining_unread=sorted(unread),dead_read_before_overwrite=0,
        exact_callback_current_and_next_Main_all_state_and_ordered_IO=True)

if __name__=='__main__':
    raw=C.ROM.read_bytes();image=C.compose(raw);data=json.loads(Q.OUT.read_text())
    assert 'ISR_edge_heads'not in data['stages']
    data['stages']['ISR_edge_heads']=qualify(raw,image);Q.save(data)
    print('ROGUE_COIN_ISR_EDGES '+json.dumps({k:data['stages']['ISR_edge_heads'][k]
        for k in('passed','vectors','retired_cells')},separators=(',',':')),flush=True)
