"""Check only the virtual addresses authorized for the 12-song player."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_tmnt_packed_1212 as C

H,M,T=C.H,C.M,C.M.T
OUT=C.ROOT/'build/tmnt-packed-1212/receipt.json'


class Guarded(M.Memory):
    def __init__(self,data,p,status=0):
        super().__init__(data,p,status)
        list.__setitem__(self,slice(0xc000,0xe000),p['view'])
        self.allowed=set(C.plan()[1])
        for name,(pc,limit) in C.SLOTS.items():
            if name!='TN_TAIL':self.allowed.update(range(pc,pc+len(p['images'][name])))

    def __getitem__(self,at):
        if isinstance(at,int)and at>=0x8000:
            assert at in self.allowed,('Undeclared score or code read',hex(at),hex(self.current_pc))
            if at>=0xc000:
                self.reads.add(at)
                return list.__getitem__(self,at)
        return super().__getitem__(at)


def readers(data,p):
    m=Guarded(data,p)
    m.low=p['tags'][0]&127
    source,actual=C.plan()
    all_flags={0x89c1,0x8d9f,0x8fb0,0x90e4,0x933f,0x936a,0x9fff,0xa000,0xa6cb,0xa99e,0xa9ff,0xaa00,
               0xbeff,0xbfff,0xc000,0xc0c0}
    assert all_flags<=source
    num=0
    for ptr in p['pointers']:
        z=M.ZP[ptr]
        for target in sorted(source):
            y=(target*207+ptr)&255
            cases=[(y,target&255)]
            if target in all_flags:
                cases.extend((i,j)for i in(0,255)for j in range(256))
            for y,flags in cases:
                address=target-y
                m[z],m[z+1]=address&255,address>>8
                c=M.fragment(m,p,p['symbols'][f'TnRead{ptr:02X}'],(0xa7,0x59,y,flags))
                value=data[target-0x8000]
                assert (c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,0x59,y,(flags&0x4d)|(value&128)|(2 if not value else 0),255),(
                    'Read projection',ptr,hex(address),y,flags,c.a,value,c.p)
                assert m[z]==address&255 and m[z+1]==address>>8
                num+=1
    return dict(cases=num,all_flags_boundaries=sorted(all_flags),unique_virtual_bytes=len(source))


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,parent_SHA256=C.PARENT)
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        p=C.program()
        data=T.original()[2]
        q.update(player_only_SHA256=H(p['packed']),APIs=p['APIs'],direct=p['fixed'],roles=p['role_plan'],
            score_bytes=sum(len(r['after'])for r in p['records']if r['role']=='Score'),
            records=[{k:v for k,v in r.items()if k not in ('before','after')}|dict(
                size=len(r['before']),prior=H(r['before']),new=H(r['after']))for r in p['records']],
            bindings={Path(v).name:H(Path(v).read_bytes())for v in (__file__,C.__file__,M.__file__,T.__file__,
                C.K.__file__,C.FULL,C.HOLES,C.DW,C.EVENTS)})
        assert C.apply(p['packed'],p['records'],True)==p['old']
        assert q['score_bytes']==7036 and len(p['fixed'])==24
        save()
        print(q['player_only_SHA256'],q['APIs'],flush=True)
        with patch.object(M,'Memory',Guarded):
            q['playback']=M.pairs(data,p,calls=4096)
            save()
            q['readers']=readers(data,p)
            print('ALL_READS',q['readers']['cases'],flush=True)
            save()
            # The old fixture samples random addresses outside the retained
            # score. Use the domain check above in place of those reads.
            q['other_local_tests']=M.finite(data,dict(p,pointers=()))
            assert q['other_local_tests']['passed'] and q['other_local_tests']['allP_boundary_reader_cases']==0
        q.update(passed=True,scope='Exact in-memory image for player and 12 OST requests only. '
                 'No host, native execution, ISR, unrelated reader or lease approval.')
    except Exception as e:
        q['failure']=repr(e)[:600]
        raise
    finally:save()


if __name__=='__main__':main()
