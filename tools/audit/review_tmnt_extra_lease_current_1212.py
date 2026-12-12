"""Current typed keeper exclusion for three proposed A107 score extents.

Source/domain rebinding only. No allocation, replacement bytes or ROM output.
"""
from pathlib import Path
import json
import traceback
import recover_music_playlist_followup_parent_1212 as Recovery
import compose_parodius_events_1212 as Pa
import compose_ff_transport_1212 as Transport
import compose_tmnt_packed_1212 as Packed
import check_tmnt_kirby_holes_1212 as Holes
import component_sunny_joint_host_1212 as Host

ROOT,H,ROM=Recovery.ROOT,Recovery.H,Recovery.ROM
CURRENT=Recovery.CURRENT
OUT=ROOT/'build/tmnt-extra-lease-review-1212/receipt.json'
SPANS=((107,0xb01b,0xb3a0),(107,0xb6d2,0xb959),(107,0xbabb,0xbdee))
FROZEN=ROOT/'docs/qa/kirby-page8-read-review-1211.json'
FROZEN_SHA='0e76a27d3c423cdd4e374e9e0e8b19dddfd9ef399f2edf5227c8a87c65bb5d76'
off=Packed.off


def current():
    raw=ROM.read_bytes()
    if H(raw)==Recovery.PARENT:raw=Recovery.C.compose(raw)
    assert H(raw)==CURRENT
    parent06f=Recovery.recover(raw)
    parent4fa=Recovery.Sunny.Prior.recover(parent06f)
    parent07a=Pa.inverse(parent4fa)
    parent0cca=Transport.inverse(parent07a)
    assert H(parent0cca)==Transport.PARENT
    return raw,dict(current=H(raw),Sunny06f=H(parent06f),Parodius4fa=H(parent4fa),FF07a=H(parent07a),TMNT0cca=H(parent0cca))


def keeper_review(raw):
    blob=FROZEN.read_bytes();assert H(blob)==FROZEN_SHA
    proof=json.loads(blob);assert proof['passed']and proof['complete']
    source=Holes.C.Kirby.V1.source()[0][128:]
    reads={bank:set()for bank in range(104,109)};bindings=[]
    for track,row in proof['tracks'].items():
        for domain in row['ROM_data_domains']:
            bank=domain['bank']
            for a,z in domain['CPU_half_open']:
                original=source[(bank-104)*8192+(a&8191):(bank-104)*8192+(a&8191)+(z-a)]
                actual=raw[off(bank,a):off(bank,a)+(z-a)]
                assert actual==original,('Current Kirby reachable source data changed',track,bank,hex(a),hex(z))
                reads.setdefault(bank,set()).update(v&8191 for v in range(a,z))
                bindings.append((int(track),bank,a,z,H(actual)))
    static=[]
    for row in proof['static']['executable_and_literal_tables']:
        a,z=row['CPU'];actual=raw[off(108,a):off(108,a)+(z-a)]
        assert H(actual)==row['SHA256'],('Current Kirby executable/static table changed',row['segment'])
        static.append(dict(segment=row['segment'],CPU=[a,z],SHA256=H(actual)))
    intersections=[]
    for bank,a,z in SPANS:
        overlap=sorted(set(range(a&8191,(z&8191) or 8192))&reads[bank])
        assert not overlap,('Kirby keeper collision',bank,hex(a),overlap[:12])
        assert Holes.proposed(bank,a)and Holes.proposed(bank,z-1)
        intersections.append(dict(bank=bank,CPU=[a,z],bytes=z-a,Kirby_data_intersections=0,
            current_SHA256=H(raw[off(bank,a):off(bank,a)+(z-a)])))
    # Bind the actual present A102 host, including source clear/init and the
    # registered Kirby table, rather than assuming the old A102 PC layout.
    p=Host.program();s=p['symbols'];host_spans=[]
    for name,image in p['a']['images'].items():
        pc=p['slots'][name][0];assert raw[off(102,pc):off(102,pc)+len(image)]==bytes(image),(name,'Current A102 differs')
        host_spans.append(dict(name=name,PC=pc,bytes=len(image),SHA256=H(image)))
    table=s['JKirbyTracks'];tracks=list(raw[off(102,table):off(102,table)+12])
    assert set(tracks)==set(map(int,proof['tracks']))
    code=p['sources']['a']
    assert 'JClearWork:' in code and 'sta $7600,x' in code and 'sta $7700,x' in code
    return dict(passed=True,current_registered_tracks=tracks,registered_tracks=len(tracks),
        complete_recurrence_source_bindings=len(bindings),all_reached_current_data_bytes_original=True,
        source_data_bytes_by_bank={b:len(v)for b,v in reads.items()},current_C108_static=static,
        current_A102_compiled_spans=host_spans,host512B_work_clear_source_bound=True,
        proposed_extents=intersections,full_replay_repeated=False,
        scope='Existing complete deterministic registered Kirby/Meta source recurrence domains rebound to exact current read bytes/static code and current initialized host table/clear. No direct old FX API, corrupt pointer, prior savestate or arbitrary asynchronous admission claim.')


