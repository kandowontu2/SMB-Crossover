"""Request only physical127's authored49B retired CharacterNames lease.

The source consumer is compiled out in this expanded producer. This audit
adds an all1010 actual-name-call read watch; opcode absence alone is not used
as permission, and no other physical E-bank copy is granted.
"""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json
import compose_roster_canonical_names_1214 as Names
from check_tmnt_render_oa import address,location

H=lambda b:sha256(b).hexdigest()
START,END,BANK=0xe4d7,0xe508,127
OLD=bytes.fromhex('1b22100a1b2424151e12101224240b0a1c1c2424241b221e242424241c181911120a241c0c1b1818100e150a170c0e2424')


def review(raw):
    bundle=Names.Fixture.T.W.Symbols.bundle();at=location(bundle,'CharacterNames')
    assert address(bundle,'CharacterNames')==START and at==Names.off(BANK,START)
    assert raw[at:at+49]==OLD and len(OLD)==END-START==49
    source=(Names.ROOT/'src/characters.s').read_text()
    assert source.count('lda CharacterNames-49,x')==1
    proc=source[source.index(' .proc CrossoverPatchStatusName'):]
    consumer=proc.index('lda CharacterNames-49,x')
    assert proc.index('.if ::ENABLE_MMC5_EXPANDED')<proc.index('.else\n  ; Called with WriteGameText')<consumer
    patterns=[bytes((opcode,(START-49)&255,(START-49)>>8))for opcode in(0xbd,0xb9)]
    hits=[(bank,0xa000+i,block[i:i+3].hex())for bank in range(128)
          for block in(raw[16+bank*8192:16+(bank+1)*8192],)for i in range(8190)if block[i:i+3]in patterns]
    assert not hits,('Unexpected compiled retired-name reader',hits)
    matrix=inspect.getsource(Names.matrix)
    before="if self.read_watch and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0x83 and(PREFIX&8191)<=(at&8191)<(PREFIX_END&8191):"
    after="if self.read_watch and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0xff and 0x4d7<=(at&8191)<0x508:"
    assert matrix.count(before)==1
    space=dict(vars(Names));exec(compile(matrix.replace(before,after),__file__+'::fixed-name-read-watch','exec'),space)
    observed=space['matrix'](raw,Names.compose(raw))
    assert observed['actual_native_text_cases']==1010 and observed['old_prefix_data_reads']==0
    return dict(evidence_passed=True,granted=False,physical_PRG=BANK,start=START,end_exclusive=END,capacity=49,
        parent_SHA256=H(raw),exact_preimage=OLD.hex(),preimage_SHA256=H(OLD),
        authored_owner='CharacterNames seven7-glyph names RYGAR/LUIGI/BASS/RYU/SOPHIA/SCROOGE/LANCE',
        sole_source_consumer='src/characters.s CrossoverPatchStatusName non-expanded .else; expanded producer redirects to RlNameDispatch/Proto',
        compiled_reader_pattern_hits=hits,actual_native_name_calls=1010,actual_selected_identities=101,
        actual_data_reads_all_CPU_window_aliases_of_physical127=0,
        source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),character_source_SHA256=H(source.encode()),names_composer_SHA256=H(Path(Names.__file__).read_bytes()),
        normal_producer_contract='Current expanded canonical names, typed native A0/A1 and one/two-player A2/A3. Source-owned CharacterNames has no surviving compiled reader; actual native producer calls confirm no data access.',
        requested_use='Only physical127 resident helper. Must separately bind that each caller executes with physicalE127 mapped; imported E-bank copies are not included.',
        limits='Not an arbitrary indirect-address/corrupted-state theorem. Source/opcode/runtime evidence jointly supports a root-reviewed lease; the opcode census alone grants nothing.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Names.ROM.read_bytes();q=review(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['retired_fixed_names_lease_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('FIXED_NAMES_LEASE '+json.dumps(dict(evidence_passed=True,granted=False,bank=BANK,start=START,capacity=49,calls=1010,data_reads=0),separators=(',',':')),flush=True)


if __name__=='__main__':main()
