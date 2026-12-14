"""In-memory CF pair-set packing bounds; one aggregate, no assets/ROM."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import argparse,json,math,random
import recover_cf_atlas_1214 as R

H=lambda b:sha256(b).hexdigest()
REVERSE=bytes(int(f'{n:08b}'[::-1],2)for n in range(256))


def flip(pair,h=False,v=False):
    out=bytearray(32)
    for y in range(16):
        sy=15-y if v else y;src=(sy//8)*16+sy%8;dst=(y//8)*16+y%8
        for plane in(0,8):out[dst+plane]=REVERSE[pair[src+plane]]if h else pair[src+plane]
    return bytes(out)


def canon(pair):return min(flip(pair,h,v)for h in(False,True)for v in(False,True))


def pack(sets,attempts=1024):
    rng=random.Random(1214);best=None
    for trial in range(attempts):
        order=list(range(len(sets)));rng.shuffle(order);order.sort(key=lambda i:-len(sets[i]))
        pages=[];assignment={}
        for i in order:
            options=[(len(sets[i]-p),-len(p),j)for j,p in enumerate(pages)if len(p|sets[i])<=32]
            if options:j=min(options)[2];pages[j]|=sets[i]
            else:j=len(pages);pages.append(set(sets[i]))
            assignment[i]=j
        score=len(pages),sum(map(len,pages))
        if best is None or score<best[0]:best=(score,pages,assignment)
    return best


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    body,shot,bm,sm,_=R.assets();views=sorted(bm['per_pose_source_metadata'],key=lambda v:v['frame'])
    sets=[{body[v['local_page']*1024+p['local_pair']*32:v['local_page']*1024+(p['local_pair']+1)*32]for p in v['parts']}for v in views]
    shotset={shot[(((p['target_window6_tile']&254)*16)%1024):(((p['target_window6_tile']&254)*16)%1024)+32]
             for v in sm['views']for p in v['target_parts']}
    rows={}
    for kind,data,sdata in(('literal',sets,shotset),('HV_canonical',[set(map(canon,s))for s in sets],set(map(canon,shotset)))):
        unique=set().union(*data);old=[set().union(*(data[i]for i,v in enumerate(views)if v['local_page']==p))for p in range(9)]
        distinct=set(map(frozenset,data));maximal=[s for s in distinct if not any(s<t for t in distinct)]
        best=pack(data);pages=best[1]
        union=unique|sdata
        rows[kind]=dict(unique_body_pairs=len(unique),body_pair_capacity_lower_bound=math.ceil(len(unique)/32),
                       unique_shot_pairs=len(sdata),shared_body_shot_pairs=len(unique&sdata),
                       distinct_pose_pair_sets=len(distinct),maximal_pose_pair_sets=len(maximal),
                       maximal_pose_set_size_histogram=dict(Counter(map(len,maximal))),
                       combined_unique_pairs=len(union),combined_pair_capacity_lower_bound=math.ceil(len(union)/32),
                       old_page_pair_counts=list(map(len,old)),old_page_pair_union_counts=[[len(a|b)for b in old]for a in old],
                       best_body_pages=best[0][0],best_total_stored_body_pairs=best[0][1],
                       best_page_pair_counts=list(map(len,pages)),
                       shot_can_share_body_page=any(len(p|sdata)<=32 for p in pages),
                       best_total_pages=len(pages)+(not any(len(p|sdata)<=32 for p in pages)),
                       attempts=1024)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,new_art_files=0,
           original_body_SHA256=R.BODY_SHA,original_shot_SHA256=R.SHOT_SHA,views=156,rows=rows,
           scope='32-byte8x16 pair-set capacity/greedy bounds, H/V canonical transforms only. Lower bound counts are necessary, not sufficient; one1KiB body page per pose remains mandatory. No final packing/native/pixel result.',
           bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,R.__file__)})
    path=args.output/'receipt.json';a=json.loads(path.read_bytes());a['CF_atlas_packing_metrics']=q
    path.write_text(json.dumps(a,separators=(',',':'))+'\n')
    print('CF_ATLAS_PACKING',json.dumps(rows,separators=(',',':')),flush=True)


if __name__=='__main__':main()
