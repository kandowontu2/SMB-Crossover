"""Execute the authentic rebuilt Celeste MMC5 core with its actual song IDs.

Source-only prefixes, no emulator, no new cartridge and no audio timing claim.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
from verify_native_relocation import NesMPU
import build_celeste_music_reference_1212 as Reference

ROOT=Reference.ROOT
OUT=ROOT/'build/celeste-original-api-1212/receipt.json'
H=lambda b:hashlib.sha256(b).hexdigest()
SONGS={23:'Celeste 1-A',25:'Celeste Prologue',36:'Lovely Picnic',54:'Madeline 1',
       55:'Madeline 2',56:'Madeline 3',58:'Sky',59:'Collection',9:'Item Get',
       10:'Power Moon Get',13:'Title',14:'Game Over',17:'Silence',32:'Failure',35:'Fanfare'}


class CPU(NesMPU):
    def step(self):
        opcode=self.memory[self.pc]
        # Intentional undocumented instructions in this supplied source.
        if opcode==0xb3:
            zp=self.memory[(self.pc+1)&65535]
            base=self.memory[zp]+256*self.memory[(zp+1)&255]
            address=(base+self.y)&65535
            self.a=self.x=self.memory[address]
            self.FlagsNZ(self.a);self.pc=(self.pc+2)&65535
            self.processorCycles+=5+(base>>8!=address>>8)
            return self
        if opcode in(0x0b,0x2b):
            self.a&=self.memory[(self.pc+1)&65535];self.FlagsNZ(self.a)
            self.p=(self.p&~self.CARRY)|(self.CARRY if self.a&128 else 0)
            self.pc=(self.pc+2)&65535;self.processorCycles+=2
            return self
        if opcode==0x4b:
            value=self.a&self.memory[(self.pc+1)&65535]
            self.p=(self.p&~self.CARRY)|(value&1)
            self.a=value>>1;self.FlagsNZ(self.a)
            self.pc=(self.pc+2)&65535;self.processorCycles+=2
            return self
        if opcode==0xcb:
            value=(self.a&self.x)-self.memory[(self.pc+1)&65535]
            self.p=(self.p&~self.CARRY)|(self.CARRY if value>=0 else 0)
            self.x=value&255;self.FlagsNZ(self.x)
            self.pc=(self.pc+2)&65535;self.processorCycles+=2
            return self
        assert self.disassemble[opcode][0]!='???',('Unmodeled opcode',hex(self.pc),hex(opcode))
        return super().step()


class Bus:
    def __init__(self,raw,s):
        self.raw=raw;self.s=s;self.ram=bytearray(32768)
        self.tags=[s['MusicBankStart'],s['MusicBankStart']+1,0x80,0xbf]
        self.events=[];self.reads=Counter();self.writes=Counter();self.maps=Counter();self.pc=0
    def __getitem__(self,at):
        assert isinstance(at,int)
        at&=65535
        if at>=0x8000:
            tag=self.tags[(at-0x8000)//8192]
            offset=16+(tag&127)*8192+(at&8191)
            assert offset<len(self.raw)
            return self.raw[offset]
        if at in(0x4015,0x5015):self.reads[at]+=1;return 0
        if at in(0x5205,0x5206):
            return ((self.ram[0x5205]*self.ram[0x5206])>>(8*(at&1)))&255
        assert at<0x2000 or 0x5c00<=at<0x8000,('Unknown IO read',hex(self.pc),hex(at))
        return self.ram[at]
    def __setitem__(self,at,value):
        value&=255
        if 0x5114<=at<=0x5117:
            self.tags[at-0x5114]=value;self.maps[(at,value)]+=1;return
        if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015:
            self.events.append((at,value));self.writes[at]+=1;return
        assert at<0x2000 or 0x5c00<=at<0x8000 or at in(0x5205,0x5206),('Unknown write',hex(self.pc),hex(at))
        self.ram[at]=value


def call(m,pc,y=0):
    c=CPU(memory=m,pc=pc);c.a=c.x=0;c.y=y;c.sp=253;c.p=0x24
    m.ram[0x1fe:0x200]=b'\xff\x7e';m.events=[]
    for _ in range(100_000):
        if c.pc==0x7f00:break
        m.pc=c.pc;assert m[c.pc]!=0,('BRK',hex(c.pc));c.step()
    else:raise AssertionError(('Source call bound',hex(c.pc)))
    assert c.sp==255
    return c.processorCycles


def main():
    ref=json.loads((Reference.OUT/'receipt.json').read_bytes());assert ref['passed']
    raw=(Reference.OUT/'reference.nes').read_bytes();assert H(raw)==ref['candidate_SHA256']
    original=Reference.ORIGINAL.read_bytes();s=ref['music_symbols']
    q=dict(passed=False,source_only=True,source_ROM_SHA256=H(original),rebuilt_SHA256=H(raw),
        original_exact_music_core=True,source_APU_status_read_value=0,frames_per_song=256,rows=[],
        scope='Actual original-ROM music bank and authentic logical song/header mapping. Prefix execution only; no port, complete-song, hardware timing or listening claim.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        assert ref['original_exact_music_core_offsets']==ref['music_core_file_half_open'][:1]
        for song,title in SONGS.items():
            row=ref['songs'][song];assert row['exact_original_score_bank']
            m=Bus(original,s)
            call(m,s['songinit'],254)
            m.ram[s['v_eventflag']]=254;m.ram[s['v_songflag']]=255
            m.ram[s['v_sfxflag']:s['v_sfxflag']+4]=bytes([255])*4
            call(m,s['songinit'],song);m.ram[s['v_cursong']]=song
            m.writes.clear();costs=[];digest=hashlib.sha256()
            for _ in range(256):
                costs.append(call(m,s['m_play']))
                digest.update(json.dumps(m.events,separators=(',',':')).encode())
            pulse=sum(n for at,n in m.writes.items()if 0x5000<=at<=0x5007)
            q['rows'].append(dict(id=song,title=title,bank_tag=row['bank_tag'],header_PC=row['header_PC'],
                MMC5_pulse_writes=pulse,MMC5_PCM_writes=sum(n for at,n in m.writes.items()if at in(0x5010,0x5011)),
                writes=dict(m.writes),ordered_prefix_SHA256=digest.hexdigest(),
                peak_source_Play_cycles=max(costs),mean_source_Play_cycles=sum(costs)/len(costs)))
            save();print('Celeste authentic',song,title,'MMC5 pulse',pulse,flush=True)
        q['passed']=True
    except BaseException as e:q['failure']=repr(e)[:600];raise
    finally:save()


if __name__=='__main__':main()
