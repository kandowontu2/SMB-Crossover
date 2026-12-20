"""Source Main warm/foreign checks following genuine cooperative rejection.

Appends one namespace to the existing bounded cooperative-fault receipt.
SelectedCharacter changes below are explicit source profile fixtures; native
ContinueGame and Main create every scene/descriptor/coroutine frame themselves.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import traceback
import check_jay_cooperative_failures_1215 as F

H = lambda value: sha256(value).hexdigest()


def reset_observer(m):
    m.failure = m.stale = None
    m.consumed = False
    m.fault = None


def foreign_ready(m):
    for _ in range(650):
        F.step(m)
        if tuple(F.N.get(m,key) for key in ('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position')) == (1,3,8,176):
            assert all(bytes(m.ram[b][0x1FE0:0x1FE2]) == bytes((0xA7,37)) for b in (2,3)), F.headers(m)
            return
    raise AssertionError(('Foreign Main did not reach stage',F.headers(m)))


def exercise(image,name,fixed):
    cookie = F.Portrait.current.packet.P.carrier(image)[0x3A5:0x3B5]
    m = F.menu_start(image,name)
    F.ready(m,cookie)
    before = dict(completions=m.completions,resumes=m.resumes,frame=m.frame,key_reads=dict(m.key_reads or {}))
    F.N.invoke(m,'NativeRareContinueGame')
    F.ready(m,cookie)
    assert m.completions == before['completions'] and m.resumes == before['resumes']
    assert (m.key_reads or {}) == before['key_reads'], ('Warm semantic old-key reader',m.key_reads,before['key_reads'])
    warm = dict(updates=m.frame-before['frame'],cold_completions=0,coroutine_resumes=0,
                job=m.ram[1][0x1FCB],headers=F.headers(m),old_key_reads_added=0)
    # Begin a real new cold job by allowing another normal foreign Main
    # producer to replace the pair, then returning through ContinueGame/Main.
    F.N.put(m,SelectedCharacter=37)
    F.N.invoke(m,'NativeRareContinueGame')
    before_frame = m.frame
    before_resumes = m.resumes
    foreign_ready(m)
    assert m.resumes == before_resumes
    foreign = dict(owner=37,updates=m.frame-before_frame,headers=F.headers(m),coroutine_resumes=0)
    F.N.put(m,SelectedCharacter=16)
    m[0x730B] = 32 if name == 'JAY MCCRAY' else 64
    F.N.invoke(m,'NativeRareContinueGame')
    # Capture the genuinely created pending frame before injecting a fault.
    for _ in range(80):
        F.step(m)
        if m.ram[1][0x1FCB] == 1:
            break
    else:
        raise AssertionError('No genuine return-from-foreign pending job')
    row,m = F.run_case(m,(1,3,0xDF1F),fixed,cookie,False)
    reset_observer(m)
    F.N.put(m,SelectedCharacter=37)
    F.N.invoke(m,'NativeRareContinueGame')
    before_resumes = m.resumes
    foreign_ready(m)
    assert m.resumes == before_resumes
    foreign_after_fault = dict(headers=F.headers(m),job=m.ram[1][0x1FCB],coroutine_resumes=0)
    F.N.put(m,SelectedCharacter=16)
    m[0x730B] = 32 if name == 'JAY MCCRAY' else 64
    F.N.invoke(m,'NativeRareContinueGame')
    F.ready(m,cookie)
    return dict(name=name,fixed=fixed,warm=warm,foreign_before_fault=foreign,
        rejection_after_return_from_foreign=row,foreign_after_fault=foreign_after_fault,
        clean_reacquisition=dict(headers=F.headers(m),job=m.ram[1][0x1FCB]),
        old_key_read_census=m.key_reads)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--name',choices=('JAY MCCRAY','STEVE HERMANN'))
    args = parser.parse_args()
    path = args.output/'receipt.json'
    result = json.loads(path.read_text())
    if result.get('passed'):
        result.pop('failure',None)
    raw = F.ROM.read_bytes()
    assert H(raw) == F.PIN
    images = (F.compose(raw,False),F.compose(raw,True))
    F.Bus.original_key = F.Portrait.current.packet.P.carrier(images[0])[64:80]
    rows = result.setdefault('lifecycle',dict(passed=False,rows=[]))
    def save():
        rows['source_SHA256'] = H(Path(__file__).read_bytes())
        rows['fixture_source_SHA256'] = H(Path(F.__file__).read_bytes())
        path.write_text(json.dumps(result,indent=2)+'\n')
    try:
        with F.context():
            for name in (args.name,) if args.name else ('JAY MCCRAY','STEVE HERMANN'):
                for fixed,image in enumerate(images):
                    if any(r['name']==name and r['fixed']==bool(fixed) for r in rows['rows']):
                        continue
                    rows['rows'].append(exercise(image,name,bool(fixed)))
                    save()
                    print('COOPERATIVE_LIFECYCLE',name,bool(fixed),'passed',flush=True)
        rows['passed'] = len(rows['rows']) == 4
        if rows['passed']:
            rows.pop('failure',None)
            result['remaining'] = ['Full failure ABI and IRQ/NMI qualification',
                'Visible transport and actual native lifecycle/timing qualification']
        rows['scope'] = 'Source profile changes through actual public ContinueGame/Main; no fabricated descriptor or saved return frames, controller-only/native claim, or storage grant.'
        save()
    except BaseException as error:
        rows['failure'] = dict(error=repr(error),traceback=traceback.format_exc())
        save()
        raise
    finally:
        assert F.ROM.read_bytes() == raw


if __name__ == '__main__':
    main()
