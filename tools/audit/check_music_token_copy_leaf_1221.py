"""In-memory parity/overlap checks for the qualified token/copy descendant."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from verify_native_relocation import NesMPU
import compose_music_token_copy_1221 as C
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw,_=Pin.read();q=C.program(raw);frozen=H(Path(C.__file__).read_bytes());cases=0;match_savings=set()
    def run(obj,new,kind,length,low,distance,status):
        m=[0]*65536;m[0xda2c:0xda2c+len(obj['images']['EXT'])]=obj['images']['EXT']
        for at in range(0x6000,0x8000):m[at]=(at*37+(at>>8)*11)&255
        dest=(0x6000 if kind=='literal'else 0x7000)+low;source=dest-distance
        m[0],m[1]=dest&255,dest>>8;m[2],m[3]=source&255,source>>8
        if kind=='literal':
            pc=obj['symbols']['Lit'];m[0x4000:0x4003]=bytes.fromhex('a9a560')
            m[obj['symbols']['ReadSite1']+1]=0;m[obj['symbols']['ReadSite1']+2]=0x40
        else:pc=obj['symbols']['Copy']
        c=NesMPU(memory=m,pc=pc);c.a=0x85;c.x=(length-1 if new and kind=='literal'else length)&255;c.y=0;c.p=status;c.sp=0xd7
        for _ in range(4096):
            if c.pc==obj['symbols']['Advance']:break
            c.step()
        else:raise AssertionError(('Loop bound',kind,length,new))
        if kind=='literal':
            assert c.x==(255 if new else 0)
            for _ in range(30):
                if c.pc==obj['symbols']['Next']:break
                c.step()
            else:raise AssertionError('Literal join bound')
        regs=[c.a,c.y,c.p,c.sp]if kind=='literal'else[c.a,c.x,c.y,c.p,c.sp]
        return dict(regs=regs,memory=H(bytes(m[0x6000:0x8000])),pointer=m[:4],cycles=c.processorCycles)
    for kind in('literal','match'):
        for length in range(1,129 if kind=='literal'else 257):
            for low in(0,127,248)if kind=='literal'else(0,248):
                for distance in(1,)if kind=='literal'else(1,3,255,4096):
                    for status in(0x30,0x31,0x74,0xfd):
                        pair=[run(obj,new,kind,length,low,distance,status)for new,obj in enumerate((q['before'],q['after']))]
                        assert {k:v for k,v in pair[0].items()if k!='cycles'}=={k:v for k,v in pair[1].items()if k!='cycles'},(kind,length,low,distance,status)
                        cases+=1
                        if kind=='match':match_savings.add(pair[0]['cycles']-pair[1]['cycles'])
        print('TOKEN_COPY_LEAF',kind,cases,flush=True)
    assert frozen==H(Path(C.__file__).read_bytes())
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,implementation=False,cases=cases,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_component_SHA256=frozen,literal_lengths=[1,128],match_lengths=[1,256],
        overlap_distances=[1,3,255,4096],pointer_low_offsets=[0,127,248],statuses=[48,49,116,253],
        match_cycle_saving_range=[min(match_savings),max(match_savings)],
        exact_memory_pointer_join_flags=True,
        literal_private_X='X0 versusFF is checked explicitly, then omitted only at the private Next join under the component caller-lifetime proof. Full32 LoadIfNeeded comparisons preserve allpublicX.',
        scope='Flat in-memory leaf fixture, not native; literal reader is a trusted three-byte test callback. Existing real decoder/reader/fullcall qualification is separate.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_token_copy_leaf_1221']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (C.Reader.L.Profile.C.ROOT/'docs/qa/music-token-copy-leaf-1221.json').write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__=='__main__':main()
