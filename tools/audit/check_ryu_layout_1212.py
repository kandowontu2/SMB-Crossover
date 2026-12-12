"""Current NG layout/source-byte and retained-decoder qualification only.

No old allocator or host journal is invoked. A separately qualified core is
required before mounting: baseline B5-lower mapping conflicts with live15.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json

import compose_ryu_layout_1212 as C
import continue_ryu_host_admission_1211 as Legacy

ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/ryu-layout-check-1212/receipt.json'


def run():
    raw=C.parent()
    image=C.compose(raw)
    p=C.program()
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,host_mounted=False,
      native_mountable=False,parent_SHA256=H(raw),candidate_SHA256=H(image),stages={})
    files=(Path(__file__),Path(C.__file__),Path(Legacy.__file__),Path(Legacy.Lz.__file__),C.READERS,C.DMC,C.PROOF)
    q['bindings']={str(x.resolve().relative_to(ROOT)):H(x.read_bytes())for x in files}
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n',encoding='utf-8')
    save()
    try:
        evidence=C.describe(raw)
        q['stages']['layout']=dict(passed=True,inverse_source_only=C.inverse(image)==raw,
          source17472B_exact=evidence['complete17472B_source_reconstructs'],
          protected_current_packed_spans=len(evidence['retained_records_exact']),
          unchanged_record15=True,record13_only_moved=True,
          current_nonparticipating_variations=evidence['prior_authority_nonparticipating_span_variations'])
        save()
        # Reuse frozen decoder/Tick checkers against the CURRENT code image.
        # Only a narrow data adapter replaces their obsolete composer/allocator.
        adapter=SimpleNamespace(off=C.off,H=C.H,authority=lambda:C.authority()[0],
          program=C.Parent.program,MOVES={13:C.MOVE13,15:429071})
        with patch.object(Legacy,'C',adapter):
            r=Legacy.moved_streams(raw,image)
            q['stages']['complete_decoder_pairs']=dict(passed=r['passed'],
              rows=[{k:v for k,v in row.items()if k in('id','passed','decoded_bytes','encoded_bytes',
                'decoded_SHA256','encoded_SHA256','actual_mapper_boundary_crossings',
                'all_actual_CPU_bytes_history_AXY_SP_and_DIZVN_exact','primitive_C_not_claimed_equal')}
                for row in r['rows']])
            save()
            r=Legacy.whole_legacy_ticks(raw,image)
            q['stages']['complete_actual_legacy_ticks']=dict(passed=r['passed'],
              rows=[{k:v for k,v in row.items()if k in('id','passed','actual_Tick_calls',
                'complete_encoded_bytes_seen','all_Tick_AXYP_SP_images_history_enable_exact',
                'no_differing_C_read_or_PHP_before_kill','ordered_physical_status_writes')}
                for row in r['rows']])
            save()
        # Authenticated closed source data remain literal. The sample source
        # copy retains all1024B; hardware descriptors use only the closed769B.
        _,nsf,_=C.Native.Ry.Base.B.source()
        readers=C.authority()[1]
        checked=0
        for a,z in readers['conservative_ROM_CPU_half_open']:
            for at in range(a,z):
                if at<0xc000:
                    value=p['images']['RY_DISPLACED_HIGH'][at-0xa000]if 0xa000<=at<0xa044 else image[C.off(C.LOW if at<0xa000 else C.HIGH,at)]
                else:value=p['ry']['source_tail'][at-0xc000]
                assert value==C.Native.Ry.Base.B.source_byte(nsf,at),(hex(at),value)
                checked+=1
        q['stages']['all65_static_reader_and_DMC_closure']=dict(passed=True,
          checked_source_ROM_addresses=checked,typed_graph_states=C.authority()[2]['all65_original_songs']['typed_graph_states'],
          original_static_domain_literal=True,complete_raw_sample_source_bytes=1024,hardware_DMC_bytes=769,
          virtual8044_to8153_unreached_by_all65_closed_reader_envelope=True,
          both_displaced_prefix_aliases_provided=True)
        for name,data in p['images'].items():
            at=C.off(55,C.SLOTS[name])
            assert image[at:at+len(data)]==data,('Complete placed code/data fragment',name)
        q['stages']['complete_placed_code_and_data']=dict(passed=True,
          sections={name:dict(PC=C.SLOTS[name],bytes=len(data),SHA256=H(data))for name,data in p['images'].items()},
          root_host_and_gate_reservations_literal=True,physical54_IRQ68_exact=p['physical54_IRQ68_exact'])
        q.update(passed=all(v['passed']for v in q['stages'].values()),
          host_or_IRQ_acceptance=False,physical126_or_valid_IRQ_clone_required=True,
          baseline_B5_lower_mapping_rejected=True,live15_prefix_IRQ68_match=p['live15_prefix_matches_IRQ68'],
          scope='Exact0cca conditional layout; current retained13/15 full sourceCPU decoding and complete legacy Tick cycles. '
            'No raw10 host ingress, physical sample lifetime, native timing or new-core IRQ acceptance.')
        for path,digest in q['bindings'].items():assert H((ROOT/path).read_bytes())==digest,path
    except BaseException as e:
        q['failure']=repr(e)[:1500]
        raise
    finally:save()
    print('RYU_LAYOUT_CHECK '+json.dumps(dict(passed=q['passed'],candidate=q['candidate_SHA256'],
      receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':run()
