"""Fingerprint source revisions and compare APU store contexts without emitting song data."""
from music_source_inventory_1214 import ROOT,FILES,sha256,Path,json
from itertools import combinations
from struct import iter_unpack
from py65.devices.mpu6502 import MPU
OUT=ROOT/'build/remaining-sources-1214'
def genesis(path):
    r=path.read_bytes()
    assert r[256:268]==b'SEGA GENESIS'
    assert int.from_bytes(r[0x1a0:0x1a4],'big')==0
    assert int.from_bytes(r[0x1a4:0x1a8],'big')+1==len(r)==2097152
    checksum=sum(w for w, in iter_unpack('>H',r[512:]))&65535
    assert checksum==int.from_bytes(r[0x18e:0x190],'big')
    return dict(filename=path.name,sha256=sha256(r).hexdigest(),size=len(r),checksum=hex(checksum),
                title=' '.join(r[0x150:0x180].decode('ascii').split()),revision=r[0x180:0x18e].decode('ascii'))
def sites(bank):
    return [i for i in range(32,len(bank)-35) if bank[i] in (140,141,142,153,157)
            and bank[i+2]==64 and bank[i+1] in (*range(20),21,23)]
def span(a,b,i,j):
    left=right=0
    while left<min(i,j) and a[i-left-1]==b[j-left-1]:left+=1
    while right<min(len(a)-i,len(b)-j) and a[i+right]==b[j+right]:right+=1
    return left+right
def normalized(bank,i):
    # Decode forward only, stopping at a return or unconditional transfer.
    widths=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,
                abs=3,abx=3,aby=3,ind=3)
    result=[]
    for _ in range(96):
        if i>=len(bank):break
        op=bank[i]
        name,mode=MPU.disassemble[op]
        if name in ('???','BRK'):break
        size=widths[mode]
        if i+size>len(bank):break
        v=int.from_bytes(bank[i+1:i+size],'little')
        result.append((op,v if mode in ('imm','rel') or 0x4000<=v<=0x4017 else None))
        if name in ('RTS','RTI','JMP'):break
        i+=size
    return result
def common(x,y):
    return next((i for i,(a,b) in enumerate(zip(x,y)) if a!=b),min(len(x),len(y)))
def compare(a,b):
    x,y=sites(a),sites(b)
    matches=[(span(a,b,i,j),i,j)for i in x for j in y if a[i:i+3]==b[j:j+3]]
    left=[normalized(a,i)for i in x]
    right=[normalized(b,j)for j in y]
    return dict(longest_normalized_instructions=max((common(u,v)for u in left for v in right),default=0),
                longest_exact_store_context=max((k for k,i,j in matches),default=0),
                sites=[len(x),len(y)],sites_matching_32_bytes=[len({r[d]for r in matches if r[0]>=32}) for d in (1,2)])
def main():
    md=genesis(Path('C:/from laptop/Miyoo Onion Backup/Roms/MD/Sonic The Hedgehog 3 (USA).md'))
    meta=json.loads((ROOT/'docs/qa/music-sources-1214.json').read_bytes())['sources']
    layout=json.loads((ROOT/'docs/qa/music-layout-1214.json').read_bytes())
    ids=[r for r in layout['identities'] if r['name'] in ('SONIC','SUPER SONIC')]
    assert len(ids)==2
    banks={}
    for name,file in FILES.items():
        r=(Path('C:/NES')/file).read_bytes()
        assert sha256(r).hexdigest()==meta[name]['sha256']
        bank=max(meta[name]['possible_stores'],key=lambda d:d['sites'])['bank']
        start=16+8192*bank
        banks[name]=r[start:start+8192]
    pairs={a+' / '+b:compare(banks[a],banks[b])for a,b in combinations(banks,2)}
    report=dict(genesis=md,selectors=ids,comparisons=pairs,
        scope='Exact matches around possible APU stores in each highest-count PRG bank. Relocations and indirect writes can evade this comparison. No equivalence or playback claim.')
    print(md,[(k,v['longest_normalized_instructions'])for k,v in pairs.items()])
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
