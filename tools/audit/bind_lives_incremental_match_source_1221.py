"""Bind the final four-component source composition without emitting a ROM."""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
import compose_lives_incremental_match_1221 as C

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda value:json.dumps(value,sort_keys=True,separators=(',',':')).encode()
EXPECTED={
    'build/prince-y-cursor-1221/receipt.json':'68bdce9e08a2031bd7d45570827938fbd01cd15c62dce483f85cfa8a6dbe9d98',
    'build/prince-match-cursor-1221/receipt.json':'89e518e4ed2ce3e8264cc4f4e2cbd86878aecbdf50f04a9b060ac4d4d0caa394',
    'docs/qa/music-fetch-fallthrough-1221.json':'575d6fe0ca5bd8d04a9da630dc1ad664f97934feb66f83dac461e56274693a27',
    'docs/qa/music-token-copy-1221.json':'839f65468ab5375b47080dc63fd114560a59672218dc4e54fa07cd550cd7aec5',
}


def run(a):
    target=(a.output/'receipt.json').resolve();before=target.read_bytes();outer=json.loads(before)
    outer.pop('joint_source_binding',None)
    restored=(json.dumps(outer,indent=2)+'\n')
    if b'\r\n'in before:restored=restored.replace('\n','\r\n')
    original_match_receipt=restored.encode()
    assert H(original_match_receipt)==EXPECTED['build/prince-match-cursor-1221/receipt.json']
    receipts={};records=[]
    for name,expected in EXPECTED.items():
        data=original_match_receipt if name=='build/prince-match-cursor-1221/receipt.json'else(ROOT/name).read_bytes()
        assert H(data)==expected,('Frozen receipt',name)
        receipts[name]=json.loads(data);records.append(dict(path=name,SHA256=expected,bytes=len(data)))
    y=receipts[records[0]['path']];m=outer['stack_revision'];r=receipts[records[2]['path']];t=receipts[records[3]['path']]
    assert y['source_qualification']['passed']and m['source_qualification']['passed']
    assert r['qualification']and r['finite']['passed']and r['runtime']['passed']
    assert t['qualified']and t['runtime']['passed']
    assert all(H(Path(module.__file__).read_bytes())==row['source_SHA256']for module,row in(
        (C.Prince,dict(source_SHA256=y['composer_SHA256'])),(C.Match,dict(source_SHA256=m['composer_SHA256'])),
        (C.Reader,r),(C.Music,t)))
    assert m['parent_SHA256']==y['candidate_SHA256']and t['parent_SHA256']==r['candidate_SHA256']
    for section in(y['source_qualification'],m['source_qualification']):
        for name,expected in section['source_hashes'].items():
            name={'composer':'study_prince_y_cursor_1221.py','whole':'qualify_prince_y_cursor_1221.py',
                'output_faults':'check_prince_y_cursor_faults_1221.py','mount_and_validator':'check_prince_y_cursor_mount_1221.py',
                'ISR':'check_prince_y_cursor_isr_1221.py','failure_ISR':'check_prince_y_cursor_isr_1221.py'}.get(name,name)
            assert H((ROOT/'tools/audit'/name).read_bytes())==expected,('Frozen proof dependency',name)
    installed_path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed_path.read_bytes();assert H(raw)=='4fe12d5a196c5bec477d359ac3d7cf016c4928a2e7480ce677577dbb08dbe04a'
    normalized,installed_hash=C.Pin.read();assert installed_hash==H(raw)
    yn=C.Prince.compose(normalized);mn=C.Match.compose(yn)
    rp,mp=C.programs();rn=C.Reader.local(normalized,rp);tn=C.Music.local(rn,mp)
    assert(H(yn),H(mn),H(rn),H(tn))==(y['candidate_SHA256'],m['candidate_SHA256'],r['candidate_SHA256'],t['candidate_SHA256'])
    yp=C.Prince.compose(raw);match=C.Match.compose(yp)
    forward=C.apply_music(match);music=C.apply_music(raw)
    reverse_order=C.Match.compose(C.Prince.compose(music))
    image=C.compose(raw);assert image==forward==reverse_order and H(image).startswith('47afa4e6')
    assert C.inverse(image,raw)==raw
    ym=C.Prince.compose(music)
    music_back=C.Prince.inverse(C.Match.inverse(image,ym),music)
    assert C.apply_music(music_back,True)==raw
    assert C.Prince.inverse(C.Match.inverse(match,yp),raw)==raw
    assert C.apply_music(music,True)==raw

    P=C.Prince.P;old=C.Prince.inspect(raw);payload0=P.Packet.carrier(raw);payload1=P.Packet.carrier(image)
    assert C.Match.program()['wrap']==C.Prince.program()['wrap']==0xc2c0
    assert C.Match.program()['extra_used']==80
    allowed_payload=set()
    for at,b0,b1 in C.Prince.edits(raw)+C.Match.edits(yp):allowed_payload.update(range(at,at+len(b0)))
    changed_payload={i for i,(b0,b1)in enumerate(zip(payload0,payload1))if b0!=b1}
    assert changed_payload<=allowed_payload and max(allowed_payload)<len(old['header_bytes'])
    cursor=len(old['header_bytes']);streams=[]
    for index in(0,3,1):
        packed=old['packed'][index];assert payload0[cursor:cursor+len(packed)]==payload1[cursor:cursor+len(packed)]==packed
        streams.append(dict(stream=index,bytes=len(packed),SHA256=H(packed)));cursor+=len(packed)
    serialized=payload0[cursor:cursor+254];assert len(serialized)==254 and payload1[cursor:cursor+254]==serialized
    cursor+=254;packed=old['packed'][2]
    assert payload0[cursor:cursor+len(packed)]==payload1[cursor:cursor+len(packed)]==packed
    streams.append(dict(stream=2,bytes=len(packed),SHA256=H(packed)))
    hook=C.Reader.L.W.Routes.S.M.off(14,0xa2ec);ext=C.Reader.L.W.EXT
    assert ext==P.CHR+493*1024+512
    allowed={}
    for logical in allowed_payload:
        physical=P.CHR+P.PAGES[logical//1024]*1024+logical%1024
        allowed[physical]='Prince existing decoder/helper in authenticated packet'
    for at in range(P.COOKIE,P.COOKIE+16):allowed[at]='Prince existing16-byte owner cookie'
    for at in range(hook,hook+660):allowed[at]='PRG14 A2EC..<A580 generic music owner'
    for at in range(ext,ext+512):allowed[at]='CHR493 offset512..<1024 generic EXT/AUX source owner'
    changed=[i for i,(b0,b1)in enumerate(zip(raw,image))if b0!=b1]
    assert len(raw)==len(image)and all(at in allowed for at in changed)
    spans=[]
    for at in changed:
        owner=allowed[at]
        if not spans or spans[-1]['file_half_open'][1]!=at or spans[-1]['owner']!=owner:
            spans.append(dict(file_half_open=[at,at+1],owner=owner))
        else:spans[-1]['file_half_open'][1]=at+1
    for row in spans:
        start,end=row['file_half_open'];row.update(before_hex=raw[start:end].hex(),after_hex=image[start:end].hex())
        if start>=P.CHR:row.update(physical_CHR_page=(start-P.CHR)//1024,page_offset=(start-P.CHR)%1024)
        else:row.update(physical_PRG8K=(start-16)//8192,bank_offset=(start-16)%8192)
    def logical(obj,name,size):
        address=obj['symbols'][name]
        for segment,start in(('HOOK',0xa2ec),('EXT',0xda2c),('AUX',0xd767)):
            data=obj['images'][segment]
            if start<=address and address+size<=start+len(data):return data[address-start:address-start+size]
        raise AssertionError(('Logical data outside source images',name,address))
    tables={}
    for name,size in(('Meta',24),('Lower',24),('StreamStart',10),('Pages',3),('High',3),('Low',3),('Tags',16),('Owner',7),('IndexByOwner',7)):
        value=logical(rp['before'],name,size)
        assert logical(rp['after'],name,size)==logical(mp['after'],name,size)==value
        tables[name]=dict(bytes=size,SHA256=H(value))
    archive=(P.CHR+743*1024,P.CHR+756*1024)
    assert raw[archive[0]:archive[1]]==image[archive[0]:archive[1]]
    preservation=dict(all4_actual_encoded_actor_streams=streams,original254_decoder_SHA256=H(serialized),
        original254_decoder_literal=True,all_decoded_actor_chunk_SHA256=list(map(H,old['chunks'])),
        compressed_music_archive743_755_SHA256=H(raw[archive[0]:archive[1]]),music_logical_tables=tables,
        all_bytes_outside_existing_code_packet_cookie_owners_literal=True,
        sprite_art_and_other_CHR_payloads_literal=True,source_wrap_C2C0_and_existing512_bootstrap_only=True)
    dependencies={}
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if path.suffix=='.py'and path.is_relative_to(ROOT):dependencies[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    assert all(H((ROOT/name).read_bytes())==digest for name,digest in dependencies.items())
    assert installed_path.read_bytes()==raw and target.read_bytes()==before
    docs='docs/qa/lives-incremental-match-source-1221.json'
    binding=dict(passed=True,source_only=True,native_complete=False,delivery_complete=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=H(Path(C.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_receipts=records,dependencies=dependencies,
        dependency_set_SHA256=H(J(dependencies)),both_composition_orders_exact=True,both_inverse_orders_exact=True,
        changed_bytes=len(changed),changed_spans=spans,preservation=preservation,compact_manifest=docs,
        scope='Source composition only. Existing first4 runtime cookie predicate and legacy RAM1 PC1904/SP188 terminal preserved; fresh public retry proof is separate from automatic recovery. Native BGM/Prince tests and delivery are incomplete here.',
        aggregate_input_receipt_reconstruction='Remove joint_source_binding and serialize indent2 plus newline with original CRLF convention to recover the frozen match receipt SHA256.')
    outer['joint_source_binding']=binding;target.write_text(json.dumps(outer,indent=2)+'\n')
    compact=dict(binding)
    compact.pop('dependencies');compact['dependency_count']=len(dependencies)
    compact['aggregate']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(target.read_bytes()))
    compact['changed_spans']=[{k:v for k,v in row.items()if k not in('before_hex','after_hex')}for row in spans]
    compact['direct_component_hashes']={Path(module.__file__).name:H(Path(module.__file__).read_bytes())for module in(C,C.Prince,C.Match,C.Reader,C.Music,C.Pin)}
    output=ROOT/docs;output.write_text(json.dumps(compact,separators=(',',':'))+'\n')
    print('LIVES_MATCH_SOURCE_BOUND',H(image),H(target.read_bytes()),H(output.read_bytes()),len(changed),len(spans),len(dependencies),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
