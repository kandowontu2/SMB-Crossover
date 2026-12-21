"""Read-only reached4e79 generic cost/run/last-execution census."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,time
import compose_music_literal_inline_1221 as Literal

F,Pin=Literal.Frozen,Literal.Frozen.Pin
P=F.S.Token.Reader.L.Profile
R,T=P.R,P.T
H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();started=time.monotonic()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    record=Literal.record(raw);assert raw[record['offset']:record['offset']+512]==bytes.fromhex(record['after_hex'])
    seal=json.loads((Pin.ROOT/'docs/qa/music-literal-inline-qualification-1221.json').read_bytes())['source_seal']['sources']
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    obj=Literal.program()['after'];z=obj['symbols'];ins={r['pc']:r for r in obj['instructions']};rows=[]
    def first_call(start,end,target):
        return next(r['pc']for r in obj['instructions']if start<=r['pc']<end and r['op']=='JSR'and r.get('operand')==target)
    spans={
        'Dispatch_prefix':(z['Dispatch'],z['Extended']),
        'Extended_setup_through_first_call':(z['Extended'],first_call(z['Extended'],z['Loaded'],z['Decode'])+3),
        'Legacy_single_setup_through_call':(z['LegacyRoute'],first_call(z['LegacyRoute'],z['Two'],z['OldDecode'])+3),
        'Legacy_two_setup_through_first_call':(z['Two'],first_call(z['Two'],z['Score'],z['OldDecode'])+3),
        'Per_bank_decode_init':(z['OldDecode'],z['Next'])}
    stores={r['pc']for r in obj['instructions']if z['LiteralReady']<=r['pc']<z['Advance']and r['op']=='STA'and r['mode']=='iny'and r.get('operand')==0}
    class CPU(R.CPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.costs=Counter();self.hits=Counter();self.regions=Counter();self.lits=Counter();self.matches=Counter();self.ones=Counter();self.offsets=Counter();self.last={};self.first={};self.output=Counter();self.first_output=None;self.last_output=None;self.first_output_bank={};self.readbacks=Counter()
        def step(self):
            m=self.memory;pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1;region='Other_callers'
            if tag==0x8e and 0xa2ec<=pc<0xa580:region='HOOK'
            elif tag==4 and 0xd9e1<=pc<0xda26:region='Reader_native'
            elif tag==4 and 0xda2c<=pc<0xdbfe:
                if z['Fetch']<=pc<z['Lower']:region='Reader_shared'
                elif z['ReadSite1']<=pc<z['LiteralReady']:region='Reader_literal_inline'
                elif z['LiteralCold']<=pc<z['StreamStart']:region='Reader_literal_cold'
                elif z['LiteralReady']<=pc<z['Match']:region='Literal_store_loop'
                elif z['Copy']<=pc<z['Advance']:region='Copy'
                elif z['Match']<=pc<z['Copy']:region='Match_setup'
                elif z['Advance']<=pc<z['LiteralCold']:region='Advance'
                else:region='EXT_other_init_control'
                if pc==z['Lit']and self.y==0:self.lits[self.x+1]+=1
                if pc==z['Copy']and self.y==0:
                    count=self.x or 256;distance=((m[0]|m[1]<<8)-(m[2]|m[3]<<8))&65535
                    self.matches[count]+=1;self.offsets[distance]+=1
                    if distance==1:self.ones[count]+=1
                if pc in stores:
                    self.output[m.low_bank]+=1;self.last_output=self.processorCycles
                    if self.first_output is None:self.first_output=self.processorCycles
                    self.first_output_bank.setdefault(m.low_bank,self.processorCycles)
            op=m[pc]
            if op in(0xd1,0xc1)and m.low_bank in(5,6):
                zp=m[(pc+1)&65535];zp=(zp+self.x)&255 if op==0xc1 else zp
                pointer=m[zp]|m[(zp+1)&255]<<8;effective=(pointer+(self.y if op==0xd1 else 0))&65535
                if 0x6000<=effective<0x8000:self.readbacks[tag,pc]+=1
            before=self.processorCycles;result=super().step();cost=self.processorCycles-before
            self.hits[tag,pc]+=1;self.costs[tag,pc]+=cost;self.regions[region]+=cost;self.first.setdefault((tag,pc),before);self.last[tag,pc]=before
            return result
    with T.context():
        seed=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));seed[0x5115]=0x8e;seed[0x145]=0x8e;seed[0x5116]=4;seed[0x7da1]=4;seed[0x5113]=0
        seed[0x779]=0xa8;seed[0x77a]=30;seed[0x146]=0
        for target in range(1,16):
            m=R.Fork.clone(seed);m.ram[4][0x1ff0]=0;m[0],m[1],m[2],m[3]=0x37,0x49,0x63,0x85
            c=CPU(memory=m,pc=z['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7;c.stPushWord(0x5aff)
            for _ in range(4000000):
                if(c.pc,c.sp)==(0x5b00,0xd7):break
                assert m[c.pc],('BRK',target,c.pc);c.step()
            else:raise AssertionError(('Cold profile bound',target,c.pc))
            init=[]
            for name,(lo,hi)in spans.items():
                reached=[pc for(tag,pc)in c.last if tag==4 and lo<=pc<hi]
                last=max((c.last[4,pc]for pc in reached),default=None)
                init.append(dict(name=name,span=[lo,hi],bytes=hi-lo,reached_heads=len(reached),last_instruction_cycle=last,
                    observed_last_before_first_output=bool(last is not None and last<c.first_output),
                    first_output_cycle=c.first_output))
            hot=[]
            for(tag,pc),cost in c.costs.most_common(30):
                hot.append(dict(tag=tag,pc=pc,cycles=cost,count=c.hits[tag,pc],instruction=ins.get(pc)))
            row=dict(target=target,total_cycles=c.processorCycles,PPU_reads=m.ppu_reads,region_cycles=dict(c.regions),
                reader_cycles=sum(v for k,v in c.regions.items()if k.startswith('Reader_')),
                literal_runs=sum(c.lits.values()),literal_bytes=sum(k*n for k,n in c.lits.items()),literal_histogram=dict(c.lits),
                match_runs=sum(c.matches.values()),match_bytes=sum(k*n for k,n in c.matches.items()),match_histogram=dict(c.matches),
                offset1_runs=sum(c.ones.values()),offset1_bytes=sum(k*n for k,n in c.ones.items()),offset1_length_histogram=dict(c.ones),
                match_offset_histogram=dict(c.offsets),output_stores=dict(c.output),first_output_by_bank=c.first_output_bank,
                output_RAM_compare_heads=[dict(tag=t,pc=pc,count=n)for(t,pc),n in c.readbacks.items()],
                observed_init_spans=init,top_instructions=hot)
            rows.append(row);print('REMAINING_MUSIC_COLD',target,row['total_cycles'],row['region_cycles'],row['offset1_runs'],row['offset1_bytes'],flush=True)
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    q=dict(passed=True,profile_only=True,source_only=True,Mesen=False,ROM_files=0,installed_parent_SHA256=installed,
        source_SHA256=H(Path(__file__).read_bytes()),rows=rows,labels=z,
        budget=dict(HOOK660=True,EXT466=True,AUX25=True,packet512=True,spare_EXT=0),
        readback_scope='Only actual CMPindirect source accesses into physical outputbanks5/6 are counted as outputRAM comparison candidates. No readbackcost is invented; inherited bootstrap paths remain outside this pertarget cold sample.',
        init_scope='Last use here means observed instruction execution only, not static/data-reader closure or a retirement/overlay/allocation grant. Setup spans include the first JSR instruction but not its continuation.',
        unchanged_sealed_sources=seal,seconds=round(time.monotonic()-started,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_remaining_cold_profile_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');(Pin.ROOT/'docs/qa/music-remaining-cold-profile-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('REMAINING_MUSIC_PROFILE_COMPLETE',q['seconds'],flush=True)


if __name__=='__main__':main()
