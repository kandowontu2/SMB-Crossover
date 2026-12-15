"""Current typed shared cold failures, full retry and genuine owner reload.

Uses the real A696 wrapper (including its authored A6AA descriptor frame).
Its public PHP/PLP restores entry carry, so failures are judged at the actual
common-cold return and unpublished headers, not by a fabricated public C ABI.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_jay_steve_cold_bit_reader_1215 as Change
import qualify_jay_steve_cold_bit_reader_1215 as Full
import compose_shared_pair_header_1214 as Pair

Study,T,N,W=Full.Study,Full.T,Full.N,Full.W


class Bus(Study.Bus):
    fault=None
    def __getitem__(self,at):
        value=super().__getitem__(at)
        fault=self.fault
        if fault and isinstance(at,int):
            if isinstance(fault,tuple)and 0x8000<=at<=0xffff:
                tag=self.rawtags[(at-0x8000)//8192]
                if tag==fault[0]and at&8191==fault[1]:return value^1
            if fault=='second-pass-source-byte'and at==0x2007 and self.rawtags[1]==1 and getattr(self,'jay_point',None)==(1,0xba0c)and self.ram[1][0x1ace]==1 and not self.fault_consumed:
                self.fault_consumed=True;return value^1
        return value


class CPU(Study.CPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus)and self.pc==0xb850 and m.rawtags[1]==1:
            # A new real cold mount starts a new private lifetime. The
            # preceding mount writes are expected, rather than warm reads.
            m.jay_after=False;m.jay_after_private=[]
        if isinstance(m,Bus)and self.pc==0xa6ab and m.rawtags[1]==0xc1:
            m.common_returns.append(dict(C=bool(self.p&1),AXYP_SP=T.regs(self)))
        return super().step()


def fields(m,alt=32,owner=16):
    Pair.fields(m,owner);m[0x730b]=alt;m.ppuctrl=160;m[0x2001]=0


def call(m,target):
    Pair.clear(m);before=m.ppu_reads;c,row=Pair.invoke(m,target)
    row['PPU_reads']=m.ppu_reads-before;return c,row


def endpoint(pair,raw,image,label):
    # Direct typed calls do not run the final stage importer which normally
    # overwrites ZP; compare it exactly and use the existing physical residue
    # normalization only for owned cold code and cookies.
    return Full.compare(*pair,raw,image)


def run(raw,image,save):
    result=dict(passed=False,cold=[],warm=[],faults=[],transitions=[]);pair=[]
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Study.Profile.normal_nmi):
        for code in(raw,image):
            m=N.fresh(dict(W.Symbols.bundle(),raw=code));m.common_returns=[];fields(m)
            c,row=call(m,0xa696)
            assert m.common_returns[-1]['C']and all(bytes(m.ram[b][0x1fe0:0x1ff0])==code[Change.COOKIE_SITES[0]:Change.COOKIE_SITES[0]+16]for b in(1,2,3))
            pair.append(m);result['cold'].append(row)
        endpoint(pair,raw,image,'typed direct cold')
        for m in pair:
            fields(m);before=len(m.common_returns);c,row=call(m,0xa696)
            assert m.common_returns[-1]['C']and len(m.common_returns)==before+1 and not row['PPU_reads']
            result['warm'].append(row)
        endpoint(pair,raw,image,'warm constructor');save(result)
        specs=('write-protection',(3,0x400),(3,0x800),(2,0x1400),(2,0x100),(3,0xb00),'second-pass-source-byte')
        for fault in specs:
            machines=[N.fork(m)for m in pair];failed=[];retried=[]
            for m in machines:
                # A genuine other-owner constructor retires/replaces the AA
                # pair. Then enter the real Jay typed wrapper afresh.
                fields(m,owner=37);c,_=call(m,0xae00);assert c.p&1
                previous_headers=tuple(bytes(m.ram[b][0x1fe0:0x1ff0])for b in(2,3))
                fields(m);m.fault_consumed=False
                if fault=='write-protection':m.protection=[0,0]
                else:m.fault=fault
                before=len(m.common_returns);c,row=call(m,0xa696)
                assert len(m.common_returns)==before+1 and not m.common_returns[-1]['C'],('Actual shared cold rejected',fault,m.common_returns[-1])
                headers=tuple(bytes(m.ram[b][0x1fe0:0x1ff0])for b in(2,3))
                if fault=='write-protection':assert headers==previous_headers,('Protected previous owner retained',headers)
                else:assert all(header[0]==0 for header in headers),('Pair remains unpublished',fault)
                assert all(header[:4]!=m.bundle['raw'][Change.COOKIE_SITES[0]:Change.COOKIE_SITES[0]+4]for header in headers)
                if fault=='second-pass-source-byte':assert m.fault_consumed
                failed.append(dict(public=row,common_C=False,candidate_header_unpublished=True,
                    previous_foreign_headers_preserved=fault=='write-protection',headers=[v.hex()for v in headers],source_fault_observed=m.fault_consumed))
                m.fault=None;m.protection=[2,1];fields(m)
                c,row=call(m,0xa696);assert m.common_returns[-1]['C'];retried.append(row)
            assert all(failed[0]['public'][k]==failed[1]['public'][k]for k in('A','X','Y','P','SP','PPU_reads')),(fault,'Failure ABI parity',failed)
            # Private error-residue logs are passive; ready endpoints must
            # agree across the complete initialized machine after clean retry.
            endpoint(machines,raw,image,('full retry',fault))
            result['faults'].append(dict(fault=fault,parent=failed[0],candidate=failed[1],full_retry_CPU=[r['CPU']for r in retried],retry_exact=True));save(result)
            print('JAY_STEVE_COLD_FAULT',fault,flush=True)
        for alt in(32,64):
            machines=[N.fork(m)for m in pair];rows=[]
            for owner in(37,16):
                public=[]
                for m in machines:
                    fields(m,alt,owner);c,row=call(m,0xa696 if owner==16 else 0xae00)
                    if owner==16:assert m.common_returns[-1]['C']
                    else:assert c.p&1
                    public.append(row)
                rows.append(dict(owner=owner,alt=alt,CPU=[r['CPU']for r in public]))
            endpoint(machines,raw,image,('normal owner transition',alt))
            result['transitions'].append(dict(route=[16,37,16],alternate=alt,steps=rows));save(result)
    result.update(passed=True,scope='Actual typed A696/A6AA constructor frame; genuine foreign owner replacement; seven fail-closed readback/source faults and complete retry; both32/64 alternates reloaded. No arbitrary corrupted source/savestate promise.')
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=Change.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),source_SHA256=Change.H(Path(__file__).read_bytes()),
        composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    outer['Jay_Steve_cold_reader_faults_1215']=q
    def save(stage):q.update(stage);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save(run(raw,image,save));print('JAY_STEVE_COLD_FAULTS_PASSED',flush=True)


if __name__=='__main__':main()
