"""Exact CF body/shot art recovery, in memory only, never restore in place.

Current959..968 are live DKJr/Mini carriers. Root owns relocation funding.
Read exactly four archived art/metadata members; no source-tree recovery.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json,zipfile

ROOT=Path(__file__).resolve().parents[2]
ARCHIVE=ROOT/'docs/qa/checkpoints/2026-10-31/contra-force-guarded-runtime/source-only.zip'
ARCHIVE_SHA='8d8a18537ea0966e6657cc26d32ff455e3843173f9f39855a15e1e6cd02f8506'
BODY='build/contra-force-body-pack-v3/atlas.chr'
BODY_META='build/contra-force-body-pack-v3/packing.json'
SHOT='build/contra-force-shot-pack-v1/atlas.chr'
SHOT_META='build/contra-force-shot-pack-v1/packing.json'
BODY_SHA='5dda3655d5e0df81c48f68adee9fdcf859881fd32ab1faf1efac9bf960caa2bc'
BODY_META_SHA='c2216590925a6604fb635215118d53ef8af31219d463bc5d9b58e24fa42c654a'
SHOT_SHA='8e8f7c0de6f905697f18a21fe0899ade6d04b0f99bb40f6e61bc845bb34ce61c'
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def assets():
    assert H(ARCHIVE.read_bytes())==ARCHIVE_SHA
    with zipfile.ZipFile(ARCHIVE)as z:
        body=z.read(BODY);bm=z.read(BODY_META);shot=z.read(SHOT);sm=z.read(SHOT_META)
    assert len(body)==9216 and H(body)==BODY_SHA
    assert H(bm)==BODY_META_SHA
    assert len(shot)==1024 and H(shot)==SHOT_SHA
    bmeta=json.loads(bm);smeta=json.loads(sm)
    assert bmeta['passed']and smeta['passed']
    return body,shot,bmeta,smeta,H(sm)


def qualify(raw):
    body,shot,bmeta,smeta,smsha=assets();payload=raw[2006032:2030608]
    ram2=payload[8192:16384];ram3=payload[16384:24576]
    views=sorted(bmeta['per_pose_source_metadata'],key=lambda v:v['frame'])
    assert len(views)==156
    table=[255]*192;pages=[];rows=[]
    for index,v in enumerate(views):
        f=v['frame'];table[f]=index;pages.append(v['local_page'])
        n=ram2[0xba2+index];pc=ram2[0xc3e+index]|ram2[0xcda+index]<<8
        expected=bytes(k for p in v['parts']for k in((p['y']-128)&255,(p['x']-128)&255,2*p['local_pair'],p['attr']))
        assert n==len(expected)and ram2[pc&8191:(pc&8191)+n]==expected,(index,f,'Body record drift')
        for p in v['parts']:assert 0<=v['local_page']<9 and 0<=p['local_pair']<32
        rows.append(dict(frame=f,index=index,page=v['local_page'],parts=n//4))
    assert ram2[0xa46:0xb06]==bytes(table)and ram2[0xb06:0xba2]==bytes(pages)
    # The existing current shot metadata remains source-bound too; neither
    # a changed pose nor a changed OAM record explains code-like patterns.
    shots={}
    for v in smeta['views']:
        f=v['frame'];parts=bytes(k for p in v['target_parts']for k in((p['y']-128)&255,(p['x']-128)&255,
            p['target_window6_tile'],(p['attr']&252)|(1 if p['attr']&3==3 else p['attr']&3)))
        if f in shots:assert shots[f]==parts
        shots[f]=parts
    frames=sorted(shots);count=len(frames);lut=[255]*139
    for i,f in enumerate(frames):lut[f]=i
    shot_base=ram3.find(bytes(lut));assert shot_base>=0 and ram3.find(bytes(lut),shot_base+1)<0
    for i,f in enumerate(frames):
        n=ram3[shot_base+139+i];pc=ram3[shot_base+139+2*count+i]|ram3[shot_base+139+3*count+i]<<8
        assert n==len(shots[f])and ram3[pc&8191:(pc&8191)+n]==shots[f],(i,f,'Shot record drift',count,n,len(shots[f]),hex(pc),
            ram3[pc&8191:(pc&8191)+n].hex(),shots[f].hex())
    assert ram3[shot_base:shot_base+139]==bytes(lut)
    chr_start=1048592;current_body=raw[chr_start+959*1024:chr_start+968*1024]
    current_shot=raw[chr_start+968*1024:chr_start+969*1024]
    corrupt_body=sum(a!=b for a,b in zip(body,current_body));corrupt_shot=sum(a!=b for a,b in zip(shot,current_shot))
    assert corrupt_body and corrupt_shot
    return dict(passed=True,input_SHA256=H(raw),source_only=True,Mesen=False,ROM_files=0,extracted_files=0,
        archive=str(ARCHIVE.relative_to(ROOT)),archive_SHA256=ARCHIVE_SHA,
        exact_members=[BODY,BODY_META,SHOT,SHOT_META],recovered_bytes=10240,
        authentic_body_SHA256=BODY_SHA,authentic_shot_SHA256=SHOT_SHA,
        body_metadata_SHA256=BODY_META_SHA,shot_metadata_SHA256=smsha,
        current_body_SHA256=H(current_body),current_shot_SHA256=H(current_shot),
        changed_body_bytes=corrupt_body,changed_shot_bytes=corrupt_shot,
        body_records_exact=156,shot_records_exact=count,shot_table_PC=0xa000+shot_base,body_pose_rows=rows,
        screenshot_Burns=dict(frame=41,index=28,record_half_open=[0xd096,0xd0a2],
                             record=ram2[0x1096:0x10a2].hex(),old_page=964,
                             authentic_pairs=[body[5*1024+n*32:5*1024+(n+1)*32].hex()for n in(29,30,31)],
                             current_pairs=[current_body[5*1024+n*32:5*1024+(n+1)*32].hex()for n in(29,30,31)]),
        required_pages=dict(body=9,shot=1,total=10),old_ranges=[959,969],
        restore_in_place_allowed=False,
        reason='959..961 are live DKJr carriers and962..968 are live Mini carriers. Root must fund new CF physical pages and rebind actual body/shot publishers. Header optimization preserves these bytes exactly and is not the corruption source.',
        source_SHA256=H(Path(__file__).read_bytes()))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();q=qualify(raw)
    path=args.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['CF_atlas_recovery']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('CF_ATLAS_RECOVERY',json.dumps({k:q[k]for k in('passed','authentic_body_SHA256','authentic_shot_SHA256',
        'changed_body_bytes','changed_shot_bytes','body_records_exact','shot_records_exact','recovered_bytes')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
