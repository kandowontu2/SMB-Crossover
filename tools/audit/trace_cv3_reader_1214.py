"""Inventory executed instructions, real indexed bases and effective cartridge reads."""
import json
from hashlib import sha256
from py65.devices.mpu6502 import MPU
from profile_cv3_tracks_1214 import Music,ROOT,call,p
from map_cv3_music_1214 import AREAS,EVENTS
from study_cv3_music_1214 import ranges
OUT=ROOT/'build/cv3-reader-1214'
class Trace(Music):
    pc=None
    def __getitem__(self,a):
        if a>=0x8000 and self.pc is not None and not self.pc<=a<=self.pc+2:
            self.refs[self.site].add((self.banks[(a>>12)-8]<<12)+(a&4095))
        return super().__getitem__(a)
def run(m,pc,a=0):
    cpu=MPU(memory=m,pc=pc)
    cpu.a=a
    cpu.stPushWord(0x5fff)
    while cpu.pc!=0x6000:
        pc=m.pc=cpu.pc
        m.site=((m.banks[(pc>>12)-8]<<12)+(pc&4095))
        m.refs.setdefault(m.site,set())
        assert cpu.processorCycles<20000 and pc>=0x8000
        cpu.step()
    m.pc=None
def main():
    refs=json.loads((ROOT/'docs/qa/cv3-profiles-1214.json').read_bytes())
    calls={}
    for i in AREAS+EVENTS:
        m=Trace()
        m.refs=calls
        m.ram[33]=152
        run(m,0xe227)
        run(m,0xe25f,p[0xcf80+i])
        h=sha256()
        for _ in range(refs['rows'][i]['ticks']):
            m.hw.clear()
            run(m,0xe24e)
            m.left=max(0,m.left-29781)
            for a,v in m.hw:h.update(bytes([a&255,v]))
            h.update(b'\xff')
        assert h.hexdigest()==refs['rows'][i]['sha']
        print(i,len(calls),flush=True)
    out={str(k):ranges(v) for k,v in sorted(calls.items())}
    OUT.mkdir(exist_ok=True)
    (OUT/'trace.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
if __name__=='__main__':main()
