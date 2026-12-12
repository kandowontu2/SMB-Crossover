"""Conditional post-Ryu E110 TMNT129B placement on exact470ba source bytes."""
from pathlib import Path
import json

import component_tmnt_fast_mixer_1211 as M
import close_tmnt_dmc_descriptors_1211 as Dmc

ROOT,H,Joint=M.ROOT,M.H,M.Joint
OUT=ROOT/'build/tmnt-e110-overlay-1211/receipt.json'
CURRENT='470ba0d6115bb0a65901cdf27979ecda68fb81e2bc1196ec0aefe0fca5ca756d'
CLOSURE='621b84748e0019837acd41ffe5c17ad93995a72503f3b170c8b5d048e66e1e86'


def main():
    assert H(Path(M.__file__).read_bytes())=='386dd72608ba958b4da1becc8446cd3ae266faf1feba2b17b3615afd2f7fc015'
    closure=ROOT/'build/tmnt-dmc-closure-1211/receipt.json';assert H(closure.read_bytes())==CLOSURE
    proof=json.loads(closure.read_bytes());assert proof['passed']
    raw=Joint.ROM.read_bytes();assert H(raw)==CURRENT
    p=M.program();sample=p['images']['TN_TAIL'][0x40:0xc1]
    assert len(sample)==129 and H(sample)==proof['sample']['SHA256']
    ryu=ROOT/'reference/crossover2/extracted/binaryData/239_com.explodingRabbit.cross.games.GameNinjaGaiden_Nsf.bin'
    ng=ryu.read_bytes();assert H(ng)=='dbff6199418a16712d6b427995bc1b8b9076c5914b7a40d632959fbd12e70188'
    current=raw[Joint.off(110,0xe000):Joint.off(110,0xe000)+8192]
    post_ryu=bytearray(current);post_ryu[0x1980:0x1c81]=ng[128:128+769]
    final=bytearray(post_ryu);final[0x1cc0:0x1d41]=sample
    assert final[:0x1cc0]==post_ryu[:0x1cc0]and final[0x1d41:]==post_ryu[0x1d41:]
    assert final[0x1980:0x1c81]==ng[128:128+769]
    assert final[0x1d41:0x1d80]==current[0x1d41:0x1d80]
    layout=Joint.sample_layout();protected=[]
    for token,row in layout['SMB3'].items():
        if row['bank']!=110:continue
        lo=row['CPU']&8191;hi=lo+row['bytes'];assert hi<=0x1941
        assert bytes(final[lo:hi])==current[lo:hi]==row['data']
        protected.append(dict(token=token,CPU_half_open=[row['CPU'],row['CPU']+row['bytes']],SHA256=row['SHA256']))
    assert final[0x1d80:]==current[0x1d80:]and final[0xd0a:0x106c]==current[0xd0a:0x106c]
    first=0xc000+0xf3*64;assert first==0xfcc0
    assert H(bytes(final[first&8191:(first&8191)+129]))==proof['sample']['SHA256']
    bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(M.__file__),Path(Dmc.__file__),closure,ryu,Path(Joint.__file__))}
    q=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,writer_stopped=True,lease_granted=False,bindings=bindings,
        current_ROM_SHA256=CURRENT,current_E110_SHA256=H(current),conditional_post_Ryu_E110_SHA256=H(post_ryu),
        conditional_post_Ryu_TMNT_E110_SHA256=H(final),Ryu_overlay_provisional=True,Ryu_769B_preserved=True,
        TMNT_sample_source_CPU_half_open=[0xc040,0xc0c1],TMNT_sample_target_CPU_half_open=[0xfcc0,0xfd41],
        TMNT_sample_bytes=129,TMNT_sample_SHA256=H(sample),source4012=1,target4012=0xf3,source4011=0,
        FC81_through_FCC0_gap_bytes=63,FD41_through_FD80_untouched_bytes=63,
        SMB3_E110_samples_exact=protected,E110_ED_fixed_code_vectors_and_full145B_bridge_unchanged=True,
        full280B_C_tail_and_unused87B_sample_padding_retained=True,
        scope='Exact source geometry only after an in-memory conditional769B Ryu overlay. No actual TMNT/Ryu E publisher, typedowner, RAM/funding/ISR/NMI/native lifetime grant.')
    for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('TMNT_E110_GEOMETRY_PASS '+H(OUT.read_bytes()))


if __name__=='__main__':main()
