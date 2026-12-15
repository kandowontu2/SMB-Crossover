"""Private same13B Jay output-counter experiment on the installed successor.

No frozen recipe edits, new execution span, decoder format, pages or RAM.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_jay_steve_byte_group_1215 as Parent
from py65.devices.mpu6502 import MPU

B,S=Parent.Build,Parent.Build.Current
H=lambda b:sha256(b).hexdigest()
OLD=bytes.fromhex('a505d002c606c605a505050660')
SOURCE='''
lda $05
bne Low
dec $06
Low:
dec $05
bne Done
lda $06
Done:
rts
'''

def program():
    code,labels=B.Assemble.assemble(SOURCE,0xbabf)
    assert len(code)==len(OLD)==13
    return code

def prototype(raw):
    info=Parent.inspect(raw);assert info['byte_group']
    data=Parent.P.carrier(raw);assert data[0x2bf:0x2cc]==OLD
    assert data[0xa2:0xa7]==bytes.fromhex('20bfbad0e2')
    assert data[0x28e:0x293]==bytes.fromhex('20bfbad02b')
    after=bytearray(data);after[0x2bf:0x2cc]=program()
    normalized=bytes(after[:9787])
    cookie=bytes.fromhex('aa102011')+sha256(b'Jay same13B output counter1215\0'+Parent.NEW_COOKIE+normalized).digest()[:12]
    after[0x39d:0x3ad]=cookie
    return Parent.mount(raw,after,cookie),dict(cookie=cookie,header=bytes(after[:1024]),decoded=info['decoded'],
        encoded=info['encoded'],used=9787,spare=261,source_counter=SOURCE)

def leaf():
    code=program();cpus=[]
    for body in(OLD,code):
        memory=[0]*65536;memory[0x8000:0x8000+13]=body;cpus.append(MPU(memory=memory))
    savings=[]
    for remaining in range(65536):
        results=[]
        for c in cpus:
            c.memory[5],c.memory[6]=remaining&255,remaining>>8
            c.pc,c.a,c.x,c.y,c.p,c.sp,c.processorCycles=0x8000,83,7,91,0x61,224,0
            c.stPushWord(0x8fff)
            for _ in range(16):
                if c.pc==0x9000:break
                c.step()
            else:raise AssertionError('Private counter leaf bound')
            results.append((c.memory[5]|c.memory[6]<<8,bool(c.p&2),c.p&0x4d,c.x,c.y,c.sp,c.processorCycles))
        assert results[0][:-1]==results[1][:-1],remaining
        assert results[0][0]==(remaining-1)&65535 and results[0][1]==(remaining==1)
        savings.append(results[0][-1]-results[1][-1])
    return dict(passed=True,cases=65536,source_bytes=13,new_bytes=13,saving_range=[min(savings),max(savings)],
        exact='Full16-bit decrement/underflow, zero predicate, C/V/D/I and X/Y/SP. A/N are private: both actual callers consume onlyZ then overwriteA or return to a parser that overwritesA; terminal public kernel return remains tested separately.')

def whole(output,names):
    raw=Parent.Codec.ROM.read_bytes();image,info=prototype(raw)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,prototype=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),parent_composer_SHA256=H(Path(Parent.__file__).read_bytes()),
        cookie=info['cookie'].hex(),packet_used=9787,capacity=10048,spare=261,changed_kernel_span=[0xbabf,0xbacc],
        no_new_allocations=True,leaf=leaf(),rows=[])
    outer['Jay_output_counter_whole_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in names or('JAY MCCRAY','STEVE HERMANN'):
        a,old=S.cold(raw,name);b,new=S.cold(image,name)
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
            b.ram[bank][0x1fe0:0x1ff0]=Parent.NEW_COOKIE
        assert bytes(b.ram[1][0x1b9d:0x1bad])==info['cookie']
        b.ram[1][0x1b9d:0x1bad]=Parent.NEW_COOKIE
        diff=[(bank,i)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
        assert all(bank==1 and 0x1abf<=i<0x1acc for bank,i in diff),('Unexpected actor/music state',diff[:40])
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,('Persistent native state',native[:32])
        assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert old['returns'][0]['AXYP_SP']==new['returns'][0]['AXYP_SP']
        assert a.ppu_reads==b.ppu_reads and a.ppu_log==b.ppu_log
        assert not a.jay_after_private and not b.jay_after_private
        row=dict(name=name,passed=True,parent=old,candidate=new,cycles_saved=old['total_CPU']-new['total_CPU'],
            initialized_native_8WRAM_actor_music_PPU_CHR_maps_public_AXYP_SP_exact_except_counter_code_and_cookies=True)
        assert row['cycles_saved']>0
        q['rows'].append(row);save();print('JAY_OUTPUT_COUNTER',name,old['total_CPU'],new['total_CPU'],row['cycles_saved'],flush=True)
    q['passed']=True;save()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('names',nargs='*');a=ap.parse_args()
    whole(a.output,a.names)

if __name__=='__main__':main()
