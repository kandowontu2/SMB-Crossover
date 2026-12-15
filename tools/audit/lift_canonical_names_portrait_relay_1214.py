"""Lift only the completed A1 comparison through a relocated identical relay.

The original638d proof and its provenance are retained. This does not qualify
the new nonzero-timer entry or portrait interrupts; those belong to its owner.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_roster_canonical_names_1214 as Names
import compose_lives_chr_loan_1214 as Portrait

H=lambda b:sha256(b).hexdigest()
OLD=bytes.fromhex('a91ad0008d6c01a9be8d6d01a9ef4c5a01eaeaeaeaeaeaa9804c29b3eaeaea60')
NEW=bytes.fromhex('ad9d07d01aa91ad0008d6c01a9be8d6d01a9ef4c5a01eaa9804c2eb3eaeaea60')
PREDECESSOR='638df3f08566946bcddea8d2f7be3496fc2bd2bc0774023c3846b5ad9caa42ac'
CURRENT='208e76cbe509df2f4da87ff29c64aed8111bb782fd11d86678fbe298fe450a43'


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Names.ROM.read_bytes();new=Portrait.compose(raw,grant=True)
    at=Names.off(3,0xb325);assert new[at:at+32]==NEW and len(OLD)==len(NEW)==32
    old=bytearray(new);old[at:at+32]=OLD;old=bytes(old)
    assert H(old)==PREDECESSOR and H(new)==CURRENT
    assert old[:at]==new[:at]and old[at+32:]==new[at+32:]
    # DisplayIntermediate calls only the fixed B33C entry. Both paths load
    # A80 then execute the same straight13B body before jumping to015A.
    body=bytes.fromhex('8d6c01a9be8d6d01a9ef4c5a01')
    assert OLD[23:28]==bytes.fromhex('a9804c29b3')and NEW[23:28]==bytes.fromhex('a9804c2eb3')
    assert OLD[4:17]==NEW[9:22]==body
    assert NEW[:5]==bytes.fromhex('ad9d07d01a')and NEW[-1]==0x60
    image=Names.compose(new);assert image==Portrait.compose(Names.compose(raw),grant=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    prior=outer['roster_canonical_final_1214'];base=outer['roster_canonical_names_1214']
    assert prior['source_qualified']and prior['combined_all101']and len(prior['rows'])==101
    assert prior['portrait_source_SHA256']=='778bd2c286acdbe310a618122ee3c6f334ae4484b96dc0772a7d792e40e5a237'
    assert prior['parent_SHA256']==H(raw)and prior['name_candidate_SHA256']==H(Names.compose(raw))
    assert prior['name_source_SHA256']==H(Path(Names.__file__).read_bytes())==base['source_SHA256']
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),
        old_portrait_SHA256=H(old),current_portrait_SHA256=H(new),combined_SHA256=H(image),
        prior_proof_namespace='roster_canonical_final_1214',prior_proof_SHA256=H(json.dumps(prior,sort_keys=True,separators=(',',':')).encode()),
        preserved_original_provenance=True,actual_A1_selections=101,maximum_queue_bytes=prior['maximum_combined_A1_queue_bytes'],
        journal=dict(bank=3,start=0xb325,before=OLD.hex(),after=NEW.hex()),
        equivalence=dict(entry=0xb33c,A=128,old_body=0xb329,new_body=0xb32e,body=body.hex(),
            no_relative_branch_JSR_or_PC_sensitive_data_read=True,AXYP_stack_writes_cycles_and_farcall_destination_identical=True),
        scope='Completed actual DisplayIntermediate/A1 all101 comparison only. New B325 nonzero-timer entry and portrait ISR proof remain owned by portrait qualifier.',
        source_SHA256=H(Path(__file__).read_bytes()),portrait_source_SHA256=H(Path(Portrait.__file__).read_bytes()),names_source_SHA256=H(Path(Names.__file__).read_bytes()))
    outer['roster_canonical_portrait_relay_lift_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CANONICAL_A1_RELAY_LIFT '+json.dumps(dict(passed=True,combined_SHA256=q['combined_SHA256'],selections=101,queue=q['maximum_queue_bytes']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
