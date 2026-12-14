"""Read back packed playlist pages through the original CPU model."""
from check_cv3_shared_code_1214 import Shared,call,p
from pack_cv3_scores_1214 import pages,reads,ROOT,OUT,EVENTS,banked,r,sha256,json

class Playlist(Shared):
    def __init__(self,raw,slots):
        super().__init__()
        self.raw=raw
        self.slots=slots
        self.fetches=0
    def __getitem__(self,address):
        if 0x8000<=address<0xc000:
            at=self.banks[(address>>12)-8]*4096+(address&4095)
            if banked(at) and not 0x11bd2<=at<0x11cf3:
                self.fetches+=1
                value=self.raw[self.slots[at>>8]*256+(at&255)]
                assert value==r[at]
                return value
        return super().__getitem__(address)

def main():
    inputs=reads()
    layout=json.loads((OUT/'layout.json').read_bytes())
    refs=json.loads((ROOT/'docs/qa/cv3-profiles-1214.json').read_bytes())
    assert layout['source']==refs['cartridge']
    tests=[]
    for row in layout['playlists']:
        raw,slots=pages(inputs,row['cues'])
        assert sha256(raw).hexdigest()==row['sha256']
        for j in [*row['cues'],*EVENTS]:
            ref=refs['rows'][j]
            m=Playlist(raw,slots)
            m.ram[33]=0x98
            call(m,0xe227)
            call(m,0xe25f,p[0xcf80+j])
            h=sha256()
            for t in range(ref['ticks']):
                if t==ref['repeated_from']:initial=m.key()
                m.hw.clear()
                call(m,0xe24e)
                m.left=max(0,m.left-29781)
                for a,v in m.hw:h.update(bytes([a&255,v]))
                h.update(b'\xff')
            assert initial==m.key() and h.hexdigest()==ref['sha']
            assert bool(m.fetches)==(j in row['cues'])
            tests.append([j,m.fetches,ref['ticks']])
        print(row['cues'],sum(x[1] for x in tests[-10:]),flush=True)
    result=dict(passed=True,ticks=sum(x[2]for x in tests),tests=tests,
        scope='Three packed playlists, cartridge CPU model with page lookup, separate cue starts through first state recurrence. No host installation.')
    (OUT/'playback.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
