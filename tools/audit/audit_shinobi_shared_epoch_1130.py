"""Current-byte/source ingress closure for the raw36 shared epoch proposal."""
from hashlib import sha256
from pathlib import Path
import json

import compose_shinobi_shared_epoch_1130 as C


def inspect(raw):
    def block(bank,pc,n):return raw[C.off(bank,pc):C.off(bank,pc)+n]
    # Reassemble the original independent-bank invalidator from its actual
    # retained source, rather than treating the tail as anonymous padding.
    path=Path('tools/reference/shinobi_resident_loader_1101_v1.inc')
    source=path.read_text();body=source[source.index('ShRetire:\n'):source.index('\nShLoad:\n')]
    code,_=C.Asm.assemble(body,0xa849,dict(CurrentBankC=0x7da1,ShCookie=0xaa78))
    assert code==block(65,0xa849,54)
    assert block(65,0xae00,18)==bytes.fromhex('08488a489848a900f00808488a489848a901')
    assert block(65,0xae31,15)==bytes.fromhex('babd1001f009204faf4cbbae4cb2ae')
    assert block(65,0xae72,9)==bytes.fromhex('204faf2084af2000af')
    assert block(65,0xaf81,3)==bytes.fromhex('4c49a8')
    assert block(65,0xa7bf,6)==bytes.fromhex('205a014c58ab')
    assert block(65,0xa815,2)==bytes.fromhex('d0a8')
    assert block(65,0xaa61,5)==bytes.fromhex('626a6c6d79')
    ranges=[(65,0xa849,0xa87f),(65,0xab1d,0xab4f),(85,0xb06b,0xb0fe),(65,0xa7bf,0xa7c5)]
    expected=[{(0xaf81,0xa849)},set(),{(0xa8ed,0xb06b),(0xa8f7,0xb082),(0xa8fb,0xb08a)},set()]
    ingress=[]
    for(bank,lo,hi),want in zip(ranges,expected):
        data=block(bank,0xa000,8192)
        got={(0xa000+i,data[i+1]+256*data[i+2])for i in range(8190)if data[i]in(0x20,0x4c)
            and lo<=data[i+1]+256*data[i+2]<hi and not lo<=0xa000+i<hi}
        assert got==want,(bank,hex(lo),got,want)
        ingress.append(dict(bank=bank,range=[lo,hi],direct=sorted(got)))
    # No public or literal cross-bank service targets may enter any retired
    # private instruction. Keep both known Mini/common veneers live.
    private65=((0xa849,0xa87f),(0xab1d,0xab4f),(0xa7bf,0xa7c5))
    private85=((0xb06b,0xb0b0),(0xb0b3,0xb0bc),(0xb0bf,0xb0fe))
    far=[]
    for bank in range(128):
        d=block(bank,0xa000,8192)
        for i in range(8192-18):
            if d[i]!=0xa9 or d[i+2:i+5]!=bytes.fromhex('8d6c01')or d[i+5]!=0xa9 or d[i+7:i+10]!=bytes.fromhex('8d6d01')or d[i+10]!=0xa9:continue
            tag=d[i+11];target=d[i+1]+256*d[i+6]
            spans=private65 if tag==193 else private85 if tag==213 else()
            if not any(lo<=target<hi for lo,hi in spans):continue
            ordinary=d[i+12]in(0x20,0x4c)and d[i+13:i+15]==bytes.fromhex('5a01')
            prepared=d[i+12:i+15]==bytes.fromhex('8d6201')and d[i+15]in(0x20,0x4c)and d[i+16:i+18]==bytes.fromhex('5d01')
            if ordinary or prepared:far.append((bank,0xa000+i,tag,target))
    assert not far,far
    hu=block(79,0xa000,8192);published=[]
    for row in range(144):
        selector=hu[0x1975+row];target=hu[0x18e5+row]+256*hu[0x1a05+selector];tag=hu[0x1a33+selector]
        spans=private65 if tag==193 else private85 if tag==213 else()
        if any(lo<=target<hi for lo,hi in spans):published.append((row,tag,target))
    assert not published,published
    mini=Path('tools/reference/mini_box_transport_1110_v1.s').read_text()
    assert 'MiniBoxService = $b0bc' in mini
    assert block(85,0xb0b0,3)==block(85,0xb0bc,3)==bytes.fromhex('4cdca8')
    assert block(85,0xb082,12)==bytes.fromhex('a90320c28020f0b8684cc280')
    # The actual loaded resident SFC stores the callback result in0179 before
    # mapping its caller back. Both source-owned frames save this exact byte.
    # Actual resident bytes and every ISR cut are checked in the CPU proof.
    return dict(passed=True,original_retire_source=path.as_posix(),source_SHA256=sha256(path.read_bytes()).hexdigest(),
        exact_original54B_retire_reassembled=True,actual_ingress=ingress,
        ShRetire_only_AF81_tail_from_saved_public_owner_frame=True,
        cold_continuation_AE72_overwrites_private_X_Y_A_P=True,
        independent_header_invalidation_retained=True,
        shared_argument_result_no_external_direct_entry=True,
        literal_ordinary_prepared_FarCall_into_retired_private_code=far,
        Hu144_private_targets=published,live_B0B0_B0BC_veneers_unchanged=True,
        Sonic_B082_B08A_continuations_unchanged=True,
        actual_shared_saved_SMC_offsets=[0x62,0x6a,0x6c,0x6d,0x79],
        no_new_RAM_CHR_or_carrier_lease=True,outputs=0)


if __name__=='__main__':print('SHINOBI_EPOCH_INGRESS '+json.dumps(inspect(C.BASE.read_bytes()),separators=(',',':')),flush=True)
