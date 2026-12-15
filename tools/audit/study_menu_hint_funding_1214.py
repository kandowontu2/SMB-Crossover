"""Propose a compact transient blank-hint writer and prove its real callers.

The CF fallback keeps exactly its current20 blank cells. Other current hint
contents may differ before MenuPreviewBudget removes them. No validator,
initial direct legend, Sonic guard, ROM file or resource grant is changed.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_lives_portraits_1214 as I
import qualify_empty_actor_music_m0_1214 as F

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()
START,END=0xabc2,0xac7d
OLD_SHA='17b899938b7be4bce692bd38a844b0a2e3cb881be5daf9bc42a48f6b0d4558d9'
CODE=bytes.fromhex('a9239daf04a9469db004a9149db104a000a9249db204e8c8c014d0f78a186903aaa9009daf048eae0460')
assert len(CODE)==42
AT=16+66*8192+(START&8191)


def prototype(raw):
    assert H(raw[AT:AT+END-START])==OLD_SHA
    out=bytearray(raw);out[AT:AT+len(CODE)]=CODE
    return bytes(out)


def snapshot(m):
    n=m[0x4ae];assert n<84
    return dict(queue=bytes(m[0x4af:0x4af+n+1]),queue_offset=n,OAM=T.peek(m,0x200,0x300),
        native=T.peek(m,0,0x8000),private=tuple(map(bytes,m.ram[1:8])),
        maps=(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches)))


def run(output):
    raw=I.ROM.read_bytes();image=prototype(raw)
    inventory=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['all_roster_palette_preview_pair_v2_1214']
    assert inventory['parent_SHA256']==H(raw)
    groups={}
    for name,row in inventory['rows'].items():groups.setdefault(row['slot'],[]).append((row['select_cycle'],name))
    for rows in groups.values():rows.sort()
    assert sum(map(len,groups.values()))==101
    class Bus(F.P.Bus64):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.hint_writer=None;self.hint_frames=[];self.hint_remove_calls=0;self.hint_retired_reads=[];self.hint_watch=False
        def __getitem__(self,at):
            if isinstance(at,int)and self.hint_watch and START+len(CODE)<=at<END and self.rawtags[1]==0xc2:
                self.hint_retired_reads.append((getattr(self,'hint_point',None),at))
            return super().__getitem__(at)
    class CPU(F.CurrentAuditCPU):
        def step(self):
            m=self.memory;m.hint_point=T.point(self)
            if m.rawtags[1]==0xc2 and self.pc==START:
                assert m.hint_writer is None
                stop=((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1,(self.sp+2)&255)
                m.hint_writer=dict(stop=stop,entry=[self.a,self.x,self.y,self.p,self.sp],offset=m[0x4ae])
                assert self.x==m[0x4ae],('Genuine writer gate supplies X',self.x,m[0x4ae])
            if m.hint_writer and(self.pc,self.sp)==m.hint_writer['stop']:
                m.hint_writer['return']=[self.a,self.x,self.y,self.p,self.sp]
                m.hint_frames.append(m.hint_writer);m.hint_writer=None
            if T.point(self)==(0xc2,0xbdcf):m.hint_remove_calls+=1
            return super().step()
    rows=[]
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for slot,selectors in sorted(groups.items()):
            a=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),slot)
            F.P.normal_nmi(a)
            b=N.fork(a);b.bundle=dict(b.bundle,raw=image);b.hint_watch=True
            for cycle,name in selectors:
                if cycle:
                    old=T.Q.P.O.UI.key(a,32);new=T.Q.P.O.UI.key(b,32)
                else:
                    old=N.invoke(a,'QueueSelection');new=N.invoke(b,'QueueSelection')
                assert T.Q.P.O.UI.menu_name(a)[0]==T.Q.P.O.UI.menu_name(b)[0]==name
                assert [old[k]for k in('A','X','Y','P')]==[new[k]for k in('A','X','Y','P')],('Actual caller AXYP',name,old,new)
                x,y=snapshot(a),snapshot(b)
                assert all(x[k]==y[k]for k in('queue','queue_offset','OAM','private','maps')),('Coupled menu publication',name)
                dead=set(range(0x100,0x1e1))|set(range(0x15a,0x17b))|set(range(0x4af+x['queue_offset']+1,0x503))
                delta={i for i,(u,v)in enumerate(zip(x['native'],y['native']))if u!=v}
                assert delta<=dead,('Non-retired native/prefs mutation',name,sorted(delta-dead))
                assert not b.hint_retired_reads,('Live reader of proposed writer tail',name,b.hint_retired_reads[:8])
                oldframe=a.hint_frames[-1]if a.hint_frames else None;newframe=b.hint_frames[-1]if b.hint_frames else None
                if oldframe and newframe:assert oldframe['return']==newframe['return'],('Writer return AXYP/SP',name,oldframe,newframe)
                before_remove=a.hint_remove_calls
                F.P.normal_nmi(a);F.P.normal_nmi(b)
                assert a.vram==b.vram and a.chr_latches==b.chr_latches,('Actual normal NMI published screen',name)
                rows.append(dict(name=name,slot=slot,cycle=cycle,passed=True,queue_bytes=len(x['queue']),
                    writer_return=oldframe['return']if oldframe else None,MenuRemoveHint_calls=before_remove,
                    CF_fallback_literal_Blank20_preserved=name in('BURNS','SMITH','IRON','BEANS'),
                    source_CPU_cycles=[old.get('CPU',old.get('cycles')),new.get('CPU',new.get('cycles'))]))
            print('MENU_HINT_FUNDING_SLOT',slot,len(selectors),flush=True)
    assert len(rows)==101
    result=dict(passed=True,proposal_only=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),prototype_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        current_writer=[66,START,END],replacement_bytes=len(CODE),replacement_hex=CODE.hex(),
        proposed_retired_tail=[66,START+len(CODE),END],proposed_retired_bytes=END-START-len(CODE),
        grant=False,protected_Sonic_interval=[66,0xac7d,0xaca5],retained_hint_text=[66,0xaca5,0xacb9],
        unchanged_initial_hint_gate_and_direct_legend=True,MenuQueueValidate_exact=True,rows=rows,
        typed_caller_scope='Actual32menu slots and101Select alternates from the bound current source producer, empty queue after actual normal NMI. Full queue through terminator, allOAM, maps, actor/musicWRAM1..7, public AXYP and normal-NMI published VRAM/CHR match. Only unused queue tail/retired stack/standard FRC cells may differ.',
        limits='The145B old writer tail is only proposed. Root grant and independent current reader/entry closure are required before reusing it; no arbitrary malformed queues, corrupted identities or old-savestate claim.')
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Menu_hint_writer_funding_1214']=result
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('MENU_HINT_FUNDING_ALL101',result['prototype_SHA256'],result['proposed_retired_bytes'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
