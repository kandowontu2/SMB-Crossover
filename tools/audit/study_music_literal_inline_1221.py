"""Separate14B literal fast path inside the current shared-fetch EXT lease."""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json,time
import compose_music_shared_fetch_1221 as Parent

S,Pin=Parent.Frozen,Parent.Frozen.Pin
H=lambda b:sha256(b).hexdigest()


def program():
    before=Parent.program()['after'];text=Parent.program()['source'];replace=S.Token.Reader.L.replace
    text=replace(text,'ReadSite1:\n jsr Fetch\n sta ($00),y\n',
        '''ReadSite1:
 lda $da26
 beq LiteralCold
 dec $da26
 lda $2007
LiteralReady:
 sta ($00),y
''')
    text=replace(text,'StreamStart: .byte',
        'LiteralCold:\n jsr Fetch\n jmp LiteralReady\nStreamStart: .byte')
    after=S.Token.Reader.L.W.Routes.S.M.assemble(text,{'HOOK':(0xa2ec,660),'EXT':(0xda2c,466),'AUX':(0xd767,25)})
    sizes={k:len(v)for k,v in after['images'].items()};assert sizes=={'HOOK':660,'EXT':466,'AUX':24},sizes
    assert before['images']['HOOK']==after['images']['HOOK']and before['images']['AUX']==after['images']['AUX']
    for name in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert before['symbols'][name]==after['symbols'][name],name
    at,_,old=Parent.program()['source_record']
    new=(after['images']['EXT']+after['images']['AUX'].ljust(25,b'\0')[::-1]).ljust(512,b'\0')
    return dict(before=before,after=after,source=text,sizes=sizes,record=(at,old,new))


def runner():
    # Shared-fetch S.run validates every static EXT byte first. Compare the
    # three remaining JSR sites; inline ReadSite1 is covered by that validation.
    text=inspect.getsource(S.run)
    old="for i in range(4)]\n        if new:"
    assert text.count(old)==1;text=text.replace(old,"for i in(0,2,3)]\n        if new:")
    assert text.count("assert readers==[z['Fetch']]*4")==1
    text=text.replace("assert readers==[z['Fetch']]*4","assert readers==[z['Fetch']]*3")
    scope=dict(vars(S));exec(compile(text,'<literal-inline-positive>','exec'),scope)
    return scope['run']


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();start=time.monotonic()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    p=program();at,old,new=p['record'];assert raw[at:at+512]==old
    restored=Parent.inverse(raw);assert Parent.compose(restored)==raw
    image=raw[:at]+new+raw[at+512:];assert image[:at]==raw[:at]and image[at+512:]==raw[at+512:]
    seal=json.loads((Pin.ROOT/'docs/qa/music-shared-fetch-qualification-1221.json').read_bytes())['source_seal']['sources']
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    run=runner();rows=[];P=S.Token.Reader.L.Profile
    with P.T.context():
        for target in range(16):
            for warm in(False,True):
                left,before=run(raw,p['before'],target,warm,True);right,after=run(image,p['after'],target,warm,True)
                assert left==right,('Literal-inline public state',target,warm,[k for k in left if left[k]!=right[k]])
                row=dict(target=target,warm=warm,parent=before,child=after,saved_cycles=before['cycles']-after['cycles']);rows.append(row)
                print('MUSIC_LITERAL_INLINE_POSITIVE',target,warm,row['saved_cycles'],flush=True)
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    q=dict(passed=True,positive_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),rows=rows,
        budget=dict(HOOK660_literal=True,AUX25_literal=True,EXT_before_used452_after466=True,source_packet512=True,new_allocation=0),
        exact='All32cold/warm LoadIfNeeded: publicAXYP/SP/liveSMC+stack/ZP/all8RAM/maps/PPU/CHR/orderedIO/readcount equal. Each emittedEXT byte validated except existingIndex/Lower/RefillCall state; semanticreader mode equal. Inline literal uses original counter and delegates every low0 case to unchangedFetch.',
        fixed_addresses='All public HOOK continuations unchanged; AUX and its source boundary after466EXT bytes unchanged. OtherthreeReadSites remainstaticFetch; inlineReadSite1 is immutablecode.',
        untouched_parent_sealed_sources=seal,source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),
        pending='Positive only. Inline/rawflags/counter-coldcall/liveframes/readbyte timing and genuineproducer/mask/reenable gates remain pending; no broadqualification or native claim.',seconds=round(time.monotonic()-start,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_literal_inline_positive_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/music-literal-inline-positive-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_LITERAL_INLINE_COMPLETE',q['candidate_SHA256'],q['seconds'],flush=True)


if __name__=='__main__':main()
