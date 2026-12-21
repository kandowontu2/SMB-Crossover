"""Reached native generic loop profile with local DECabsolute timing repair."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json
import study_music_fetch_fallthrough_1221 as Reader
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    source_hash=H(Path(Reader.__file__).read_bytes());assert source_hash=='9a09198d670eb21845c15ff5780e479a2d34e5b2465044e2f7688b235d3e5545'
    raw,installed=Pin.read();p=Reader.program(raw);image=Reader.local(raw,p);obj=p['after'];z=obj['symbols'];P=Reader.L.Profile;R,T=P.R,P.T
    instructions={r['pc']:r for r in obj['instructions']};rows=[]
    class CPU(R.CPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.hist=Counter();self.cycles=Counter();self.regions=Counter();self.tokens=Counter();self.literal=Counter();self.match=Counter()
        def step(self):
            m=self.memory;pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
            record=tag==4 and 0xda2c<=pc<0xdbfe
            if record:
                if pc==z['Next']:self.tokens[m.low_bank]+=1
                if self.y==0 and pc==z['Lit']:self.literal[(m.low_bank,self.x or 256)]+=1
                if self.y==0 and pc==z['Copy']:self.match[(m.low_bank,self.x or 256)]+=1
            before=self.processorCycles;result=super().step();delta=self.processorCycles-before
            if record:
                self.hist[pc]+=1;self.cycles[pc]+=delta
                region='OldDecode'if z['OldDecode']<=pc<z['StreamStart']else'Fetch'if z['Fetch']<=pc<z['Lower']else'OtherEXT'
                self.regions[region]+=delta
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
            hot=[]
            for pc,cycles in c.cycles.most_common(24):
                ins=instructions[pc];hot.append(dict(pc=pc,op=ins['op'],mode=ins['mode'],operand=ins.get('operand'),count=c.hist[pc],cycles=cycles))
            opcycles=Counter();opcounts=Counter()
            for pc,n in c.hist.items():
                key=instructions[pc]['op']+'/'+instructions[pc]['mode'];opcounts[key]+=n;opcycles[key]+=c.cycles[pc]
            estimates={}
            for name,lengths in(('literal',c.literal),('match',c.match)):
                total=sum(length*n for(_,length),n in lengths.items());tokens=sum(lengths.values())
                unroll=sum(((length//2)-(1 if length&1 else 0))*n for(_,length),n in lengths.items())
                estimates[name]=dict(bytes=total,tokens=tokens,mean_length=total/tokens if tokens else 0,
                    unroll2_branch_saving_ignoring_page_cross=unroll,
                    negative_Y_upper_saving_before_pointer_setup=2*total,length_histogram={str(length):sum(n for(_,v),n in lengths.items()if v==length)for length in sorted({k[1]for k in lengths})})
            row=dict(target=target,cycles=c.processorCycles,PPU_reads=m.ppu_reads,region_cycles=dict(c.regions),
                tokens=sum(c.tokens.values()),token_test_CMP80_potential_saving=2*sum(c.tokens.values()),loops=estimates,
                top_instructions=hot,opcode_counts=dict(opcounts),opcode_cycles=dict(opcycles))
            rows.append(row);print('OLDDECODE_PROFILE',target,row['cycles'],row['region_cycles'],row['tokens'],
                estimates['literal']['bytes'],estimates['match']['bytes'],flush=True)
    assert H(Path(Reader.__file__).read_bytes())==source_hash
    receipt=dict(source_only=True,Mesen=False,ROM_files=0,implementation=False,parent_SHA256=H(raw),installed_input_SHA256=installed,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_reader_source_SHA256=source_hash,candidate_SHA256=H(image),
        timing_correction=dict(opcode='CE DEC absolute',library_cycles=3,local_cycles=6,global_table_mutation=False),rows=rows,
        current_budget=dict(HOOK=[0xa2ec,0xa580,660],EXT=[0xda2c,0xdbfe,466],AUX=[0xd767,0xd780,24],
            existing_hook_compaction=13,largest_hook_hole=9,SPLIT='No use in this profile; no new allocation.',static_legacy_tables=['Pages3','High3','Low3']),
        scope='All15 reached cold LoadIfNeeded paths with the frozen fallthrough reader; source CPU, not native frame timing. Hot counts and proposals only, no decoder implementation.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_OldDecode_profile_1221']=receipt
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (P.C.ROOT/'docs/qa/music-olddecode-profile-1221.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')


if __name__=='__main__':main()
