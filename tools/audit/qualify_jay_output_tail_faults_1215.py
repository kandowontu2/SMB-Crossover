"""Actual two-flavor output/readback rejection and clean typed-scene retry."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import qualify_jay_output_tail_1215 as G

C,Q,S,T,N=G.C,G.Q,G.S,G.T,G.N

class Bus(Q.Bus):
    tail_candidate=False;qual_fault=None;qual_consumed=False
    def __getitem__(self,at):
        value=super().__getitem__(at);fault=self.qual_fault
        if fault and not self.qual_consumed:
            point=getattr(self,'qual_point',None)
            compare=self.ram[1][0x1836 if self.tail_candidate else 0x1ace]
            if fault=='source-dictionary-compare':
                match=at==0x2007 and point==(1,0xba0c)and compare==1 and self.qual_x==0 and self.qual_caller==0xb913
            elif fault[0]=='output':
                bank,offset,phase=fault[1:]
                match=isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==bank and at&8191==offset and point==(1,0xba68 if self.tail_candidate else 0xba6a)and compare==phase
            elif fault[0]=='header':
                match=at==0xdfe0+fault[1]and self.rawtags[2]==1 and point==(1,0xb9d2)
            else:raise AssertionError(fault)
            if match:self.qual_consumed=True;return value^1
        return value

class CPU(S.CPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            m.qual_point=T.point(self);m.qual_x=self.x
            if self.pc==0xba0c and m.rawtags[1]==1:
                m.qual_caller=(m[0x100+((self.sp+1)&255)]|m[0x100+((self.sp+2)&255)]<<8)+1
        return super().step()

def foreign_then_retire(m):
    N.put(m,SelectedCharacter=38);Q.fields(m);c=Q.call(m,0xae00);assert c.p&1
    Q.call(m,0xae0a);assert m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
    N.put(m,SelectedCharacter=16);Q.fields(m)

def run(raw,image,output):
    old=C.P.NEW_COOKIE;new=C.NEW_COOKIE
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=G.H(raw),candidate_SHA256=G.H(image),
        source_SHA256=G.H(Path(__file__).read_bytes()),composer_source_SHA256=G.H(Path(C.__file__).read_bytes()),rows=[])
    outer['Jay_output_tail_faults_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    with patch.object(S,'Bus',Bus),patch.object(S,'CPU',CPU):
        for name in('JAY MCCRAY','STEVE HERMANN'):
            seeds=[]
            for candidate,data in enumerate((raw,image)):
                m,_=S.cold(data,name);m.tail_candidate=bool(candidate);seeds.append(m)
            with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',S.Profile.normal_nmi):
                for m in seeds:foreign_then_retire(m)
                for fault in('write-protection',('output',2,0x100,0),('output',2,0x100,1),('output',3,0xb00,1),
                    ('header',15),('header',0),'source-dictionary-compare'):
                    pair=[N.fork(m)for m in seeds];failed=[];retried=[]
                    for m in pair:
                        before_returns=len(m.jay_returns)
                        if fault=='write-protection':m.protection=[0,0]
                        else:m.qual_fault=fault;m.qual_consumed=False
                        c=Q.call(m,0xa696)
                        assert m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0,('Unpublished pair',name,fault)
                        assert not Q.header_leaf(image,tuple(bytes(m.ram[k][0x1fe0:0x1ff0])for k in(2,3)))
                        if fault!='write-protection':
                            assert m.qual_consumed,('Reached readback/source fault',name,fault)
                            assert len(m.jay_returns)==before_returns+1 and not m.jay_returns[-1]['AXYP_SP'][3]&1
                        failed.append(dict(AXYP_SP=T.regs(c),kernel_entered=len(m.jay_returns)>before_returns,
                            full_pair_unpublished=True,fault_consumed=fault=='write-protection'or m.qual_consumed))
                        m.qual_fault=None;m.protection=[2,1];Q.fields(m);c=Q.call(m,0xa696)
                        assert all(bytes(m.ram[k][0x1fe0:0x1ff0])in(old,new)for k in(1,2,3))
                        retried.append(T.regs(c))
                    assert failed[0]['AXYP_SP']==failed[1]['AXYP_SP'],('Public typed failure ABI',name,fault,failed)
                    assert retried[0]==retried[1]
                    Q.equal(*pair,old,new)
                    q['rows'].append(dict(name=name,fault=fault,parent=failed[0],candidate=failed[1],
                        clean_retry_native_actor_music_maps_PPU_exact=True))
                    save();print('JAY_TAIL_FAULT',name,fault,'passed',flush=True)
    q.update(passed=True,scope='Both real Jay/Steve menu/Select/Start flavors, genuine Prince acquisition and recognizedA7 retirement, then typedA696 cold scene calls. Original secondary1024-byte mount unchanged. PublicA696 saved flags, innerB9E0 C0 and unpublished pair retained; clean retries exact modulo retired arena and own cookie. No malformed-stream/unmaskedIRQ claim.')
    save()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=C.P.Codec.ROM.read_bytes();run(raw,C.compose(raw),a.output)

if __name__=='__main__':main()
