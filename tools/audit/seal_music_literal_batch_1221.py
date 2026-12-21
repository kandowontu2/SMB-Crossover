"""Seal the exact batch packet and separately retained public contexts."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import qualify_music_literal_batch_1221 as Q

C,Study,Pin=Q.C,Q.Study,Q.Pin
H=lambda b:sha256(b).hexdigest()
CONTEXT_PATH='docs/qa/music-literal-batch-context-1221.json'
CONTEXT_SHA='eec0299b27013a8a40fc19bd78c33f3f90e7b076b3a6118a178596e628f34bee'
SCHEMA='music-literal-batch-context-1221/v1'
REQUIRED={'finite_literal','recipe','runtime','admission','start-BURNS','start-MINI','start-JAY','start-STEVE'}
LOCAL={'finite_literal','recipe','runtime'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    image=C.compose(raw);record=C.record(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer[Q.KEY]
    assert q['parent_SHA256']==H(raw)and q['candidate_SHA256']==H(image)
    assert q['composer_SHA256']==H(Path(C.__file__).read_bytes())and q['qualifier_SHA256']==H(Path(Q.__file__).read_bytes())
    assert set(q['stages'])==LOCAL and all(v['passed']is True for v in q['stages'].values())
    finite=q['stages']['finite_literal'];assert finite['cases']==Q.EXPECTED_CASES==112064
    assert finite['groups']==dict(all_counts_rawP=32768,count_counter_Y_dest=69120,repeated_linked_cold_page=960,allcount_threshold=9216)
    for key in('private_ready_dead_C_V_only','full_raw_join_AXYP_SP','counter_exact_at_join','NES_ADC_ignores_D','tail_callback_raw_ABI','tail_callback_live_frame'):
        assert finite[key]is True,key
    assert finite['raw_fetch']['passed']is True and finite['raw_fetch']['cases']==589824
    runtime=q['stages']['runtime'];assert runtime['cases']==32
    assert runtime['all_private_heads_hardware_NMI_off_I1']is True and runtime['all_fast_heads_hardware_NMI_off_I1']is True
    assert runtime['private_head_contexts']>0 and runtime['fast_head_contexts']>0 and runtime['public_AXYP_SP_exact']is True
    for stage in LOCAL:
        assert q['stages'][stage]['first_use_closure']==Q.closure()
    assert q['stages']['recipe']['source_record']==record and q['stages']['recipe']['EXT465_padded466']is True
    target=Pin.ROOT/CONTEXT_PATH;assert H(target.read_bytes())==CONTEXT_SHA;context=json.loads(target.read_bytes())
    assert context['schema']==SCHEMA and context['passed']is True and context['complete']is True
    assert context['parent_SHA256']==H(raw)and context['candidate_SHA256']==H(image)and context['source_record']==record
    assert set(context['stages'])==REQUIRED-LOCAL and all(v['passed']is True for v in context['stages'].values())
    sources=dict(context['sources'])
    for module in(C,Study,Q):
        source=Path(module.__file__).resolve();sources[source.relative_to(Pin.ROOT).as_posix()]=H(source.read_bytes())
    for source in(Path(__file__).resolve(),Pin.ROOT/'tools/audit/verify_native_relocation.py'):
        sources[source.relative_to(Pin.ROOT).as_posix()]=H(source.read_bytes())
    for source,digest in sources.items():assert H((Pin.ROOT/source).read_bytes())==digest,source
    for row in context['stages'].values():assert row['observed_qualifier_SHA256']in sources.values()
    q['stages'].update(context['stages'])
    q.update(qualified=True,gate_schema_version=1,required_stages=sorted(REQUIRED),
        source_contexts=dict(path=CONTEXT_PATH,SHA256=CONTEXT_SHA,schema=SCHEMA),
        source_seal=dict(sources=sources,source_record=record,packet_before_SHA256=H(bytes.fromhex(record['before_hex'])),
            packet_after_SHA256=H(bytes.fromhex(record['after_hex'])),compiled_producer_output_exact=True,
            Pin_operational_not_compiled_dependency=True),native_qualified=False,installed=False)
    outer[Q.KEY]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    target=Pin.ROOT/'docs/qa/music-literal-batch-qualification-1221.json';target.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('BATCH_SOURCE_SEALED',H(raw),H(image),H(target.read_bytes()),len(sources),flush=True)


if __name__=='__main__':main()
