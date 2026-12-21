"""Record a source-only temporal reuse of the two existing cold score outputs."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'


def run(out):
    path=ROOT/'docs/qa/music-individual-bank-staging-1215.json'
    data=path.read_bytes();q=json.loads(data)
    assert q['parent_SHA256']==PIN and q['checked_positions']==180224
    assert q['source_SHA256']==H((ROOT/'tools/audit/analyze_music_bank_staging_v2_1215.py').read_bytes())
    rows={r['tag']:r for r in q['rows']}
    assert [(rows[t]['first_bank_encoded_bytes'],rows[t]['second_bank_encoded_bytes'])for t in(10,11)]==[(5181,4284),(2508,6157)]
    for t in(10,11):
        assert 0<rows[t]['first_bank_encoded_bytes']<=8192
        assert 0<rows[t]['second_bank_encoded_bytes']<=8192
        assert rows[t]['first_bank_individual_staging']['minimum_unread_gap']>=0
    grant=dict(status='ROOT_GRANTED_SOURCE_EXPERIMENT_ONLY',installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=PIN,recorder_SHA256=H(Path(__file__).read_bytes()),
        data_receipt=path.relative_to(ROOT).as_posix(),data_SHA256=H(data),
        admitted_scores=[10,11],characters=['JAY MCCRAY','STEVE HERMANN'],
        temporal_reuse=[dict(physical_WRAM=bank,offset_half_open=[0,8192],
            existing_owner='Original score bank '+str(score),
            role='Right-aligned compressed input only while this cold output is invalid; then its complete original decoded output.')
            for bank,score in((5,12),(6,11))],
        new_ROM_RAM_allocation=False,
        requirements=[
            'Only the actual initialized Mode0/menu2 Start producer with selectedscore10/11, empty queues and invalid full generic cache. All other callers retain original blocking behavior.',
            'Existing RAM4 code/core/reader and RAM7 complete Sunny bank14 remain unchanged. No code executes from either staged input/output bank until ordinary complete decode and native publication checks finish.',
            'Stage each encoded bank separately and retain the exact continuation fragment/link/remainder across the bank boundary. The combined9465/8665-byte streams do not fit one bank.',
            'Before every destination write, unread compressed input must remain intact. A zero-gap case needs a concrete one-byte prefetch in an existing verified SMC operand, bounded at EOF; prove every one of16384 writes for both characters.',
            'Qualify compressed staging copy/readback, input-byte faults, partial output, retries, and native cache/header commit failure. Do not execute unverified new helper code or reuse stale staged input.',
            'Final complete8192-byte outputs and original bank headers match the current immutable score images. Keep the original complete1KiB bootstrap copy/readback, all11 boot outputs and full cache cookie.',
            'Any worker, prefetch operand and state must fit existing qualified generic EXT466/AUX25/SPLIT22/WAIT67 and existing source512/CHR75567 envelopes. No D800 operand or retiredflag loan is implied.',
            'Prove normal-NMI and IRQ readers cannot access partially staged physicalRAM5/6, and preserve true caller AXYP/SP, live stack, ZP, mapper/CHR/PPU state and audio behavior.',
            'Measure wall time as well as physical-frame input cadence and visible pixels. A longer responsive blank wait is not accepted as a speed improvement.',
            'This is a source experiment only. Concrete layout, malformed-input containment, native timing/visibility and exact-hash final delivery require separate qualification.'
        ])
    dest=ROOT/'docs/qa/allocations/music-bank-staging-1221.json'
    blob=(json.dumps(grant,indent=2)+'\n').encode();dest.write_bytes(blob)
    receipt=out/'receipt.json';outer=json.loads(receipt.read_bytes())
    outer['Music_bank_staging_grant_1221']=grant
    receipt.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('MUSIC_BANK_STAGING_SOURCE_ONLY',H(blob),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
