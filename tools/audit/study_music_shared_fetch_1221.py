"""Separate delivered-token descendant: shared fast byte front end in RAM4."""
from pathlib import Path
from hashlib import sha256
import argparse,json,time
import profile_music_token_loader_1221 as Profile

Token,Pin=Profile.Token,Profile.Pin
H=lambda b:sha256(b).hexdigest()


def program(normalized):
    p=Token.program(normalized);before=p['after'];text=p['source'];replace=Token.Reader.L.replace
    setup=''' lda #<Fetch
 sta ReadSite0+1
 sta ReadSite1+1
 sta ReadSite2+1
 sta ReadSite3+1
 lda #>Fetch
 sta ReadSite0+2
 sta ReadSite1+2
 sta ReadSite2+2
 sta ReadSite3+2
'''
    text=replace(text,setup,''' lda #<Refill
 sta RefillCall+1
 lda #>Refill
 sta RefillCall+2
''')
    text=replace(text,'CheckHigh:\n lda $da27\n beq Refill\n dec $da27\n jmp ReadByte\n',
        '''CheckHigh:
 lda $da27
 bne BorrowHigh
RefillCall:
 jsr $d9e1
 rts
BorrowHigh:
 dec $da27
 jmp ReadByte
''')
    for i in range(4):text=replace(text,f'ReadSite{i}:\n jsr $d9e1\n',f'ReadSite{i}:\n jsr Fetch\n')
    text=replace(text,'Match:\n pha\n','Match:\n tax\n')
    text=replace(text,' sta $03\n pla\n lsr a\n',' sta $03\n txa\n lsr a\n')
    after=Token.Reader.L.W.Routes.S.M.assemble(text,{'HOOK':(0xa2ec,660),'EXT':(0xda2c,466),'AUX':(0xd767,25)})
    used={k:len(v)for k,v in after['images'].items()};assert used=={'HOOK':660,'EXT':452,'AUX':24},used
    assert before['images']['HOOK']==after['images']['HOOK']and before['images']['AUX']==after['images']['AUX']
    after['images']['EXT']=after['images']['EXT'].ljust(466,b'\0')
    old=(before['images']['EXT']+before['images']['AUX'].ljust(25,b'\0')[::-1]).ljust(512,b'\0')
    new=(after['images']['EXT']+after['images']['AUX'].ljust(25,b'\0')[::-1]).ljust(512,b'\0')
    return dict(before=before,after=after,source=text,used=used,source_record=(Token.Reader.L.W.EXT,old,new))


