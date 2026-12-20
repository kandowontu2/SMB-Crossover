"""Pair the two odd-length roster clears. Preserve all caller flags."""
import json
from pathlib import Path
import study_lives_clear_1215 as Clear
from study_prince_byte_group_1215 import assemble

def program(roster):
    lo,hi,y,end,addr,size=(55,107,207,111,0xb4af,32) if roster else (212,95,51,104,0xa240,36)
    shot='' if roster else 'sta $6005'
    code,_=assemble(f'''lda #{lo}
 sta $03
 ldx #{hi}
 stx $04
 lda #0
 {shot}
 ldy #{y}
 bne Odd
Pair:
 sta ($03),y
 iny
Odd:
 sta ($03),y
 iny
 bne Pair
 inx
 stx $04
 cpx #{end}
 bne Pair
 ldx $03
 tay
'''+('' if roster else ' rts'),addr)
    assert len(code)==size
    return code

def transform(raw,reverse=False):
    result=bytearray(raw)
    for addr,flag in ((Clear.AT,False),(Clear.SECOND,True)):
        old,new=Clear.program(flag),program(flag)
        assert raw[addr:addr+len(old)] in (old,new)
        result[addr:addr+len(old)]=old if reverse else new
    return bytes(result)

def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)

def run():
    raw=Clear.Lives.ROM.read_bytes()
    candidate=compose(raw)
    assert inverse(candidate)==raw and raw!=candidate
    costs=[]
    for flag in (False,True):
        for p in (0,1,36,100,255):
            left,a=Clear.trial(Clear.program(flag),p,flag)
            right,b=Clear.trial(program(flag),p,flag)
            assert left==right and b<a
        costs.append([a,b])
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    data['shared_lives_pairs_1215']=dict(parent=Clear.H(raw),candidate=Clear.H(candidate),costs=costs)
    path.write_text(json.dumps(data))
    print(costs,Clear.H(candidate))

if __name__=='__main__':run()
