"""PhysicalRAM4 header fault setup before the real mapping/admission call."""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json,time
import qualify_music_shared_fetch_context_1221 as Context

H=lambda b:sha256(b).hexdigest()


def check(raw,image,save):
    text=inspect.getsource(Context.admission)
    old='m=R.Bus(dict(T.W.Symbols.bundle(),raw=code));m[address]=0'
    assert text.count(old)==1
    text=text.replace(old,'m=R.Bus(dict(T.W.Symbols.bundle(),raw=code));m.ram[4][address&8191]=0')
    text=text.replace('m[0xdff1]=0x59;m[0xdff2]=11;m[0xdff0]=0','m.ram[4][0x1ff1]=0x59;m.ram[4][0x1ff2]=11;m.ram[4][0x1ff0]=0')
    scope=dict(vars(Context));exec(compile(text,'<physical-header-admission>','exec'),scope)
    return scope['admission'](raw,image,save)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw,_,_=Context.S.Profile.current();image=Context.C.compose(raw);start=time.monotonic();path=a.output/'receipt.json'
    def save(row):
        outer=json.loads(path.read_bytes());q=outer[Context.Base.KEY]
        assert q['parent_SHA256']==H(raw)and q['candidate_SHA256']==H(image)
        q['stages']['admission']=dict(row,observed_qualifier_SHA256=H(Path(__file__).read_bytes()));outer[Context.Base.KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        (Context.Pin.ROOT/'docs/qa/music-shared-fetch-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False));row=check(raw,image,save);row['seconds']=round(time.monotonic()-start,3);save(row)
    print('MUSIC_SHARED_ADMISSION',row['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
