"""Compare actual cold acquisitions and cut the raw loop with busy NMIs."""
from pathlib import Path
from unittest.mock import patch
import json
import study_jay_raw_pages_1215 as build
import qualify_jay_output_tail_1215 as test

S,Q = test.S,test.Q
OUT=Path('build/global-lag-1214/dispatch.json')


def check():
    raw=S.T.ROM.read_bytes()
    image=build.compose(raw)
    assert build.inverse(image)==raw
    head=build.P.P.carrier(image)[:1024]
    cookie=head[0x39d:0x3ad]
    assert cookie[:4]==bytes.fromhex('aa102014')
    assert Q.header_leaf(image,(cookie,cookie))
    for side in (0,1):
        for i in range(4):
            pair=[bytearray(cookie),bytearray(cookie)]
            pair[side][i]^=1
            assert not Q.header_leaf(image,pair)
    table=build.tail.Build.Base.graph(head)
    compared=next(pc for pc,op in table.items() if 0xb881<=pc<0xb8a7 and op==bytes.fromhex('d103'))
    checked=set()
    cases=[]
    class CPU(S.CPU):
        def step(self):
            m=self.memory
            if isinstance(m,test.Bus) and m.rawtags[1]==1 and 0xb881<=self.pc<=0xb8c1:
                phase=m.ram[1][0x1836]
                if self.pc==compared:
                    offset=m.ram[1][0x1a90]
                    i=position[0]
                    row=build.ROWS[offset:offset+8]
                    assert phase==(0 if position[1]==0 else 255)
                    assert offset==position[2]
                    assert m[3]+256*m[4]+self.y==row[1]*256+i
                    assert m.rawtags[2]==row[2]
                    assert self.a==m[row[1]*256+i]
                    position[0]+=1
                    if position[0]==int.from_bytes(row[6:8],'little'):
                        position[0]=0
                        position[1]^=1
                        if not position[1]:position[2]+=8
                key=(name,self.pc,phase,self.y==0,bool(self.p&1))
                if key not in checked:
                    checked.add(key)
                    left,a=test.probe(self,False)
                    right,b=test.probe(self,True)
                    assert left==right and a==b
                    stack.append(a['minimum_SP'])
            return super().step()
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        position=[0,0,0]
        stack=[]
        a,first=S.cold(raw,name)
        with patch.object(S,'Bus',test.Bus),patch.object(S,'CPU',CPU):
            b,last=S.cold(image,name)
        assert position==[0,0,40]
        assert first['returns']==last['returns'] and a.ppu_reads==b.ppu_reads
        Q.equal(a,b,build.tail.NEW_COOKIE,cookie)
        saved=first['total_CPU']-last['total_CPU']
        assert saved>300000 and len(stack)>30
        cases.append(dict(actor=name,saved=saved,cuts=len(stack),minimum_sp=min(stack),
                          transfers=2*(4096+959),ppu_reads=b.ppu_reads))
        print(cases[-1],flush=True)
    data=json.loads(OUT.read_bytes())
    data['jay_raw_pages_1215']=dict(image=test.H(image),parent=test.H(raw),cases=cases,
        source=test.H(Path(build.__file__).read_bytes()),test=test.H(Path(__file__).read_bytes()))
    OUT.write_text(json.dumps(data))


if __name__=='__main__':
    check()
