"""Private same1KiB counter-tail experiment over the positive Y0 worker.

PutByte tail-enters the common counter with C0; raw copy calls it with its
existing equal-compare C1. Seven initialized cold scalars move into dead
bootstrap padding/the discarded PutByte branch. No additional state/span.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_output_loop_1215 as Base

P,B,S=Base.P,Base.B,Base.S
H=lambda b:sha256(b).hexdigest()
FIELDS={0xbacc:0xba8f,0xbacd:0xba90,0xbace:0xb836,0xbacf:0xb837,0xbad0:0xb838,0xbad1:0xb839,0xbad2:0xb83a}
COUNTER='''
lda $05
bne Low
dec $06
Low:
dec $05
bne Ready
lda $06
Ready:
bcs Return
bne Return
jmp $ba91
Return:
rts
'''

def prototype(raw):
    before,base=Base.prototype(raw);data=bytearray(P.P.carrier(before));head=bytes(data[:1024]);heads=Base.graph(head)
    assert head[0x28c:0x291]==bytes.fromhex('20bfbad02b')
    assert head[0x2bd:0x2bf]==b'\xea\xea'and head[0x36:0x3b]==b'\xea'*5
    references=[]
    for pc,op in heads.items():
        if len(op)!=3:continue
        address=int.from_bytes(op[1:],'little')
        if address in FIELDS:
            data[pc-0xb800+1:pc-0xb800+3]=FIELDS[address].to_bytes(2,'little');references.append((pc,address,FIELDS[address]))
    for old,new in FIELDS.items():data[new-0xb800]=head[old-0xb800]
    data[0x28c:0x28f]=bytes.fromhex('4cbeba')
    data[0x2be]=0x18
    code,labels=B.Assemble.assemble(COUNTER,0xbabf)
    assert len(code)==20;data[0x2bf:0x2d3]=code
    updated=Base.graph(bytes(data[:1024]))
    assert not {0xba8f,0xba90,0xb836,0xb837,0xb838,0xb839,0xb83a}&set(updated)
    assert all(int.from_bytes(op[1:],'little')not in FIELDS for op in updated.values()if len(op)==3)
    assert data[0xa2:0xa7]==bytes.fromhex('20bfbad0e2'),'Raw count caller and its equal-compare C1 retained'
    data[0x39d:0x3ad]=P.NEW_COOKIE
    cookie=bytes.fromhex('aa102013')+sha256(b'Jay same1KiB output count tail1215\0'+P.NEW_COOKIE+bytes(data[:9787])).digest()[:12]
    data[0x39d:0x3ad]=cookie
    return P.mount(raw,data,cookie),dict(cookie=cookie,field_relocation=FIELDS,relocated_operands=references,
        counter_half_open=[0xbabf,0xbad3],put_tail=[0xba8c,0xbabe],decoded=base['decoded'],encoded=base['encoded'])

def whole(output,names):
    raw=P.Codec.ROM.read_bytes();image,info=prototype(raw)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(passed=False,prototype=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        Y0_source_SHA256=H(Path(Base.__file__).read_bytes()),counter_source_SHA256=H(Path(Base.Count.__file__).read_bytes()),
        cookie=info['cookie'].hex(),packet_used=9787,capacity=10048,spare=261,no_new_allocations=True,
        lifetime={k:v for k,v in info.items()if k not in('cookie','encoded','decoded')},rows=[])
    outer['Jay_output_tail_whole_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in names or('JAY MCCRAY','STEVE HERMANN'):
        a,old=S.cold(raw,name);b,new=S.cold(image,name)
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie'];b.ram[bank][0x1fe0:0x1ff0]=P.NEW_COOKIE
        assert bytes(b.ram[1][0x1b9d:0x1bad])==info['cookie'];b.ram[1][0x1b9d:0x1bad]=P.NEW_COOKIE
        diff=[(k,i)for k in range(8)for i,(x,y)in enumerate(zip(a.ram[k],b.ram[k]))if x!=y]
        assert all(k==1 and 0x1800<=i<0x1c00 for k,i in diff),diff[:40]
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,native[:32]
        assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert a.ppu_reads==b.ppu_reads and a.ppu_log==b.ppu_log
        assert old['returns'][0]['AXYP_SP']==new['returns'][0]['AXYP_SP']
        assert not a.jay_after_private and not b.jay_after_private
        row=dict(name=name,passed=True,parent=old,candidate=new,cycles_saved=old['total_CPU']-new['total_CPU'],
            initialized_native_8WRAM_actor_music_orderedPPU_CHR_maps_public_AXYP_SP_exact_except_retired_kernel_and_cookies=True,
            candidate_pass_compare_observer='Prior observer reads oldBACE, now retired code; actual new mode is relocated toB836. This observation field is not a public ABI assertion.')
        assert row['cycles_saved']>0;q['rows'].append(row);save()
        print('JAY_OUTPUT_TAIL',name,old['total_CPU'],new['total_CPU'],row['cycles_saved'],flush=True)
    q['passed']=True;save()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('names',nargs='*');a=ap.parse_args();whole(a.output,a.names)

if __name__=='__main__':main()
