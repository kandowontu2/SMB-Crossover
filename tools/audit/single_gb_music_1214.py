"""Build only the selected alternate, preserving the 68-row installed sound test."""
import json
import mount_gb_audio_1214 as M
G=M.G
I,S=G.I,G.S
OUT=S.ROOT/'build/gb-single-1214'
def route(src,pages):
    text=I.plan(src,[(1,pages)])
    text=text.replace(' cmp #10\n bcc ButtonDone',''' cmp #41
 bne PriorMenu
 lda #8
 bne Prep
PriorMenu:
 cmp #10
 bcc ButtonDone''')
    text=text.replace('OtherOwner:', '''OtherOwner:
 cmp #6
 bne Legacy
 lda $5fe0
 cmp #1
 bne Confirm
 lda #8
 bne GameLoad
Legacy:''')
    assert 'Legacy:' in text and 'PriorMenu:' in text
    return text
def candidate(raw,player,entry):
    with G.patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    plan=json.loads((S.ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())
    assert plan['parent']==S.H(base)
    pages=sorted(map(tuple,plan['pages']),key=lambda pair:pair[1])
    packed=S.encode(player)
    if len(packed)>plan['capacity']:raise ValueError('Score exceeds screened space')
    used=[]
    buf=bytearray(raw)
    for p,start in pages:
        if not packed:break
        a=S.CHR+p*1024+start
        size=1024-start
        assert not any(raw[a:a+size]) and p not in S.STARTS
        chunk,packed=packed[:size],packed[size:]
        buf[a:a+len(chunk)]=chunk
        used.append((p,start))
    assert not packed
    obj=S.assemble(extend=lambda src:route(src,used))
    with G.patch.object(I,'PIN',S.H(buf)):
        image,z=G.R.L.build(bytes(buf),obj)
    image=M.mount(image,entry,z,I.EXTRA[0])
    assert G.R.P.M.read_rows(image)==G.R.P.M.read_rows(raw)
    old=G.R.C.choices(S.assemble(extend=I.A.extend))
    new=G.R.C.choices(obj)
    for i in range(68):
        for kind in range(2):
            for action in (0,16,32,64,128,144):
                state={0x7308:action,0x73ca:kind,0x73c9:i}
                want=8 if i==41 and kind==0 and action==128 else old('Browser',state)
                assert new('Browser',state)==want
    for owner in range(44):
        for alt in range(256 if owner==6 else 1):
            state={0x6002:owner,0x5fe0:alt}
            want=8 if owner==6 and alt==1 else old('Game',state)
            assert new('Game',state)==want
    m=I.machine(image,obj)
    ref=I.machine(raw,S.assemble(extend=I.A.extend))
    for target in range(8):
        I.run(m,8)
        assert bytes(m[0].ram[5])==player
        I.run(m,target)
        I.run(ref,target)
        assert bytes(m[0].ram[5])==bytes(ref[0].ram[5])
    return image,dict(parent=S.H(raw),candidate=S.H(image),pages=used,capacity=plan['capacity'],
                      encoded=len(S.encode(player)),sizes={k:len(v)for k,v in obj['images'].items()})
if __name__=='__main__':
    raw=S.ROM.read_bytes()
    player,entry,_=G.G.fixture()
    image,result=candidate(raw,player,entry)
    print(result,flush=True)
    result['cues']=M.menu(raw,image,entry,68)
    result['scope']='Synthetic audio on the original menu. No game score or nightly.'
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
