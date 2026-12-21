"""Profile the currently delivered token/copy generic cold-music loader."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json
import compose_music_token_copy_1221 as Token
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()


def current():
    normalized,installed=Pin.read();actual=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(actual)==installed and Pin.normalize(actual)==normalized
    p=Token.program(normalized)
    for at,_,new in p['records']:assert actual[at:at+len(new)]==new,('Delivered generic token preimage',at)
    return actual,p,installed


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    image,p,installed=current();obj=p['after'];z=obj['symbols'];P=Token.Reader.L.Profile;R,T=P.R,P.T
    instructions={r['pc']:r for r in obj['instructions']};rows=[]
    class CPU(R.CPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.hist=Counter();self.cycles=Counter();self.regions=Counter();self.literal=Counter();self.match=Counter();self.types=Counter();self.nativebytes={}
        def step(self):
            m=self.memory;pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
            region=None
            if tag==4 and 0xda2c<=pc<0xdbfe:
                region='OldDecode'if z['OldDecode']<=pc<z['StreamStart']else'Fetch'if z['Fetch']<=pc<z['Lower']else'OtherEXT'
                if pc==z['Next']:self.types['tokens']+=1
                if pc==z['Match']:self.types['match_tokens']+=1
                if pc==z['Lit']and self.y==0:self.literal[self.x+1]+=1
                if pc==z['Copy']and self.y==0:self.match[self.x or 256]+=1
            elif tag==4 and 0xd9e1<=pc<0xda26:
                region='Native_D9E1';self.nativebytes.setdefault(pc,bytes(m[pc+i]for i in range(3)).hex())
            elif tag==0x8e and 0xa2ec<=pc<0xa580:region='HOOK'
            before=self.processorCycles;result=super().step();cost=self.processorCycles-before
            if region:self.hist[pc]+=1;self.cycles[pc]+=cost;self.regions[region]+=cost
            return result
    with T.context():
        seed=R.Bus(dict(T.W.Symbols.bundle(),raw=image));seed[0x5115]=0x8e;seed[0x145]=0x8e;seed[0x5116]=4;seed[0x7da1]=4
        seed[0x5113]=0;seed[0x779]=0xa8;seed[0x77a]=30;seed[0x146]=0
        for target in range(1,16):
            m=R.Fork.clone(seed);m.ram[4][0x1ff0]=0;m[0],m[1],m[2],m[3]=0x37,0x49,0x63,0x85
            c=CPU(memory=m,pc=z['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7;c.stPushWord(0x5aff)
            for _ in range(4000000):
                if(c.pc,c.sp)==(0x5b00,0xd7):break
                assert m[c.pc],('BRK',target,c.pc);c.step()
            else:raise AssertionError(('Load bound',target,c.pc))
            hot=[dict(pc=pc,count=c.hist[pc],cycles=cost,instruction=instructions.get(pc),native_bytes=c.nativebytes.get(pc))for pc,cost in c.cycles.most_common(32)]
            rows.append(dict(target=target,cycles=c.processorCycles,PPU_reads=m.ppu_reads,region_cycles=dict(c.regions),
                tokens=dict(c.types),literal_bytes=sum(k*n for k,n in c.literal.items()),literal_tokens=sum(c.literal.values()),
                match_bytes=sum(k*n for k,n in c.match.items()),match_tokens=sum(c.match.values()),
                literal_histogram=dict(c.literal),match_histogram=dict(c.match),top_instructions=hot,
                instruction_cycles=[dict(pc=pc,count=c.hist[pc],cycles=cost)for pc,cost in sorted(c.cycles.items())]))
            print('DELIVERED_MUSIC_PROFILE',target,c.processorCycles,dict(c.regions),dict(c.types),flush=True)
    q=dict(passed=True,profile_only=True,source_only=True,Mesen=False,ROM_files=0,installed_input_SHA256=installed,
        source_SHA256=H(Path(__file__).read_bytes()),token_source_SHA256=H(Path(Token.__file__).read_bytes()),
        labels=z,rows=rows,budget=dict(HOOK=[0xa2ec,0xa580,660],EXT=[0xda2c,0xdbfe,466],AUX=[0xd767,0xd780,25],
            actual_images={k:len(v)for k,v in obj['images'].items()},source_packet=512),
        codec='Byte tokens: low token0..127 gives literal token+1; high token gives signed12-bit backward offset and3..9 length or explicit byte length. No Elias bit accumulator exists here.',
        candidate='Replace Match PHA / later PLA with TAX / TXA while preserving token in reader-preservedX until Short TAX defines count. Equal bytes and fixed addresses; expected3cycles per match before any branch effects. NativeD9E1 and Fetch must preserve arbitrary tokenX and not depend on caller token stack slot.',
        scope='All15 reached cold LoadIfNeeded paths on delivered token/copy bytes. Local CE6; no native frame or qualification claim.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_delivered_token_profile_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/music-delivered-token-profile-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
