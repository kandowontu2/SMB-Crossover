"""Replace Madeline speech cues in the installed Celeste area table."""
import sys,json
import indexed_music_loader_1214 as I
import run_celeste_cues_1214 as Menu
import run_celeste_rooms_1214 as Rooms
S=I.S
OUT=S.ROOT/'build/celeste-area-fix-1214'
OLD=bytes((23,54,55,56,58,25,59,32,32,35,10,32,35,9))
NEW=bytes((23,25,58,23,58))+OLD[5:]
Z=dict(songinit=0xc6cd,m_play=0xc124)
def build(raw):
    assert S.H(raw)==I.PIN and raw.count(OLD)==1
    image=raw.replace(OLD,NEW)
    obj=S.assemble(extend=I.A.extend)
    def decode(data):
        m=I.machine(data,obj)
        I.run(m,6)
        return [bytes(b) for b in m[0].ram]
    before=decode(raw)
    after=decode(image)
    assert before[6][0x1c46:0x1c54]==OLD
    before[6]=before[6].replace(OLD,NEW)
    assert before==after and not set(NEW).intersection((54,55,56))
    return image

def main(install,*,builder=build,tracks=NEW,out=OUT):
    raw=S.ROM.read_bytes()
    image=builder(raw)
    pin=S.H(image)
    out.mkdir(exist_ok=True)
    path=out/'proof.json'
    if not install:
        Menu.OUT=out
        Menu.run(image,Z,raw,tracks=tracks,up=2)
        rows=Rooms.run(image,Z,areas=tracks[:5])
        proof=dict(parent=S.H(raw),candidate=pin,rooms=rows,tracks=list(tracks),
                   menu=json.loads((out/'cues.json').read_bytes()),installed=False)
    else:
        proof=json.loads(path.read_bytes())
        assert proof['candidate']==proof['menu']['candidate']==pin and len(proof['rooms'])==5
        assert proof['parent']==S.H(raw) and proof['tracks']==list(tracks)
        B=Menu.P.B
        target=B.SHARED/'candidate.nes'
        assert target.read_bytes()==raw and not B.check(S.ROM)['matching_patch_files']
        try:
            S.ROM.write_bytes(image)
            target.write_bytes(image)
            assert S.ROM.read_bytes()==target.read_bytes()==image
            assert not B.check(S.ROM)['matching_patch_files']
            rows=Rooms.run(image,Z,True,areas=tracks[:5])
            assert rows==proof['rooms'][:1]
            proof.update(installed=True,downloads=rows)
        except BaseException:
            S.ROM.write_bytes(raw)
            target.write_bytes(raw)
            raise
    path.write_text(json.dumps(proof,indent=2)+'\n')
    print(pin,proof['installed'])
if __name__=='__main__':main(sys.argv[1:]==['--install'])
