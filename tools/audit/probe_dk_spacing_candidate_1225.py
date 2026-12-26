"""Root native DK visit/leave/revisit check, with four in-memory screenshots."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,importlib,json
import probe_dk_roster_lifecycle_1225 as B

H=lambda b:sha256(b).hexdigest()


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==B.PIN
    module=importlib.import_module(a.component)
    records,layout=module.plan(raw);assert layout['passed']
    image=bytearray(raw)
    for entry in records:
        at=entry['offset'];assert image[at:at+len(entry['before'])]==entry['before']
        image[at:at+len(entry['after'])]=entry['after']
    image=bytes(image);assert H(image)==layout['candidate_SHA256']
    inverse=bytearray(image)
    for entry in reversed(records):
        at=entry['offset'];assert inverse[at:at+len(entry['after'])]==entry['after']
        inverse[at:at+len(entry['before'])]=entry['before']
    assert inverse==raw
    row=B.C.T.Q.R.PREV.roster(raw)['DONKEY KONG']
    target=B.C.T.B.SHARED/'candidate.nes';script=B.C.T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(B.controller(image,row),encoding='utf-8')
        r=B.C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
    finally:
        script.write_bytes(idle);target.write_bytes(raw)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(module.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),passed=False,receipt=r['receipt'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        images=[dict(SHA256=H(base64.b64decode(x['base64'])))for x in r['images']],
        scope='Four native roster publications, actual DK visit/leave/revisit. Screenshots hashed in memory; no image files or script RAM writes.')
    path=a.output/'receipt.json'
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    assert r['passed']and len(r['images'])==4,r['receipt'].get('reason')
    samples=r['receipt']['qm']['roster_lifecycle']
    assert [s['slot']for s in samples]==[0,27,28,27]
    codec=module.Frozen
    expected,_=codec.decode(image[codec.STREAM_AT:codec.STREAM_AT+codec.CAPACITY])
    cursors=codec.cursor_rows(image,expected)
    cells=[]
    for s in samples:
        # The entire static grid must match the initializer, except the actual
        # arrow cell. Dynamic name/detail publications lie below this region.
        nt=s['nametable'];arrow=int(cursors[s['slot']]['address'],16)-0x2000
        delta=[i for i in range(4*32,23*32)if nt[i]!=expected[i]]
        assert delta==[arrow]and nt[arrow]==253,(s['label'],delta,arrow)
        assert s['hardware_mask']&24==24 and s['pending']&128==0
        cells.append(dict(label=s['label'],slot=s['slot'],arrow=f'{arrow+0x2000:04X}',
            only_grid_difference_is_current_arrow=True,grid_SHA256=H(bytes(nt[4*32:23*32]))))
    q.update(passed=True,grid_checks=cells,all_portrait_tiles_preserved=True);save()
    print('DK_SPACING_CANDIDATE_NATIVE',H(image),cells,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',required=True);main(p.parse_args())