def run(raw,obj,target,warm,new):
    P=Token.Reader.L.Profile;R,T=P.R,P.T;z=obj['symbols']
    class CPU(R.CPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
    m=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4;m[0x5113]=0
    m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0;m.ram[4][0x1ff0]=m[z['Tags']+target]if warm else 0
    m[0],m[1],m[2],m[3]=0x37,0x49,0x63,0x85
    c=CPU(memory=m,pc=z['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7;c.stPushWord(0x5aff)
    minimum=c.sp
    for _ in range(4000000):
        if(c.pc,c.sp)==(0x5b00,0xd7):break
        minimum=min(minimum,c.sp);assert m[c.pc],('BRK',target,warm,new,c.pc);c.step()
    else:raise AssertionError(('Load bound',target,warm,new,c.pc))
    logical=None
    if not warm and target:
        data=bytes(m.ram[4][0x1a2c:0x1bfe]);expected=obj['images']['EXT'];mutable=set(range(z['Lower']-0xda2c,z['Lower']-0xda2c+24))
        mutable.add(z['Index']+1-0xda2c)
        if new:mutable.update((z['RefillCall']+1-0xda2c,z['RefillCall']+2-0xda2c))
        else:
            for i in range(4):mutable.update((z[f'ReadSite{i}']+1-0xda2c,z[f'ReadSite{i}']+2-0xda2c))
        assert all(a==b or i in mutable for i,(a,b)in enumerate(zip(data,expected))),'Unexpected mounted-code mutation'
        readers=[int.from_bytes(data[z[f'ReadSite{i}']+1-0xda2c:z[f'ReadSite{i}']+3-0xda2c],'little')for i in range(4)]
        if new:
            assert readers==[z['Fetch']]*4
            callback=m[z['RefillCall']+1]|m[z['RefillCall']+2]<<8
            assert callback in(0xd9e1,z['Refill'])
            readers=['Fetch'if callback==z['Refill']else'Native']*4
        else:readers=['Fetch'if r==z['Fetch']else'Native'if r==0xd9e1 else hex(r)for r in readers]
        logical=dict(index=m[z['Index']+1],lower=bytes(m[a]for a in range(z['Lower'],z['Lower']+24)).hex(),
            meta=bytes(m[a]for a in range(z['Meta'],z['Meta']+24)).hex(),readers=readers)
    hashes=[]
    for bank,data in enumerate(m.ram):
        data=bytearray(data)
        if bank==4 and not warm and target:data[0x1a2c:0x1bfe]=bytes(466);data[0x1767:0x1780]=bytes(25)
        hashes.append(H(data))
    state=dict(regs=[c.a,c.x,c.y,c.p,c.sp],RAM=hashes,logical=logical,
        native=H(T.peek(m,0,0x17b)+T.peek(m,0x1d8,0x8000)),maps=list(m.rawtags),lowbank=m.low_bank,
        PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer],CHR=list(m.chr_latches),
        IO=[list(w)for w in m.writes if 0x2000<=w[0]<0x6000],PPU_reads=m.ppu_reads)
    return state,dict(cycles=c.processorCycles,minimum_SP=minimum)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();start=time.monotonic()
    raw,_,installed=Profile.current();normalized,_=Pin.read();p=program(normalized);at,old,new=p['source_record']
    assert raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:];assert image[:at]==raw[:at]and image[at+512:]==raw[at+512:]
    rows=[];P=Token.Reader.L.Profile
    with P.T.context():
        for target in range(16):
            for warm in(False,True):
                left,before=run(raw,p['before'],target,warm,False);right,after=run(image,p['after'],target,warm,True)
                differences=[k for k in left if left[k]!=right[k]];assert not differences,('Public loader mismatch',target,warm,differences)
                row=dict(target=target,warm=warm,before=before,after=after,saved_cycles=before['cycles']-after['cycles']);rows.append(row)
                print('SHARED_FETCH_POSITIVE',target,warm,row['saved_cycles'],flush=True)
    q=dict(passed=True,positive_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),installed_parent_SHA256=installed,parent_SHA256=H(raw),candidate_SHA256=H(image),
        used=p['used'],runtime_EXT_padded=466,source_packet512=True,HOOK660_and_AUX25_literal=True,rows=rows,
        exact='All32LoadIfNeeded cold/warm paths: publicAXYP/SP/liveSMC+stack/ZP/all8RAM/maps/PPU/CHR/orderedIO/source readcount exact. Each mountedEXT byte verified before projecting onlyownedEXT/AUX; logicalIndex/Lower/Meta and semantic reader mode exact.',
        mutation='Four ReadSites remain literalJSRFetch. Only Index, Lower and newRefillCall operand may mutate. Legacy callbackoriginalD9E1; extended callbackexistingRefill. Counter fast path remainsRAM4, no reader movedintoROM.',
        pending='Positive only. Shared reader/raw flags/high-tokenX/stack+coldcallback lifetime, actual typed callers, header/failure scope/ISR/public mode transitions/native remain pending. All original bootstrap/copy/readbacks/publication retained.',
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),seconds=round(time.monotonic()-start,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_shared_fetch_positive_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/music-shared-fetch-positive-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('SHARED_FETCH_COMPLETE',q['candidate_SHA256'],q['seconds'],flush=True)


if __name__=='__main__':main()