def other_keepers(raw):
    descriptor=raw[off(38,0xc0fc):off(38,0xc0fc)+198]
    roots=[(descriptor[i]&127,descriptor[66+i]+256*descriptor[132+i])for i in range(66)]
    assert not any(bank==107 for bank,pc in roots),('Legacy66 bank107 root',[(i,r)for i,r in enumerate(roots)if r[0]==107])
    public=[];bank79=raw[off(79,0xa000):off(79,0xa000)+8192]
    for i in range(144):
        ix=bank79[0x1975+i];bank=bank79[0x1a33+ix]&127
        if bank==107:public.append(i)
    assert not public,('Public bank107 entries',public)
    rda=[]
    for kind,count,bo,ho in Holes.Review.Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127==107:rda.append((kind,i,raw[ho+i]))
    assert not rda,('RDA bank107 entries',rda)
    src,actual=Packed.plan();retained107={a for a in actual if 0xa000<=a<0xc000}
    for bank,a,z in SPANS:assert not retained107.intersection(range(a,z)),('Current TMNT score keeper collision',hex(a),hex(z))
    original=Packed.M.T.original()[2];compared=0
    for at in retained107:
        assert raw[off(107,at)]==original[actual[at]-0x8000],('Current packed score source changed',hex(at))
        compared+=1
    return dict(passed=True,current66_legacy_descriptor_banks_exclude107=True,descriptor_table_SHA256=H(descriptor),
        public144_targets_in107=public,RDA224_targets_in107=rda,current_Tmnt107_retained_bytes=compared,
        exact7229_byte_retained_map_source_bound=True,proposed_intersections_current_Tmnt=0,
        scope='Current registered legacy/public/RDA descriptor roots and exact current native TMNT retained data map; no malformed or synthesized callback claim.')


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,lease_granted=False,allocation_granted=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw,chain=current();q.update(current_SHA256=H(raw),recovery_chain=chain,source_SHA256=H(Path(__file__).read_bytes()),
            proposed_extents=SPANS,total_proposed_bytes=sum(z-a for b,a,z in SPANS));save()
        q['Kirby_Meta']=keeper_review(raw);save()
        q['other_current_keepers']=other_keepers(raw);save()
        q.update(passed=True,normal_initialized_typed_keeper_exclusion_passed=True,
            scope='Only the three physical107 extents listed. Source-backed current keeper exclusion, no allocator decision, new score copy or extra-track playback proof.',
            remaining=['Root allocation decision.', 'Exact typed closure, relocation/read boundaries and complete source playback for additional TMNT9/12/15.',
                'Registered host/API admission, cue variation and native/IRQ tests for any later candidate.',
                'Other proposed spans such as source song4→physical104:91CC..<949E are excluded from this review; its reported12B collision is not cleared.'],
            bindings={str(p.relative_to(ROOT)):H(p.read_bytes())for p in(Path(__file__),FROZEN,Path(Holes.__file__),Path(Packed.__file__),
                Path(Host.__file__),Packed.FULL,ROOT/'docs/qa/tmnt-kirby-holes-1212.json')})
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('TMNT_EXTRA_LEASE_REVIEW',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
