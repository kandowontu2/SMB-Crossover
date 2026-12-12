"""NG finite DMC graph V2: exact signed-duration fallthrough, no host mount."""
from collections import defaultdict
from pathlib import Path
import inspect
import json
import traceback

import close_ryu_dmc_descriptors_1211 as V1

B,F,ROOT,H=V1.B,V1.F,V1.ROOT,V1.H
OUT=ROOT/'build/ryu-dmc-closure-v2-1211/receipt.json'
V1_SHA='fc74c8e2a54d2120a8dcfc9a7b2b767439777b290962817ac094cfe329a662bf'


def grammar():
    assert H(Path(V1.__file__).read_bytes())==V1_SHA
    body=inspect.getsource(V1.graph)
    before="if op<0xb0:push((base,(y+1)&255,stack));continue"
    after="""if op<0xb0:
            duration=byte(0x8586+(op&63))
            if duration&128:
                # Actual82F0 BPL falls into82F2 INY, then commits82F8.
                push(((base+((y+2)&255))&65535,0,stack))
            else:push((base,(y+1)&255,stack))
            continue"""
    assert body.count(before)==1
    body=body.replace(before,after)
    states=set()
    class Observed(defaultdict):
        def __getitem__(self,key):
            if isinstance(key,tuple)and len(key)==3:states.add(key)
            return super().__getitem__(key)
    context=dict(V1.__dict__);context['defaultdict']=Observed
    exec(compile(body,str(Path(__file__).resolve())+':versioned_graph','exec'),context)
    return context['graph'],states,H(body.encode())


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,owner_granted=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        V1.F.seal();path,raw,plan=B.source();p=F.program();graph,states,grammar_hash=grammar()
        paths=[Path(__file__),Path(V1.__file__),Path(F.__file__),Path(B.__file__),path]
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths}
        tracks=sorted({plan['types'][role]['track']for role in B.ROLES}-{None})
        q['registered']=graph(raw,tracks);states.clear()
        q['all65_original_songs']=graph(raw,list(range(1,raw[6]+1)))
        assert len(states)==q['all65_original_songs']['typed_graph_states']
        maximum_y=max(y for base,y,stack in states);assert maximum_y+4<128
        negative=[]
        for base,y,stack in sorted(states):
            opcode=B.source_byte(raw,base+y)
            if not 0x80<=opcode<0xb0:continue
            duration=B.source_byte(raw,0x8586+(opcode&63))
            if duration<128:continue
            old=B.SourceMemory(raw,0)
            for at in B.STATE:list.__setitem__(old,at,0)
            old[0xf0],old[0xf1]=0x27,6;old[0xf4],old[0xf5]=base&255,base>>8;old[0xf3]=8
            B.fragment_execute(old,p,0x82cd,(0xa7,0x59,y,0x20))
            pointer=old[0x627]|old[0x628]<<8;expected=(base+y+2)&65535
            assert pointer==expected,('Actual signed-duration parser transition',hex(base),y,duration,hex(pointer),hex(expected))
            negative.append(dict(base=base,y=y,opcode=opcode,duration=duration,actual_source_next_pointer=pointer))
        assert negative
        q['grammar']=dict(passed=True,transformed_source_SHA256=grammar_hash,maximum_command_Y=maximum_y,
            no_Y_wrap_or_negative_dispatch_return=True,actual_signed_duration_source_fragments=negative,
            fix='Actualnegative duration82F0 falls through82F2, advancesYtwice and commits pointer. Both branch classes are represented exactly.',
            V1_negative='build/ryu-command-grammar-1211/receipt.json',V1_positive_claim_superseded=True)
        print('RYU_DMC_GRAPH_V2_PASS',flush=True);save()
        q['status_fragments']=V1.status_fragments(raw,p,q['registered']['DMC_descriptors'])
        # Only the closed used union is proposed in E110. The complete1024B
        # source image remains intact in the raw/source component and oracle.
        union=q['registered']['sample_union_bytes'];assert union==769
        q['sample_proposal']=dict(full1024B_raw_source_retained=True,publish_only_closed_used_union_bytes=union,
            source_physical_half_open=[0xc00,0xf01],source_CPU_half_open=[0xfc00,0xff01],
            proposed_E110_CPU_half_open=[0xf980,0xfc81],address4012_add_mod256=0xf6,
            no_write_FC81_through_FD80=True,no_FD61_through_FD80_free_space_inference=True,
            E110_ownership_or_publisher_lifetime_granted=False)
        q['outstanding']=['Actual typed F6/Rg10/raw10 host, real SFX/DMC arbitration and old-owner retirement.',
            'Source-owned E110 publishers and sample lifetimes through pause/Silence/release/reset/menu/IRQ/NMI.',
            'Full host RAM/placement/funding and native timing/audio qualification.']
        for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_DMC_CLOSURE_V2_PASS',flush=True)


if __name__=='__main__':main()
