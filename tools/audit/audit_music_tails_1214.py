"""Read-only physical CHR usage screen. No storage permission is inferred."""
import audit_celeste_tails_1214 as T
from shared_decode_music_1214 import PIN,OUT
from unittest.mock import patch
import json
TARGET=OUT.parent/'music-tails-1214'/'proof.json'
# Page 318 holds the end of a live archive. Pages 300 and 733 are
# known exclusions, included here to check coverage of the probes.
def main():
    image=T.B.ROM.read_bytes()
    assert T.H(image)==PIN
    chr0=image[1048592:]
    starts={}
    for p in range(1024):
        used=len(chr0[p*1024:p*1024+1024].rstrip(b'\0'))
        if used<=512 and p!=318:starts[p]=(used+31)//32*32
    assert starts[300]==96 and starts[733]==192
    with patch.multiple(T,STARTS=starts,PAGES=tuple(starts),PIN=PIN,OUT=TARGET):
        T.main()
    q=json.loads(TARGET.read_bytes())
    owners={p:[name for name,values in q['reads'].items() if str(p) in values] for p in starts}
    q['observed_readers']=owners
    q['excluded']=[300,733]
    q['unobserved_bytes']=sum(1024-starts[p] for p,n in owners.items() if not n and p not in q['excluded'])
    q['scope']+=' Zero observed reads do not establish safe storage. Excludes later animation, attacks, death and other areas.'
    TARGET.write_text(json.dumps(q,indent=2)+'\n')
    print('Observed pages',[(p,len(n))for p,n in owners.items() if n],q['unobserved_bytes'])
if __name__=='__main__':main()
