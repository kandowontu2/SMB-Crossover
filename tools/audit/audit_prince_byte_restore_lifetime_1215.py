"""Independent current Prince prefix/validator and cold-helper review."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_prince_byte_restore_1215 as C
import inspect_shared_header_pair_1130 as Shared

H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)

def leaf(raw,headers,status=0x71):
    m=Shared.Memory(raw);m.tag=2;m[0x7da1]=2
    index=1;pointer=m[0xabaf+index]|m[0xabb7+index]<<8
    m[8],m[9]=pointer&255,pointer>>8
    for bank,header in zip((2,3),headers):m.banks[bank][0x1fe0:0x1ff0]=header
    c=Shared.NesMPU(memory=m,pc=0xaf23);c.a,c.x,c.y,c.p,c.sp=83,71,109,status,224;c.stPushWord(0x5aff)
    for _ in range(2000):
        if(c.pc,c.sp)==(0x5b00,224):break
        c.step()
    else:raise AssertionError('Current paired-header leaf bound')
    assert m.tag==2 and m[0x7da1]==2
    return bool(c.p&1)

def review(raw):
    image=C.compose(raw);old,new=C.inspect(raw),C.inspect(image);R=C.Build;G=R.G
    assert C.inverse(image,H(raw))==raw
    assert old['chunks']==new['chunks'] and old['cookie'][:3]==new['cookie'][:3]==bytes.fromhex('a72602')
    assert C.P.Packet.Packet.PREFIX==bytes((0xa7,38,2))
    assert old['cookie'][3:]!=new['cookie'][3:] and old['cookie'][3]!=new['cookie'][3]
    # Actual runtime/cold instructions are unchanged; only their cookie data
    # and the existing owned packet differ. The byte after PREFIX is digest.
    changed_prg=[i for i,(a,b)in enumerate(zip(raw[:1048592],image[:1048592]))if a!=b]
    assert changed_prg and all(C.P.COOKIE<=i<C.P.COOKIE+16 for i in changed_prg)
    expected=bytes.fromhex('ada17d48a2038ea17d8e1651a003b9e0dfd108d01288b9e0dfd108d00a8810eecae001d0e1b00118684cc280')
    assert image[off(65,0xaf23):off(65,0xaf4f)]==expected
    assert image[off(65,0xae8a):off(65,0xaea4)]==bytes.fromhex('a2038ea17d8e1651a00fb10899e0df8810f8cae001d0eb2097af')
    tests=0
    for status in(0x20,0x21,0x64,0xe5):
        assert leaf(image,(new['cookie'],new['cookie']),status);tests+=1
        assert not leaf(image,(old['cookie'],old['cookie']),status);tests+=1
        for bank in(0,1):
            for byte in range(4):
                headers=[bytearray(new['cookie']),bytearray(new['cookie'])];headers[bank][byte]^=1
                assert not leaf(image,headers,status);tests+=1
    _,info=R.prototype(raw);p=info['program'];code,move,reloc=R.worker()
    # The extra raw mount Stage has no decoder call. The next Stage replaces
    # the mutable source/count before the only final JMP belowC100.
    stage=move(0xc130)
    needle=bytes((0xa0,32,0x20,stage&255,stage>>8,0xa0,16,0x20,stage&255,stage>>8))
    assert code.count(needle)==1
    assert p['extra_origin']==0xc26a and p['extra_origin']+len(p['extra'])==0xc2ba and p['wrap']==0xc2c0
    assert len(info['header'])-C.P.Packet.WORKER<=512
    assert info['mount_row']==[0xc000,0xc000,254,254]
    mounted=bytearray(info['restored_decoder']);expected_decoder=bytearray(C.P.NEW)
    mutable={0xaa:0,0xab:0xc0,0xec:254,0xed:0}
    for at,value in mutable.items():assert mounted[at]==value;mounted[at]=expected_decoder[at]
    assert mounted==expected_decoder
    assert info['rows'][2][0]==0xc300 and len(info['encoded'][2])==1268 and info['rows'][2][0]+1268==0xc7f4
    assert info['rows'][2][1:]==(0xc100,1268,1607)
    for index in(0,3,1):
        start=info['rows'][index][0];count=info['rows'][index][2]
        direct=min(count,0xdc00-start)
        addresses=set(range(start,start+direct))|set(range(p['wrap'],p['wrap']+count-direct))
        assert not addresses&set(range(0xc26a,0xc2ba))
    ready=[]
    for i,chunk in enumerate(old['chunks']):
        for offset in range(len(chunk)-5):
            if chunk[offset:offset+5]==bytes.fromhex('adabc0c9a7'):ready.append(dict(chunk=i,offset=offset,bytes='adabc0c9a7'))
    assert ready,'Actual decoded Ready=A7 predicate retained'
    return dict(passed=True,source_qualified=True,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),old_cookie=old['cookie'].hex(),new_cookie=new['cookie'].hex(),
        prefix=dict(bytes='a72602',meaning='magicA7/raw38/decoded-cache-layout2',following13='SHA256(decoded images + complete encoded payload)[:13]',version3_assumed=False),
        validators=dict(actual_warm_AF23_compare_bytes_per_bank=4,cold_AE8A_commit_bytes_per_bank=16,
            warm_cases=tests,old_coherent_cookie_rejected_by_new_fourth_digest_byte=True,Ready_A7_actual_image_sites=ready,
            all_private_decoded_images_and_PRG_runtime_instructions_literal=True,
            scope='Paired-header warm scan retains its already-qualified normal coherent producer contract. No arbitrary tail-corruption guarantee is claimed; cold full16-byte commits and immutable actor layout remain unchanged.'),
        lifetime=dict(helper=[0xc26a,0xc2ba],source_wrap=0xc2c0,bootstrap_copy_bytes=512,
            first_three_output_order=[0,3,1],all_first_three_staging_regions_disjoint_helper=True,
            fifth_raw_mount=[0xc000,0xc000,254,254],no_decoder_execution_between_remount_copy_and_readback=True,
            only_mutable_decoder_bytes={hex(k):v for k,v in mutable.items()},all_other_decoder_bytes_installed_exact=True,
            final_original_input=[0xc300,0xc7f4],final_original_output=[0xc100,0xc747],
            conclusion='The successful raw remount Stage is immediately followed by the original-state Stage initializer and belowC100 original decoder. Its helper has no remaining call path when final state output overwrites it. Any Stage mismatch discards the Stage return and returns carry0 to resident before this continuation; root/Render actual fault/ISR tests remain separately attributed.'),
        grant_SHA256=H(Path('docs/qa/allocations/prince-byte-codec-1215.json').read_bytes()))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=C.Build.C.ROM.read_bytes();q=review(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['Prince_byte_restore_independent_lifetime_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('PRINCE_INDEPENDENT_LIFETIME',q['candidate_SHA256'],q['validators'],flush=True)

if __name__=='__main__':main()
