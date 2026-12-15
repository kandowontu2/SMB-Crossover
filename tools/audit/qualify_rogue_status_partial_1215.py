"""Actual guarded status API/caller/interrupt tests of the ungranted29B fit."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import audit_rogue_status_funding_1215 as Audit
import study_cf_main_hot_lag_1214 as Profile
import qualify_empty_actor_music_m0_1214 as Current
import qualify_lives_portrait_isr_1214 as Isr
import compose_rogue_status_partial_1215 as Compose

T,N,W=Profile.Main.T,Profile.Main.T.N,Profile.Main.T.W
ACTIVE=None


class CPU(Current.CurrentAuditCPU):
    def step(self):
        m=self.memory
        if ACTIVE is not None and T.point(self)==(0xf9,Audit.START):
            assert m[0x6002]==2 and m[0x5fee]==1,'Actual guarded row138 predicate'
            ACTIVE['entries'].append(dict(AXYP_SP=T.regs(self),safeA=m[0x16a]))
        producer=(m.rawtags[1]==0xcf and(0xb7e0<=self.pc<0xb7eb or 0xb87c<=self.pc<0xb8b8))if ACTIVE is not None else False
        leaf=(m.rawtags[1]==0xf9 and Audit.START<=self.pc<Audit.START+len(Audit.NEW))if ACTIVE is not None else False
        if ACTIVE is not None and ACTIVE['interrupts']and not getattr(m,'rogue_partial_isr',False)and(producer or leaf):
            key=m.rawtags[1],self.pc
            if key not in ACTIVE['cuts']:
                ACTIVE['cuts'].add(key)
                # Keep the live current context; each arena executes the
                # actual vector and retains the legitimate actor/music state.
                for kind in('IRQ','NMI'):
                    original=Isr.clone;arenas=[]
                    def clone(seed):
                        q=original(seed);q.rogue_partial_isr=True;arenas.append(q);return q
                    identity=(m[0x6002],m[0x5fee])
                    with patch.object(Isr,'clone',clone):row=Isr.probe(self,kind)
                    assert len(arenas)==1 and(arenas[0][0x6002],arenas[0][0x5fee])==identity
                    ACTIVE['ISR'].append(dict(tag=key[0],PC=self.pc,kind=kind,selector_restored=True,**row))
        return super().step()


def arena(seed,raw):
    m=Isr.clone(seed);m.bundle=dict(m.bundle,raw=raw)
    for slot,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(slot,tag)
    T.clear(m);return m


def endpoint(a,b,left,right,label):
    assert all(left[k]==right[k]for k in('A','X','Y','P')),('Actual full public result',label,left,right)
    diffs=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not diffs,('Exact native/queue/OAM',label,diffs[:24])
    assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram))and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert a.vram==b.vram and a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads and not a.blocked and not b.blocked


def run(raw):
    global ACTIVE
    image=bytearray(raw);image[Audit.off(121,Audit.START):Audit.off(121,Audit.END)]=Audit.NEW+b'\xea'*29;image=bytes(image)
    calls=[]
    with T.context(),patch.object(W,'ControllerBus',Profile.Bus64),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        seed=T.Q.P.start(raw,'ROGUE DAWN')
        assert (seed[0x6002],seed[0x5fee])==(2,1)
        assert W.address(seed.bundle,'HuStatus')==0xb7e0
        for entry in('HuStatus','WriteGameText'):
            for message in range(5):
                pair=[];traces=[]
                for label,code in(('parent',raw),('partial',image)):
                    m=arena(seed,code);N.put(m,VRAM_Buffer1_Offset=0,VRAM_Buffer1=0,FamilyMainCommit=1,NmiDisable=255)
                    ACTIVE=dict(entries=[],cuts=set(),ISR=[],interrupts=label=='partial'and message==0)
                    result=N.invoke(m,entry,a=message,x=17,y=30,p=0x71)
                    observed=ACTIVE;ACTIVE=None;Profile.normal_nmi(m)
                    pair.append((m,result));traces.append(observed)
                endpoint(pair[0][0],pair[1][0],pair[0][1],pair[1][1],(entry,message))
                if entry=='HuStatus':assert all(len(t['entries'])==1 for t in traces)
                calls.append(dict(entry=entry,message=message,AXYP_native_all8WRAM_OAM_queue_PPU_maps_exact=True,
                    actual_row138_entries=[len(t['entries'])for t in traces],candidate_ISR=traces[1]['ISR'],
                    reached_candidate_heads=sorted(traces[1]['cuts'])))
    interrupts=[r for call in calls for r in call['candidate_ISR']]
    assert any(not r['masked']and r['kind']=='IRQ'for r in interrupts)and any(r['kind']=='NMI'for r in interrupts)
    return dict(passed=True,arena_SHA256=Audit.H(image),actual_genuine_Rogue_menu_Start_and_four_warm_Main=True,calls=calls,
        actual_unmasked_IRQs=sum(r['kind']=='IRQ'and not r['masked']for r in interrupts),
        actual_busy_NMIs=sum(r['kind']=='NMI'for r in interrupts),minimum_SP=min(r['minimum_SP']for r in interrupts),
        scope='Current genuine initialized Rogue fields, publicHuStatus role30 and complete nativeWriteGameText messages0..4. Candidate keeps exact A0glyph stores; this is not a canonical-overwrite relaxation. Root grant required before tail reuse.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();raw=Audit.ROM.read_bytes()
    q=dict(parent_SHA256=Audit.H(raw),source_SHA256=Audit.H(Path(__file__).read_bytes()),
        audit_source_SHA256=Audit.H(Path(Audit.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,allocation_granted=False)
    q.update(run(raw));image=Compose.compose(raw)
    assert Compose.inverse(image)==raw and Compose.compose(image)==image and Compose.inverse(raw)==raw
    assert Audit.H(image)==q['arena_SHA256'],'Composer equals actual CPU-tested machine'
    child=bytearray(image);child[Compose.off(121,Compose.TAIL)]=0x60
    rejected=0
    for fn in(Compose.compose,Compose.inverse):
        try:fn(bytes(child))
        except AssertionError:rejected+=1
        else:raise AssertionError('Nested tail child must be undone first')
    assert rejected==2
    q.update(candidate_SHA256=Audit.H(image),composer_source_SHA256=Audit.H(Path(Compose.__file__).read_bytes()),
        grant_record_SHA256=Audit.H(json.dumps(Compose.grant(),sort_keys=True,separators=(',',':')).encode()),
        allocation_granted=True,source_qualified=True,exact_roundtrip_idempotent=True,tail_child_undo_order_enforced=True,
        only_changed_span=[121,Audit.START,Audit.END],released_tail=[121,Compose.TAIL,Audit.END])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Rogue_status_partial_actual_1215']=q
    funding=outer['Rogue_status_partial_funding_1215'];assert funding['source_SHA256']==q['audit_source_SHA256']and funding['primitive']['cases']==65536
    funding['source_qualified']=True;funding['allocation_granted']=True;funding['actual_proof_source_SHA256']=q['source_SHA256'];funding['remaining']='A separately qualified late helper before tail use; no full58 retirement.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('ROGUE_PARTIAL_ACTUAL '+json.dumps(dict(passed=True,IRQ=q['actual_unmasked_IRQs'],NMI=q['actual_busy_NMIs'],minimum_SP=q['minimum_SP'],grant=True,candidate_SHA256=q['candidate_SHA256'])),flush=True)


if __name__=='__main__':main()
