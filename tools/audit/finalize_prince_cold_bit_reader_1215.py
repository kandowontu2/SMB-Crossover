"""Bind the frozen local transform to completed current cold/fault/ISR stages."""
from pathlib import Path
import argparse,json
import compose_prince_cold_bit_reader_1215 as Change
import study_prince_cold_bit_reader_1215 as Study

ROOT=Path(__file__).resolve().parents[2]
SOURCES=('compose_prince_cold_bit_reader_1215.py','qualify_prince_cold_bit_reader_1215.py',
    'qualify_prince_cold_bit_reader_faults_1215.py','qualify_prince_cold_bit_reader_isr_1215.py')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Study.ROM.read_bytes();image=Change.compose(raw);old,new=Change.inspect(raw),Change.inspect(image)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    stage=outer['Prince_cold_bit_reader_1215'];faults=outer['Prince_cold_bit_reader_faults_1215'];isr=outer['Prince_cold_bit_reader_ISR_1215']
    for q,name in zip((stage,faults,isr),SOURCES[1:],strict=True):
        assert q['parent_SHA256']==Change.H(raw)and q['candidate_SHA256']==Change.H(image)
        assert q['composer_source_SHA256']==Change.H(Path(Change.__file__).read_bytes())
        assert q['source_SHA256']==Change.H((ROOT/'tools/audit'/name).read_bytes())
    assert stage['complete_initialized_state_equal']and stage['cycles_saved']==1494161
    assert len(stage['cold'])==2 and all(len(q['completed'])==4 for q in stage['cold'])
    for parent,candidate in zip(stage['cold'][0]['decoder_returns'],stage['cold'][1]['decoder_returns'],strict=True):
        assert parent['stream']==candidate['stream']and parent['AXYP_SP']==candidate['AXYP_SP']
        assert parent['private_E6_E7_E8'][2]==candidate['private_E6_E7_E8'][2]
    assert faults['passed']and len(faults['faults'])==6 and len(faults['transitions'])==2
    assert faults['legacy_private_stream_read_fault']['unchanged_legacy_terminal_outcome']
    assert isr['passed']and isr['reached_cuts']==152 and isr['actual_NMI_executions']==304 and isr['minimum_SP']==170
    isolated=json.loads((ROOT/'build/global-lag-1214/dispatch.json').read_bytes())['prince_cold_bit_reader_1215']
    assert isolated['passed']and isolated['source_SHA256']==Change.H(Path(Study.__file__).read_bytes())
    assert isolated['cartridge_SHA256']==Change.H(raw)and isolated['candidate_decoder_SHA256']==Change.H(Change.NEW)
    assert len(isolated['rows'])==20 and len(isolated['actual_authenticated_Prince_streams'])==4
    assert Study.candidate(raw,inline=True)==(Change.OLD,Change.NEW)
    assert Change.inverse(image)==raw and Change.compose(image)==image and Change.inverse(raw)==raw
    assert old['packed']==new['packed']and old['chunks']==new['chunks']and old['rows']==new['rows']
    at=Change.CHR+Change.PAGES[30]*1024+Change.DECODER%1024
    allowed=set(range(at,at+254))|set(range(Change.COOKIE,Change.COOKIE+16))
    changed=[i for i,(x,y)in enumerate(zip(raw,image,strict=True))if x!=y]
    assert set(changed)<=allowed and len(changed)==51
    for start,end in((0,13),(18,27),(29,32),(34,0x85),(0xa9,254)):
        assert Change.OLD[start:end]==Change.NEW[start:end]
    # Exact public successor code: each flag is consumed only by BCS, then
    # every path either reads another flag or sets X4/8 before any X use.
    # A full byte replaces Value; dictionary nibbles discard the low4 bits.
    assert Change.NEW[0x1a:0x39]==bytes.fromhex('209cc0b020209cc0b008a2082085c04c39c0a2042085c04a4a4a4aaabdeec0')
    assert Change.NEW[0x3f:0x4c]==bytes.fromhex('a2082085c08de9c0a2082085c0')
    assert Change.NEW[0x9c:0xa3]==bytes.fromhex('a2012085c00a60')
    assert all(not q['private_reads_before_first_write']for q in stage['cold'])
    for q in stage['cold']:
        assert [q['post_decoder_private_first_writes'][str(i)]['value']for i in(0xe6,0xe7,0xe8)]==[0xb3,0x20,0x12]
        assert all(q['post_decoder_private_first_writes'][str(i)]['point'][1]==0xbfaa for i in(0xe6,0xe7,0xe8))
    binding=dict(source_qualified=True,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),sources={n:Change.H((ROOT/'tools/audit'/n).read_bytes())for n in SOURCES},
        exact_changes=dict(decoder_physical_CHR=617,decoder_page_offset=352,decoder_envelope=254,
            decoder_actual_changed_bytes=35,cookie_file_offset=Change.COOKIE,cookie_bytes=16,total_changed_bytes=len(changed),
            parent_cookie=old['cookie'].hex(),candidate_cookie=new['cookie'].hex()),
        packet=dict(pages=list(Change.PAGES),header_bytes=Change.HEAD,used=old['used'],capacity=len(Change.PAGES)*1024,
            stream_order=list(Change.ORDER),packed_SHA256=[Change.H(x)for x in old['packed']],decoded_SHA256=[Change.H(x)for x in old['chunks']],
            compact_worker_bootstrap_sprite_prefix_and_all_packed_streams_unchanged=True),
        isolated_stage=dict(source_SHA256=isolated['source_SHA256'],synthetic_cases=20,authenticated_streams=4),
        initialized_full_cold=dict(parent_cycles=stage['cold'][0]['total_source_CPU_cycles'],candidate_cycles=stage['cold'][1]['total_source_CPU_cycles'],
            cycles_saved=stage['cycles_saved'],complete_native_all8WRAM_OAM_PPU_maps_equal=True),
        private_phase=dict(X='ReadFlag privately clobbers X. Each exact successor consumes only carry and resets X4/8 before a non-flag X consumer.',
            Value='ReadFlag privately shifts Value. The next8-bit read replaces it fully; a4-bit dictionary read shifts away the unrelated lower4 bits.',
            E6_E7_E8='Private E6/E7 differ during decoding. All four public returns have identical AXYP/SP and E8. After the final stream no private-cell read precedes the exact common finalizer BFAA writes B3/20/12.'),
        failures=dict(fail_closed_cases=6,full_clean_retries=6,real_retire_other_owner_reload=2,
            legacy_scope='Permanent RAM1A000 corruption reaches the identical existing parent private error-unwind trap1904/SP188, with both headers unpublished. This patch does not repair that legacy path.'),
        interrupts=dict(reached_cuts=152,actual_busy_NMIs=304,masked_hardware_IRQ_checks=304,minimum_SP=170,
            scope='Genuine Prince cold constructor contexts; actual I=1. No unmasked IRQ execution claim.'),
        composition='Strict authenticated47-page local preimages; idempotent, exact inverse. Disjoint UI layers are accepted without weakening owned packet/cookie guards.',
        scope='Normal initialized current Prince typed constructor, warm admission, retirement and actual changed decoder lifetimes. No arbitrary corrupted state/savestate promise. No new resource lease, ROM files, emulator or installation by this stage.')
    outer['Prince_cold_bit_reader_final_1215']=binding;stage['source_qualified']=True
    stage['qualification_binding']='Prince_cold_bit_reader_final_1215'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('PRINCE_COLD_SOURCE_QUALIFIED '+json.dumps(dict(candidate_SHA256=binding['candidate_SHA256'],changed_bytes=len(changed),cycles_saved=stage['cycles_saved'],actual_NMIs=304,minimum_SP=170)),flush=True)


if __name__=='__main__':main()
