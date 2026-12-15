"""Execute every current Music Test Queue/Count/cue pointer after text repack."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_bgm_ui_text_1214 as Codec
import check_music_menu_packed_1213 as Proof

H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Codec.Prior.ROM.read_bytes();built=Codec.build(raw);image=Codec.compose(raw)
    assert Codec.compose(image)==image and Codec.inverse(image)==raw
    assert raw[:Codec.off(99,0xa000)]==image[:Codec.off(99,0xa000)]
    assert raw[Codec.off(99,0xa000)+8192:]==image[Codec.off(99,0xa000)+8192:]
    rows,music=Codec.semantic(raw);s=Proof.Previous.symbols()
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        codec_source_SHA256=H(Path(Codec.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        metadata=built['metadata'],inverse_exact=True,idempotent=True,all_non_PRG99_bytes_literal=True,
        dictionary=Codec.GLYPHS.hex(),dictionary_PC=Codec.DICTIONARY,
        scope='Current75 actual Queue/Count/cue-pointer cases, all decoded rows/music/SFX/variants identical. Private PackedGlyph Y and compressed-pointer scratch may differ; Queue callers own those scratch values. No ISR or native pixel qualification is implied.')
    q['actual_text_callers']=Proof.labels(raw,image,rows,s)
    q['passed']=True
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_five_bit_text_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_UI_TEXT '+json.dumps(dict(passed=True,candidate=H(image),metadata=q['metadata'],callers=q['actual_text_callers']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
