"""Read-only current DK/Mini carrier compression feasibility; no ROM edits.

Append only the existing renderer aggregate. Compression round trips are size
evidence, not a resource grant, cold-loader implementation or reader closure.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zlib

ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda b:sha256(b).hexdigest()
DK=(817,833,847,856,867,881,882,883)
MINI=(962,963,964,965,966)


def pack(data):
    """8-token flags, literal or 12-bit distance/4-bit length (3..18)."""
    out=bytearray();at=0
    while at<len(data):
        mark=len(out);out.append(0);flags=0
        for bit in range(8):
            if at>=len(data):break
            best=0;distance=0;lo=max(0,at-4096)
            end=at;seen=0
            while at+3<=len(data)and seen<64:
                found=data.rfind(data[at:at+3],lo,end)
                if found<0:break
                size=3
                while size<18 and at+size<len(data)and data[found+size]==data[at+size]:size+=1
                if size>best:best=size;distance=at-found
                if best==18:break
                end=found;seen+=1
            if best>=3:
                back=distance-1;out.extend((back&255,((back>>8)<<4)|(best-3)));at+=best
            else:flags|=1<<bit;out.append(data[at]);at+=1
        out[mark]=flags
    return bytes(out)


def unpack(data,size):
    out=bytearray();at=0
    while len(out)<size:
        flags=data[at];at+=1
        for bit in range(8):
            if len(out)>=size:break
            if flags&(1<<bit):out.append(data[at]);at+=1
            else:
                a,b=data[at:at+2];at+=2
                distance=(a|((b>>4)<<8))+1;length=(b&15)+3
                assert distance<=len(out)
                for _ in range(length):out.append(out[-distance])
    assert len(out)==size and at==len(data)
    return bytes(out)


def packing(raw,timeout_ms=45000):
    """Exact pair identities, per-pose one-page constraint, bounded SMT search."""
    import recover_cf_atlas_1214 as Art
    import z3
    body,shot,metadata,_,_=Art.assets()
    identities={};poses=[]
    for view in metadata['per_pose_source_metadata']:
        glyphs=set()
        for part in view['parts']:
            at=(view['local_page']*32+part['local_pair'])*32;glyph=body[at:at+32]
            if glyph not in identities:identities[glyph]=len(identities)
            glyphs.add(identities[glyph])
        poses.append((view['frame'],frozenset(glyphs)))
    distinct=set(s for _,s in poses)
    maximal=sorted((s for s in distinct if not any(s<t for t in distinct)),key=lambda s:(-len(s),sorted(s)))
    bins=7;solver=z3.Solver();solver.set(timeout=timeout_ms)
    assigned=[z3.Int('CFPose%d'%i)for i in range(len(maximal))]
    for i,variable in enumerate(assigned):solver.add(variable>=0,variable<bins,variable<=i)
    present=[[z3.Bool('CFGlyph%dPage%d'%(glyph,page))for glyph in range(len(identities))]for page in range(bins)]
    for page in range(bins):
        for glyph in range(len(identities)):
            owners=[assigned[index]==page for index,s in enumerate(maximal)if glyph in s]
            solver.add(present[page][glyph]==z3.Or(*owners))
        solver.add(z3.PbLe([(variable,1)for variable in present[page]],32))
    for i,a in enumerate(maximal):
        for j in range(i):
            if len(a|maximal[j])>32:solver.add(assigned[i]!=assigned[j])
    status=solver.check();result=dict(body_unique_pairs=len(identities),distinct_pose_sets=len(distinct),
        maximal_pose_sets=len(maximal),body_pair_lower_bound=(len(identities)+31)//32,
        attempted_body_pages=bins,solver=str(status),timeout_ms=timeout_ms,
        one_page_per_pose=True,unchanged_geometry_attributes_and_pixels=True,
        scope='Exact32-byte pairs; no H/V normalization, no current carrier mutation or physical-page funding.')
    if status==z3.sat:
        model=solver.model();page_sets=[set()for _ in range(bins)]
        for index,s in enumerate(maximal):page_sets[model.eval(assigned[index]).as_long()].update(s)
        plan=[]
        for frame,s in poses:
            page=next(index for index,glyphs in enumerate(page_sets)if s<=glyphs)
            plan.append(dict(frame=frame,page=page))
        result.update(page_pair_counts=list(map(len,page_sets)),frame_pages=plan,
            all156_pose_sets_exactly_covered=len(plan)==156,
            required_with_separate_shot_page=bins+1)
    return result


def grant_overlap():
    import recover_cf_atlas_1214 as Art
    body,shot,_,_,_=Art.assets();atlas=body+shot
    grants=('docs/qa/allocations/dkjr-private-resources-1102-v20.json',
        'docs/qa/allocations/mini-mario-private-resources-1103-v24.json')
    rows=[];bindings={}
    for name in grants:
        path=Path(name);data=path.read_bytes();bindings[name]=H(data)
        for row in json.loads(data)['physical_preimages']:
            page=row['page']
            if 959<=page<=968:
                expected=H(atlas[(page-959)*1024:(page-958)*1024])
                rows.append(dict(page=page,grant=name,declared_preimage_SHA256=row['SHA256'],
                    authentic_CF_page_SHA256=expected,exact_match=row['SHA256']==expected))
    assert sorted(row['page']for row in rows)==list(range(959,969))
    assert all(row['exact_match']for row in rows),'Historical grants differed from recovered CF artwork'
    return dict(passed=True,all10_granted_preimages_are_authentic_CF_art=True,
        rows=rows,bindings=bindings,
        root_cause='Finite domain review treated CF cold code935..958 as its entire live resource domain and omitted body959..967 plus shot968.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--packing',action='store_true')
    args=ap.parse_args();raw=ROM.read_bytes()
    def pages(indices):return b''.join(raw[1048592+p*1024:1048592+(p+1)*1024]for p in indices)
    groups={'DK_program8K':DK,'Mini_program5K':MINI,'Mini_program_metadata6K':(*MINI,967),
        'DK_art_metadata3K':(959,960,961),'Mini_art1K':(968,)}
    results={}
    for name,indices in groups.items():
        data=pages(indices);packed=pack(data)
        assert unpack(packed,len(data))==data
        results[name]=dict(pages=list(indices),raw_bytes=len(data),LZSS_bytes=len(packed),
            zlib9_bytes=len(zlib.compress(data,9)),raw_SHA256=H(data),LZSS_SHA256=H(packed),exact_roundtrip=True)
    stream_bytes=results['DK_program8K']['LZSS_bytes']+results['Mini_program5K']['LZSS_bytes']
    result=dict(passed=True,parent_SHA256=H(raw),ROM_edits=False,ROM_files=0,Mesen=False,
        current_groups=results,separate_program_stream_bytes=stream_bytes,
        eight_DK_code_page_capacity=8192,program_spare_before_headers_or_kernel=8192-stream_bytes,
        source_SHA256=H(Path(__file__).read_bytes()),
        historical_grant_overlap=grant_overlap(),
        scope='Compression size/roundtrip only. Keeping raw DK art+metadata3pages and Mini metadata+art2pages would require five safe replacementCHR pages plus a genuine compressed cold-loader rebase, owner/readback and publication proof. No relocation or allocation is authorized by this receipt.')
    if args.packing:result['exact_pair_packing']=packing(raw)
    path=args.output/'receipt.json';outer=json.loads(path.read_text());outer['cf_carrier_audit_1214']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(dict(parent=H(raw),groups={k:[v['raw_bytes'],v['LZSS_bytes'],v['zlib9_bytes']]for k,v in results.items()},
        separate_program_stream_bytes=stream_bytes,spare=8192-stream_bytes,
        packing={k:v for k,v in result.get('exact_pair_packing',{}).items()if k!='frame_pages'},
        receipt_SHA256=H(path.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
