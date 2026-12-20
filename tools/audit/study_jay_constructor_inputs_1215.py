"""Actual native first-read census for the typed Jay constructor input loan.

No frontend or machine changes. Stack returnwords are observed, never supplied.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import study_jay_steve_cold_bit_reader_1215 as S

H=lambda b:sha256(b).hexdigest()


def current():
    raw=S.T.ROM.read_bytes()
    if H(raw)=='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1':
        import study_prince_output_end_1215 as PrinceEnd
        raw=PrinceEnd.inverse(raw)
    if H(raw)=='9dbd3b4c6968f0922933134790a90776eaded443bb9ccff2a4f1d3666fcd9983':
        import study_prince_verify_read_1215 as PrinceRead
        raw=PrinceRead.inverse(raw)
    if H(raw)=='9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4':
        import study_cf_overflow_1215 as Cf
        raw=Cf.inverse(raw)
    if H(raw)=='898c107ea16b55cf2a4d8e54949ac2df09847f4a90ec4f74808765e515840e57':
        import study_jay_pass_1215 as Pass
        raw=Pass.inverse(raw)
    if H(raw)=='e36fdb22edb9fa7f343ddb0187ba51157aaf825f1b4aeaca55007511c4e46048':
        import study_card_entry_1215 as Entry
        raw=Entry.inverse(raw)
    if H(raw)=='45b6e440c7994d07471f546851ce4818fefcea2efeb2deb8ba475404fa951ad5':
        import study_card_schedule_1215 as Schedule
        raw=Schedule.inverse(raw)
    if H(raw)=='ca7d1cc1f7e7be7497f6edef6495e6f1264446e145658c151a90f0c7471b41a2':
        import study_stage_tokens_1215 as Stage
        raw=Stage.inverse(raw)
    if H(raw)=='f0213d461dd69448b82bf7ca2a981ab3101203772516c2b14916c029cbdabf7a':
        import study_bowser_respawn_1215 as Bowser
        raw=Bowser.inverse(raw)
    if H(raw)=='40011eb0cbd9a3106c73bd2dca81461a49eff5d480923f7f988f247a9b253b3d':
        import study_cf_short_gamma_1215 as Short
        raw=Short.inverse(raw)
    if H(raw)=='8af0efdcf440797ed04345a06db0559fb0d260c47973b8891a961791e1168426':
        import study_prince_stage_pages_1215 as Prince
        raw=Prince.inverse(raw)
    if H(raw)=='dadb04cf7958196ea2eed50f708340f2ae59c90a8bf8ef3b751957ad5c8b80bb':
        import study_jay_countdown_1215 as Countdown
        raw=Countdown.inverse(raw)
    if H(raw)=='5a5bc5615a8492be7b4dcb1c42ca6eb755abc094fc8118ae9a551594c86e5561':
        import study_jay_raw_pages_1215 as Pages
        raw=Pages.inverse(raw)
    if H(raw)=='0d00f79e9681dcffe1bbcfa2347e202b15326c5f559bff0fe4ab1fcfc6543115':
        import compose_music_fetch_only_1215 as Fetch
        raw=Fetch.inverse(raw)
    if H(raw)=='1478caec166cee2421b5e59a325290b799109c2bb05cc15b144f301a7dec9665':
        import compose_cf_direct_only_1215 as Direct
        raw=Direct.inverse(raw)
    if H(raw)=='40ec2f546505bb7b4d5daa736472c0e053e9b34e4d2701c0d4c4046c7949d7e8':
        import compose_sunny_death_1215 as Sunny
        raw=Sunny.inverse(raw)
    if H(raw)=='44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1':
        import study_cf_history_cursor_1215 as Cursor
        raw=Cursor.inverse(raw)
    if H(raw)=='f9f5e953b734579772dfce80b006b2f15ed3e0076953d95f578030135d29f375':
        import compose_lives_death_1215 as Death
        raw=Death.inverse(raw)
    if H(raw)=='6bbd237498f324b4ae9184d1f71258da291b2fc8bd4ece585b7d950a591eb634':
        import study_lives_reset_1215 as Reset
        raw=Reset.inverse(raw)
    if H(raw)=='b984670e3d9fa0c9b88e81f2fc7de0b4952d4d6a34f0bff421ae2a591613fdfb':
        import study_lives_clear_1215 as Clear
        raw=Clear.inverse(raw)
    if H(raw)!='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068':
        import compose_jay_output_tail_1215 as Tail
        raw=Tail.inverse(raw)
    assert H(raw)=='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
    return raw


def canonical(m,at):
    if not isinstance(at,int):return None
    if 0<=at<0x2000:return at&0x7ff
    if 0x6000<=at<0x8000 and m.low_bank==0:return at
    if 0x8000<=at<=0xffff:
        tag=m.rawtags[(at-0x8000)//8192]
        if tag==0:return 0x6000+(at&8191)
    return None


class Bus(S.Bus):
    watching=False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.watching:
            p=canonical(self,at)
            if p is not None and not 0x100<=p<0x200:
                self.input_reads[p]+=1
                if p not in self.input_written and p not in self.input_first:
                    self.input_first[p]=dict(address=p,value=value,point=self.input_point)
        return value
    def __setitem__(self,at,value):
        if self.watching:
            p=canonical(self,at)
            if p is not None and not 0x100<=p<0x200:
                self.input_written.add(p);self.input_writes[p]+=1
        return super().__setitem__(at,value)


def run(output):
    raw=current();rows=[];Base=S.CPU
    class CPU(Base):
        def step(self):
            m=self.memory;point=S.T.point(self)
            if isinstance(m,Bus):
                if point==(0xc1,0xa696) and not getattr(m,'input_capture_done',False):
                    low=m[0x101+self.sp];high=m[0x102+self.sp]
                    m.input_stop=(((low|high<<8)+1)&65535,(self.sp+2)&255)
                    m.input_first={};m.input_written=set();m.input_reads=Counter();m.input_writes=Counter()
                    m.input_entry=dict(point=point,registers=S.T.regs(self),returnword=[low,high],
                        task=m[0x73f],mode=m[0x771],alt=m[0x730b],source_raw=m[0x6002])
                    m.watching=True
                if m.watching and (self.pc,self.sp)==m.input_stop:
                    m.watching=False;m.input_capture_done=True
                    rows.append(dict(name='JAY MCCRAY',entry=m.input_entry,return_point=point,
                        public_return=S.T.regs(self),first_reads=list(m.input_first.values()),
                        incoming_native_bytes=len(m.input_first),all_native_read_bytes=len(m.input_reads),
                        all_native_write_bytes=len(m.input_writes)))
                m.input_point=point
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S,'CPU',CPU):m,observed=S.cold(raw,'JAY MCCRAY')
    assert len(rows)==1 and m.input_capture_done,('Actual capture',len(rows),getattr(m,'input_entry',None),getattr(m,'input_stop',None))
    row=rows[0]
    q=dict(passed=True,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),rows=rows,cold=observed,
        fixed_saved_context_bytes=86,job_state_capacity=224,
        incoming_ZP03_0A_already_context=[r for r in row['first_reads']if 3<=r['address']<=10],
        scope='Genuine current initialized Jay first65:A696 call, all executed native RAM read-before-write bytes excluding stack/SMC already covered by the context core. This census determines a snapshot obligation; it is not a complete source read-closure proof or a visible frontend qualification.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_constructor_input_census_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_INPUT_CENSUS',row['incoming_native_bytes'],[(hex(r['address']),r['value'],r['point'])for r in row['first_reads']],flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
