"""Read-only CF Gamma-first-bit layout/count/field-lifetime study.

Assemble a private candidate prefix in memory and parse the exact unchanged
streams in Python. No whole6502 worker, ROM mutation, storage grant or native
claim. The current9e7/CF480 and parked short-length sources stay frozen.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,re
import compose_cf_cold_source_fast_1215 as Parent
import compose_cf_resident_mount_1214 as Mount

Frozen=Parent.Frozen
Stream=Frozen.Stream
H=lambda b:sha256(b).hexdigest()
AT=Parent.AT
DIRECTORY,MODE,BANK,PAGE=0xa1f4,0xa1fd,0xa1fe,0xa1ff
PAYLOAD_SHA='4d921f1afd553269998316af2c55d01d8752fced17e08c90ac1011f5494a2c32'


def source():
    text=Frozen.sources()[1]
    changes=(
        (' lda $7da1\n sta SavedC\n',''),
        (' lda SavedC\n',' lda #206\n'),
        (' sta Result\n',''),
        (' lda #1\nDone:\n','Done:\n'),
        (' lda Result\n lsr\n rts\n',' lda BankIndex\n cmp #3\n lda #0\n rts\n'),
        (' lda BankIndex\n clc\n adc #1\n',' ldy BankIndex\n iny\n tya\n'),
        (' ldx #192\n cmp #2\n bne Destination\n ldx #197\n',' ldx #192\n lsr\n bcs Destination\n ldx #197\n'),
        (' lda BankIndex\n asl\n clc\n adc BankIndex\n',' lda BankIndex\n asl\n adc BankIndex\n'),
        (' stx Init+4\n',' stx $84\n'),
        (' sta Init+5\n',' sta $85\n'),
        (' sta Init+6\n',' sta $86\n'),
        (' lda Init+6\n',' lda $86\n'),
        (' lda Init+5\n',' lda $85\n'),
        (' ldx #6\nCopyInit:\n lda Init,x\n sta $80,x\n dex\n bpl CopyInit\n dex\n',' lda #0\n sta $80\n sta $81\n sta $83\n lda #128\n sta $82\n ldx #254\n'),
    )
    for before,after in changes:
        expected=2 if before==' sta Result\n'else 1
        assert text.count(before)==expected,(before,text.count(before),expected)
        text=text.replace(before,after)
    assert not any(name in text for name in('Result','SavedC','Init'))
    assert text.count(' jsr GetElias\n')==3
    for i in range(3):
        text=text.replace(' jsr GetElias\n',f''' asl $82
 beq GammaRefill{i}
 tya
 bcc GammaReady{i}
 jsr EliasLoop
 bcc GammaReady{i}
GammaRefill{i}:
 jsr EliasRefill
GammaReady{i}:
''',1)
    before='GetElias:\n asl $82\n bne EliasSkip\n lda $2007\n'
    assert text.count(before)==1
    text=text.replace(before,before.replace(' lda $2007\n','EliasRefill:\n lda $2007\n'))
    start=text.index('Success:\n');end=text.index('StreamWrap:\n',start)
    block=text[start:end];text=text[:start]+text[end:]
    assert text.count('EliasLoop:\n')==1
    text=text.replace('EliasLoop:\n',block+'EliasLoop:\n')
    return text


def layout(raw):
    old=Parent.program()[0][1]
    assert raw[AT:AT+512]==old and H(raw[AT+512:AT+24576])==Parent.TAIL_SHA
    assert all(raw[p:p+16]==Parent.COOKIE for p in Parent.COOKIE_SITES)
    symbols=dict(Directory=DIRECTORY,Mode=MODE,BankIndex=BANK,Page=PAGE)
    text=re.sub(r'\bDirectory\+(\d+)',lambda m:'$%04x'%(DIRECTORY+int(m[1])),source())
    code,labels=Stream.Z.Base.Asm.assemble(text,0xa000,symbols)
    assert len(code)==499 and len(code)<=DIRECTORY-0xa000,(len(code),DIRECTORY-0xa000)
    prefix=bytearray(b'\xff'*512);prefix[:len(code)]=code
    prefix[DIRECTORY-0xa000:DIRECTORY-0xa000+9]=old[480:489]
    return bytes(prefix),dict(code_bytes=len(code),footer_bytes=12,unused_code_padding=1,
        footer_CPU=[DIRECTORY,0xa200],fields=dict(Directory=[DIRECTORY,DIRECTORY+9],Mode=MODE,BankIndex=BANK,Page=PAGE),
        removed_fields=['Init7','SavedC','Result'],labels=labels,
        prefix_SHA256=H(prefix),source_bytes=sum(len(v)for v in(code,old[480:489])))


def parse(packed,size):
    cursor=0;flags=128;offset=0;out=bytearray();counts=Counter();loops=Counter();reads=Counter()
    def byte(kind):
        nonlocal cursor
        assert cursor<len(packed),(kind,cursor,len(packed))
        v=packed[cursor];cursor+=1;reads[kind]+=1;return v
    def shift():
        nonlocal flags
        carry=flags>>7;flags=(flags<<1)&255;return carry
    def gamma(kind,skip=None):
        nonlocal flags
        y=1;first=True
        if skip is not None:
            carry=skip
            if not carry:counts[kind,'skip0']+=1;return y
            counts[kind,'skip1']+=1
            y=(y*2+shift())&255;loops[kind]+=1
        while True:
            carry=shift();refill=flags==0
            if refill:
                value=byte('bit');flags=((value<<1)&255)|carry;carry=value>>7
            if first and skip is None:
                counts[kind,'refill'if refill else('nonwrap1'if not carry else'long')]+=1
                first=False
            if not carry:return y
            y=(y*2+shift())&255;loops[kind]+=1
    def put_copy(count):
        n=count or 256;distance=offset+1
        assert 0<distance<=len(out)and len(out)+n<=size,(len(out),distance,n,size)
        for _ in range(n):out.append(out[-distance])
    state='literal'
    for _ in range(20000):
        if state=='literal':
            n=gamma('literal')or 256
            assert len(out)+n<=size
            for _ in range(n):out.append(byte('literal'))
            state='offset'if shift()else'reuse'
        elif state=='reuse':
            put_copy(gamma('reuse'));state='offset'if shift()else'literal'
        else:
            high=gamma('offset')
            if high==0:break
            a=high-1;low=byte('offset');offset=((a>>1)<<8)|((a&1)<<7)|(low>>1)
            length=(gamma('skip',low&1)+1)&255
            put_copy(length);state='offset'if shift()else'literal'
    else:raise AssertionError('Bounded immutable-stream Python parse')
    assert len(out)==size and cursor==len(packed),(len(out),size,cursor,len(packed))
    return bytes(out),counts,loops,reads


def counts(raw):
    archive=raw[AT:AT+15360];directory=archive[480:489]
    starts=[(directory[i]-167)*1024+(directory[i+1]|directory[i+2]<<8)-0xc00 for i in(0,3,6)]
    assert starts==[512,5949,9979]
    lengths=[5437,4030,4996];outputs=[];total=Counter();allloops=Counter();allreads=Counter()
    for start,length,size in zip(starts,lengths,(8192,6912,8192)):
        output,c,l,r=parse(archive[start:start+length],size);outputs.append(output);total.update(c);allloops.update(l);allreads.update(r)
    payload=outputs[0]+b'\xff'*1280+outputs[1]+outputs[2]
    assert len(payload)==24576 and H(payload)==PAYLOAD_SHA
    # All three streams are independently run write then compare.
    total=Counter({k:2*v for k,v in total.items()});allloops=Counter({k:2*v for k,v in allloops.items()});allreads=Counter({k:2*v for k,v in allreads.items()})
    assert sum(total.values())==23386 and sum(allloops.values())==16374 and allreads['bit']==8414
    fast=sum(v for(k,case),v in total.items()if k!='skip'and case=='nonwrap1')
    calls=sum(v for(k,case),v in total.items()if k!='skip')
    assert calls==17268
    return dict(passed=True,Python_decoded_payload_SHA256=H(payload),raw_stream_bytes=lengths,
        Gamma_classes=[dict(caller=k,case=case,calls=v)for(k,case),v in sorted(total.items())],
        data_bit_loops=dict(allloops),source_byte_classes=dict(allreads),
        GetElias_calls=calls,EliasSkip_calls=sum(v for(k,_),v in total.items()if k=='skip'),
        eligible_nonrefill_gamma1=fast,slow_or_long_cases=calls-fast,
        expected_inline_first_control_gain_before_setup_and_layout_cycles=12*fast-(calls-fast),
        expected_gain_formula='12cycles saved on eligible nonrefillGamma1; other first-control paths cost1cycle. Setup savings and branch-page effects still require actualworker. Existing~67k bit shifts are already inline and are not counted as a new saving.')


def readers(raw):
    edits,meta=Mount.program()
    rebuilt=bytearray(raw[Mount.off(Mount.CORE):Mount.off(Mount.CORE_END)])
    for(pc,data),original in zip(edits,(Mount.OLD_FIRST,Mount.OLD_MAP)):
        assert raw[Mount.off(pc):Mount.off(pc)+len(data)]==data
        rebuilt[pc-Mount.CORE:pc-Mount.CORE+len(original)]=original
    assert H(rebuilt)==Mount.CORE_SHA256
    outer=raw[16+115*8192+0x1f38:16+115*8192+0x1fcb]
    needle=bytes.fromhex('a9ce8da17d8d16512068ce');assert outer.count(needle)==1
    native=json.loads((Path(__file__).resolve().parents[2]/'build/ff-main-hot-lag-1214/receipt.json').read_bytes())['CF_cold_source_fast_ISR_1215']
    assert native['passed']and native['candidate_SHA256']==H(raw)
    return dict(passed=True,normal_cold_lifetime_only=True,current_C78_core_SHA256=H(raw[Mount.off(Mount.CORE):Mount.off(Mount.CORE_END)]),
        exact_resident_source_reconstruction_SHA256=H(rebuilt),resident_source_SHA256=H(Path(Mount.__file__).read_bytes()),
        outer115_BF38_fixed_C78_before_CE68=needle.hex(),
        kernel_entry='Only the currentresident JSR A000 after2x256Bcopy; C is fixedphysical78/CE and both physical2/3 magicbytes have been cleared beforecopy. No externalperfield footer reads; caller consumes onlyreturnC.',
        success='Resident restores/verifies all1280FF before originalfull16Bheaderpublish, so all old/new footer representations are retired before any authenticatedactorcallback.',
        failure='Headerinvalid remains; currentadmission rejects privatecache execution. Nextcoldentry overwritesall512 then initializes BankIndex0, Mode andPage beforetheir firstreads.',
        interrupts='Current music-active four-owner busyNMI proof excludes all1280Bprefix reads/writes through A/C/low aliases and80..89; IRQ masked. No concurrentMaincallback while synchronouscoldcall is active.',
        current_ISR_receipt=dict(namespace='CF_cold_source_fast_ISR_1215',source_SHA256=native['source_SHA256']),
        DMA='Retained CF DMC kit is relocated to E110:F940..<FC41, excluding RAM2 C000..<C500; this is the existingCFmusic source contract, not a new arbitraryDMCaddress proof.',
        field_dominance='Mode setbeforeeveryRun; Page assignedfromimmutable3-rowdirectory beforewrap; BankIndex initialized0 then Run indices0,0,1,1,2,2. ResultC derivesIndex==3, failureindices0..2. SavedC replacedby boundCE. Native80/81/83zero,82=128,84destination and85/86source reset directly beforeLiteral.',
        grant=False,scope='Reader/lifetime/layout feasibility, not productionqualification. NMIproof is retained currentbehavior; any implementation must qualify newtemporaryZP storeordering and all newheads/liveframes before delivery.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Frozen.Batch.T.ROM.read_bytes();prefix,fit=layout(raw)
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,whole6502_worker=False,source_qualified=False,allocation_granted=False,
        current_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),layout=fit)
    q['counts']=counts(raw);q['reader_closure']=readers(raw);q['passed']=True
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_cold_gamma_layout_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_GAMMA_LAYOUT '+json.dumps(dict(passed=True,code=fit['code_bytes'],footer=fit['footer_bytes'],spare=fit['unused_code_padding'],
        eligible=q['counts']['eligible_nonrefill_gamma1'],calls=q['counts']['GetElias_calls'],expected_cycle_gain=q['counts']['expected_inline_first_control_gain_before_setup_and_layout_cycles']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
