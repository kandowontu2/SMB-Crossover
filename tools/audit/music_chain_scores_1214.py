"""Qualify mixed one/two-bank real score loads in disposable in-memory spans."""
import json
from pathlib import Path
import music_chain_1214 as C
import getsu_music_1214 as Getsu
import shinobi_music_component_1214 as Shinobi
import silius_dispatch_1214 as Jay
import steve_music_1214 as Steve
import sonic_music_1214 as Sonic
import compile_gb_music_1214 as Compiler

S=C.S
OUT=S.ROOT/'build/music-chain-scores-1214'


def components():
    scores={'GETSU FUMA':Getsu.component()[0]}
    sh=Shinobi.component()
    scores['SHINOBI']=[bytes(sh['images']['SHINOBI']).ljust(8192,b'\0')]
    source=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    banks=Jay.package(source,Jay.receipt('silius-state'))
    scores.update(Jay.embed({'JAY MCCRAY':banks}))
    scores['STEVE HERMANN']=Steve.prepared()[0]
    for name,variant in [('SONIC','sonic'),('SUPER SONIC','super')]:
        score,_=Sonic.scores(variant,max_rows=256)
        scores[name]=[Compiler.compile_bank(score,43)[0]]
    return scores


def test():
    raw=S.ROM.read_bytes()
    image=bytearray(raw)
    scores=components()
    reserved={p for _,pages in C.FIXED for p,_ in pages}|{493,*range(740,756)}
    spans=[(p,s,s+128) for p in range(23,1023,5) if p not in reserved for s in (96,576,896)]
    for p,s,e in spans:
        image[S.CHR+p*1024+s:S.CHR+p*1024+e]=bytes(e-s)
    dirs={}
    report={}
    for name,banks in scores.items():
        dirs[name],parts=C.store(image,spans,banks)
        del spans[:len(parts)]
        report[name]=dict(parts=len(parts),payload=sum(n for _,_,n in parts),
                          overhead=len(parts)*4,hashes=list(map(S.H,banks)))
    obj=C.A.routes(dirs,transform=C.linked)
    m=C.machine(bytes(image),obj)
    names=[n for n in C.A.NAMES if n in scores]
    for i in [*range(len(names)),0,5,3,1]:
        key=names[i]
        row=report[key]
        result=C.run(m,8+i)
        assert result['banks'][5:5+len(scores[key])]==row['hashes']
        row['cycles']=result['cycles']
        print(key,row['payload'],row['parts'],row['cycles'],flush=True)
    return dict(parent=S.H(raw),rows=report,scope='Real scores, synthetic storage, no installation. Sonic sets use capped 256-row arrangements. Only Jay includes final area hook.')


if __name__=='__main__':
    report=test()
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
