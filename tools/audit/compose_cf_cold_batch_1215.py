"""Strict local CF440B→476B history-batch prefix; private qualification.

No installed-parent dependency: both prefixes are reassembled from frozen
source and exact current directory. Invert this prefix before older CF
archive/art transforms. No ROM writer, encoder, emulator or allocation.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import struct

import study_cf_cold_batch_1215 as Prototype

Stream,Prior=Prototype.Stream,Prototype.Prior
AT=2006032
OLD_SHA='af17cc04ccef48c9a05ee010c0ffc1077ea1c743ad2a072027db6350815e7d01'
NEW_SHA='50ecc8b6d53fc2702f69c77f5ee5caba2700a2d094ec7e2bb3f95f88b405cbb4'
TAIL_SHA='98d2a60f23895e57d58859814c8be2e9cb441ebb55cab9f94917bcf9b350e872'
COOKIE=bytes.fromhex('a71f00074d921f1afd553269998316af')
COOKIE_SITES=(573373,642966)
DIRECTORY=tuple(struct.iter_unpack('3B',bytes.fromhex('a7000eac3d0fb0fb0e')))
SOURCE_QUALIFIED=False
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def program():
    original,_,_=Stream.program(DIRECTORY)
    sources=[]
    old=Stream.SOURCE.split('PutByte:\n',1)[0]+Prior.LOOPS
    sources.append(old)
    new=Stream.SOURCE.split('PutByte:\n',1)[0]+Prior.LOOPS.split('HistoryRun:\n',1)[0]+Prototype.HISTORY
    start=new.index('HistoryDone:\n');end=new.index('HistoryBad:\n',start)
    new=new[:start]+Prototype.INLINE_SUCCESS+new[end:]
    assert new.count('GetByte:\n txa\n bpl History\n')==1
    new=new.replace('GetByte:\n txa\n bpl History\n','GetByte:\n')
    start=new.index('History:\n');end=new.index('PutByte:\n',start)
    new=new[:start]+new[end:];sources.append(new)
    symbols=dict(Directory=Stream.DIRECTORY,Mode=Stream.MODE,SavedC=Stream.SAVED_C,
        BankIndex=Stream.BANK,Page=Stream.PAGE,Result=Stream.RESULT,Init=Stream.INIT)
    prefixes=[];layouts=[]
    for source,size,expected in zip(sources,(440,476),(OLD_SHA,NEW_SHA)):
        assert source.count(' inc $86\n pha\n')==1
        source=source.replace(' inc $86\n pha\n','StreamWrap:\n inc $86\n pha\n')
        text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),source)
        code,labels=Stream.Z.Base.Asm.assemble(text,Stream.ORIGIN,symbols)
        assert len(code)==size<=480
        prefix=bytearray(original);prefix[:480]=code.ljust(480,b'\xff');prefix=bytes(prefix)
        assert prefix[480:]==original[480:]and H(prefix)==expected
        prefixes.append(prefix);layouts.append(dict(code_bytes=size,labels=labels))
    return tuple(prefixes),tuple(layouts)


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    (old,new),_=program();actual=raw[AT:AT+512]
    assert actual in(old,new),'Exact current440B or476B CF prefix required'
    assert H(raw[AT+512:AT+24576])==TAIL_SHA,'Current v7 compressed streams/body/shot tail required'
    assert all(raw[site:site+16]==COOKIE for site in COOKIE_SITES),'Current full CFv7 external cookie views'
    following=old if reverse else new
    if actual==following:return raw
    image=raw[:AT]+following+raw[AT+512:]
    assert image[:AT]==raw[:AT]and image[AT+480:]==raw[AT+480:]
    return image


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)


def recipe(output):
    raw=Prototype.T.ROM.read_bytes();assert H(raw)==Prototype.PIN
    image=compose(raw);reference,_,_=Prototype.program(raw,True)
    assert image==reference and inverse(image)==raw
    assert compose(image)==image and inverse(raw)==raw
    # Deliberate unrelated-byte variation tests transformer composition only,
    # without treating that byte tuple as an initialized runtime fixture.
    disjoint=bytearray(raw);disjoint[1234]^=1;disjoint=bytes(disjoint)
    assert inverse(compose(disjoint))==disjoint
    prefixes,layouts=program()
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,source_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),old_prefix_SHA256=H(prefixes[0]),new_prefix_SHA256=H(prefixes[1]),
        current_compressed_art_tail_SHA256=TAIL_SHA,cookie=COOKIE.hex(),
        old_code_bytes=440,new_code_bytes=476,fixed_directory_state_init=[0xa1e0,0xa200],
        exact_inverse_idempotence_and_disjoint_composition=True,installed_parent_not_read_by_transform=True,
        changed_offsets=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b],
        source_SHA256=H(Path(__file__).read_bytes()),prototype_source_SHA256=H(Path(Prototype.__file__).read_bytes()),
        production_qualified=False,remaining='Transaction/fault qualification and final source binding still pending; root private native controls are separate.')
    assert all(AT<=i<AT+480 for i in q['changed_offsets'])
    assert Prototype.T.ROM.read_bytes()==raw
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_cold_batch_recipe_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_BATCH_RECIPE '+json.dumps({k:q[k]for k in('passed','candidate_SHA256','new_code_bytes','source_qualified')}),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();recipe(a.output)
