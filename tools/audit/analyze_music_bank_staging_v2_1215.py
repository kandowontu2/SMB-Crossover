"""Pure per-bank in-place gaps after the frozen whole-RAM6 size analysis."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import analyze_music_ram6_staging_1215 as V1

H=lambda b:sha256(b).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    first=[];decode=V1.decode
    def observe(stream,bank):
        value=decode(stream,bank)
        if bank==5:
            size=value['encoded_end'];start=8192-size
            gaps=[start+c-d for d,c,_,_ in value['observations']];minimum=min(gaps);where=gaps.index(minimum)
            d,c,token,kind=value['observations'][where]
            first.append(dict(encoded_bytes=size,right_aligned_start=start,minimum_unread_gap=minimum,
                checked_output_positions=len(gaps),fits=size<=8192 and minimum>0,
                worst=dict(destination_offset=d,encoded_consumed=c,next_unread_offset=start+c,token_start=token,kind=kind),
                source_boundary=dict(payload_consumed=len(stream.bytes),fragment_index=len(stream.fragments)-1,
                    fragment_consumed=stream.pos,fragment_remaining=stream.limit-stream.pos,
                    next_link_index=stream.index,next_link_lower=stream.lower[stream.index]if stream.index is not None else None,
                    next_link_meta=stream.meta[stream.index]if stream.index is not None else None,
                    linear_next_offset=stream.linear)))
        return value
    raw=V1.L.Profile.Sunny.ROM.read_bytes()
    with patch.object(V1,'decode',observe):rows=V1.analyze(raw)
    assert len(first)==len(rows)
    for row,summary in zip(rows,first):
        row['first_bank_individual_staging']=summary
        row['individual_banks_both_fit']=summary['fits']and row['second_bank_encoded_bytes']<=8192 and row['minimum_unread_gap']>0
        if not row['names']:row['names']={10:['JAY MCCRAY'],11:['STEVE HERMANN'],13:['SONIC'],14:['SUPER SONIC']}[row['tag']]
    q=dict(pure_data_analysis=True,implementation=False,new_grant=False,mounted=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),frozen_parent_source_SHA256=H(Path(V1.__file__).read_bytes()),rows=rows,
        checked_positions=2*8192*len(rows),all_individual_banks_fit=all(r['individual_banks_both_fit']for r in rows),
        scope='Data-only extension. Stage bank5 encoded stream in RAM5 and bank6 stream separately in RAM6, each right-aligned. No runtime ownership/staging/yield grant or implementation.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_individual_bank_staging_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (V1.L.Profile.C.ROOT/'docs/qa/music-individual-bank-staging-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('INDIVIDUAL_BANK_STAGING',[(r['tag'],r['first_bank_individual_staging']['minimum_unread_gap'],r['minimum_unread_gap'],r['individual_banks_both_fit'])for r in rows],flush=True)


if __name__=='__main__':main()
