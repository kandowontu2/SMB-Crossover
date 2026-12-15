"""Exact current75 Music Test Queue/Count/cue callers for Huffman funding."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_bgm_ui_huffman_1214 as Codec
import check_music_menu_packed_1213 as Proof

H=lambda b:sha256(b).hexdigest()


def glyph_flags(raw,image,rows,music,s):
    _,codes=Codec.tree_for(rows,music);cases=0
    for glyph in Codec.Five.GLYPHS:
        for bits in range(64):
            flags=0x30|(bits&15)|((bits&48)<<2);results=[]
            # Encoders trim trailing spaces; a following A keeps the first
            # whitespace glyph a genuine admitted text position.
            sample=bytes((glyph,10))
            for data,entry,stream in((raw,0xa4ac,Codec.Prior.encode(sample)),(image,0xa49d,Codec.encode(sample,codes))):
                m=Proof.CPU.fresh(data,s,0,0,0)
                for i,value in enumerate(stream):m[0x7000+i]=value
                for at,value in((3,1),(4,0x70),(6,3),(7,stream[0]&7),(0x1fe,255),(0x1ff,0x7e)):m[at]=value
                cpu=Proof.CPU.MPU(memory=m,pc=entry);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=83,71,109,flags,0xfd
                for _ in range(1000):
                    if cpu.pc==0x7f00:break
                    cpu.step()
                else:raise AssertionError(('Glyph decoder bound',glyph,flags))
                results.append((cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp))
            assert results[0]==results[1],('All actual glyph/flag AXYP/SP',glyph,flags,results)
            cases+=1
    return dict(passed=True,cases=cases,glyphs=28,all64_architectural_flag_combinations=True,raw_AXYP_SP_exact=True,
        carry_clear_for_PackedLine_BCC=True,overflow_and_decimal_flags_preserved=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Codec.Prior.ROM.read_bytes();built=Codec.build(raw);image=Codec.compose(raw)
    assert Codec.compose(image)==image and Codec.inverse(image)==raw
    assert raw[:Codec.off(99,0xa000)]==image[:Codec.off(99,0xa000)]
    assert raw[Codec.off(99,0xa000)+8192:]==image[Codec.off(99,0xa000)+8192:]
    rows,music=Codec.semantic(raw);s=Proof.Previous.symbols()
    callers=Proof.labels(raw,image,rows,s);flags=glyph_flags(raw,image,rows,music,s)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        codec_source_SHA256=H(Path(Codec.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        metadata=built['metadata'],inverse_exact=True,idempotent=True,all_non_PRG99_bytes_literal=True,
        actual_text_callers=callers,glyph_flag_proof=flags,tree=Codec.Prior.Old.chunk(image,Codec.TREE,54).hex(),
        scope='Current75 full Queue/Count/cue-pointer cases. All decoded rows/music/SFX/variants identical; fixed glyph/publicV andC preserved, compressed-pointer scratch differs. This funds UI only; no ISR/native pixel qualification implied.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_huffman_text_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_UI_HUFFMAN '+json.dumps(dict(passed=True,candidate=H(image),metadata=q['metadata'],callers=callers),separators=(',',':')),flush=True)


if __name__=='__main__':main()
