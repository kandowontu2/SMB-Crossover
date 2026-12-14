"""Compile music routing for exactly the ready rows, without placeholder streams."""
import json,itertools
import select_music_cache_1214 as C
import stage_gb_bank_1214 as G
S,P=C.S,C.P
OUT=S.ROOT/'build/incremental-music-1214'
NAMES=(*P.PLAN,'GB PIT')

def routes(directories,*,transform=None):
    if not directories or set(directories)-set(NAMES):raise ValueError('Invalid score owners')
    names=[n for n in NAMES if n in directories]
    ids={n:8+i for i,n in enumerate(names)}
    browser=C.BROWSER.split(' cmp #18')[0]
    if 'GB PIT' in ids:
        browser+=f" cmp #41\n bne OlderMusic\n lda #{ids['GB PIT']}\n bne Prep\nOlderMusic:\n"
    game=C.GAME.split(' cmp #4\n beq Getsu')[0]
    if 'GETSU FUMA' in ids:game+=' cmp #4\n beq Getsu\n'
    else:game+=' cmp #4\n'
    game+=' bcs Bypass\n adc #2\n bne Accepted\n'
    if 'GETSU FUMA' in ids:game+='Getsu:\n lda #8\n'
    game+='Accepted:\n jmp GameLoad\nBypass:\n jmp Confirm\nNotCV:\n'
    for owner,addr,mask,opts in (
        (16,0x730b,96,[(32,'JAY MCCRAY'),(64,'STEVE HERMANN')]),
        (43,0x5ffe,255,[(3,'SONIC'),(4,'SUPER SONIC')]),
        (6,0x5fe0,255,[(1,'GB PIT')])):
        ready=[(v,n)for v,n in opts if n in ids]
        if not ready:continue
        game+=f' cmp #{owner}\n bne Skip{owner}\n lda ${addr:04x}\n'
        if mask!=255:game+=f' and #{mask}\n'
        for v,n in ready:
            game+=f' cmp #{v}\n bne Miss{owner}_{v}\n lda #{ids[n]}\n bne GameLoad\nMiss{owner}_{v}:\n'
        game+=f' jmp Confirm\nSkip{owner}:\n'
    simple={23:0,31:1,41:2,32:7}
    for owner,n in ((42,'GETSU FUMA'),(36,'SHINOBI'),(26,'MR GIMMICK')):
        if n in ids:simple[owner]=ids[n]
    game+=' tax\n'+C.GAME.split(' tax\n')[1].split('Owner: .byte')[0].replace('ldx #6',f'ldx #{len(simple)-1}')
    game+='Owner: .byte '+','.join(map(str,simple))+'\nIndexByOwner: .byte '+','.join(map(str,simple.values()))+'\nHit:\n lda IndexByOwner,x\n'
    extra=[directories[n]for n in names]
    def extend(src):
        text=C.typed_route(src,extra,browser,game)
        return transform(text) if transform else text
    return S.assemble(extend=extend)

def test(raw):
    with G.patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    rows,new=P.proposed(base)
    assert list(P.M.read_rows(raw))==rows
    metrics=[]
    for k in range(1,9):
        for subset in itertools.combinations(NAMES,k):
            dirs={n:(1,[(130+i,0)]) for i,n in enumerate(subset)}
            obj=routes(dirs)
            select=C.choices(obj)
            active=rows+[r for r in new if P.label(r) in subset]
            indices={n:8+i for i,n in enumerate(subset)}
            for i,r in enumerate(active):
                name=P.label(r)
                if name in NAMES or name=='ROLL':
                    assert select('Browser',{0x7308:128,0x73c9:i})==indices.get(name),(subset,name)
            for r in new+[rows[41],rows[18]]:
                name=P.label(r)
                assert select('Game',{0x6002:r['raw_id'],r['variant_pointer']:r['variant_value']})==indices.get(name),(subset,name)
            for owner,ptr,val,expected in [(5,0x5fe7,4,indices.get('GETSU FUMA')),(5,0x5fe7,3,5),
                      (16,0x730b,96,None),(43,0x5ffe,2,None),(6,0x5fe0,0,None),(0,0x730a,4,6)]:
                assert select('Game',{0x6002:owner,ptr:val})==expected
            metrics.append({n:len(v)for n,v in obj['images'].items()})
        print(k,metrics[-1],flush=True)
    return dict(parent=S.H(raw),combinations=len(metrics),maximum={n:max(m[n]for m in metrics)for n in metrics[0]},
                scope='CPU selection with one directory entry per ready bank. No playback or delivery.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
