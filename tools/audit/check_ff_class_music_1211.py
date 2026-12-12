"""Validate all four class playlists against bank 0D and the live host."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import traceback
import compose_ff_class_music_1211 as C
import check_ff_joint_host_addon_v2_1211 as V
import check_kirby_joint_irq_1211 as IRQ

F, Core, H = V.Frozen, C.Core, C.H
T, CPU = F.T, F.CPU
OUT = C.ROOT/'build/ff-class-music-source-1211/receipt.json'
CUES = (1,2,3,4,5,6,7,8,9,10,11,9,10,12)


def loop_paths():
    # Follow the note commands to the repeating D0. A counted D1..D7 loop
    # uses the same one-byte counter as the driver. Its fallthrough is also
    # required to reach a real loop. Don't count one-shot fanfares as areas.
    _, bank = Core.original()
    def byte(pc):
        assert 0x8000 <= pc < Core.SCORE_STOP, hex(pc)
        return bank[pc-0x8000]
    def word(pc):
        return byte(pc) + 256*byte(pc+1)
    def lane(pc):
        seen = {}
        notes = jumps = 0
        stack = None
        for _ in range(30000):
            key = (pc,stack)
            if key in seen:
                n, j = seen[key]
                assert jumps > j, ('No infinite loop',hex(pc))
                return dict(notes_in_loop=notes-n, start=pc, commands=len(seen))
            seen[key] = (notes,jumps)
            op = byte(pc)
            pc += 1
            assert op != 255, ('Area ends in FF',hex(pc-1))
            if op < 0xc0:
                notes += 1
            elif op == 0xd0:
                jumps += 1
                pc = word(pc)
            elif 0xd1 <= op <= 0xd7:
                if stack is None:
                    stack = (pc,op&7)
                assert stack[0] == pc
                if stack[1]:
                    stack = (pc,stack[1]-1)
                    pc = word(pc)
                else:
                    stack = None
                    pc += 2
            elif op == 0xf8:
                pc += 1
        raise AssertionError('Unbounded FF score walk')
    results = {}
    for request in sorted(set(sum(C.AREAS,()))):
        ptr = 0x8000 + (request-0x41)*8
        starts = [word(ptr+i) for i in (0,2,4)]
        lanes = [lane(p) for p in starts]
        assert sum(l['notes_in_loop'] for l in lanes) > 0
        results[C.TRACKS[request]] = dict(request=request, pointers=starts, channels=lanes)
    return results


def main():
    q = dict(passed=False, parent_SHA256=C.PARENT, stages={}, source_only=True, captures=0)
    files = (__file__,C.__file__,C.Parent.__file__,C.FF.__file__,Core.__file__,Core.SOURCE,
             V.__file__,F.__file__,IRQ.__file__,C.Joint.__file__,C.Joint.REVIEW)
    q['bindings'] = {str(Path(f).resolve()):H(Path(f).read_bytes()) for f in files}
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def stage(key, value):
        q['stages'][key] = value
        save()
        print('FF_CLASS',key,flush=True)
    try:
        stage('loops',loop_paths())
        raw = C.parent()
        image = C.compose(raw)
        assert C.inverse(image) == raw
        q['candidate_SHA256'] = H(image)
        print(H(image),flush=True)
        stage('layout',dict(journal=[(at,len(new),H(old),H(new)) for at,old,new in C.plan()],
                            selector=C.program()['selector_pc'],only_C47=True))
        stage('fixed_IRQ', IRQ.fixed(raw,image))
        with T.context(),patch.object(F,'C',C),patch.object(F,'Recorder',V.Recorder),\
            patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
            patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for i,name in enumerate(C.NAMES):
                stage(name,world(image,name,i))
            stage('menu',menu(image))
            stage('vectors',vectors(image))
        assert all(H(Path(f).read_bytes())==h for f,h in q['bindings'].items())
        q.update(passed=True,bindings_unchanged=True)
    except BaseException:
        q['error'] = traceback.format_exc()
        raise
    finally:
        CPU.recorder = None
        save()


def world(image,name,index):
    opening,m = F.opening(image,name)
    requested = opening['source']['original_requests']
    assert requested and set(requested)=={C.track(index,1)}, (name,requested)
    assert T.N.get(m,'FfVariant') == index
    r = V.Recorder()
    CPU.recorder = r
    areas = []
    def tick(**fields):
        if fields:
            T.N.put(m,**fields)
        T.clear(m)
        return T.normal_nmi(m)
    for bit,role in enumerate(CUES):
        before = len(r.inits)
        cycles = tick(AreaMusicQueue=(1<<bit if bit<7 else 0),
                      EventMusicQueue=(1<<(bit-7) if bit>=7 else 0))
        request = C.track(index,role)
        assert T.N.get(m,'RgAudioSong')==role and r.inits[before:]==[request]
        peak = max(tick() for _ in range(12))
        areas.append(dict(role=role,request=request,track=C.TRACKS.get(request),init_cycles=cycles,play_peak=peak))
    for queue in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):
            tick(**{queue:1<<bit})
            tick()
    tick(GamePauseStatus=1)
    before = r.plays
    held = T.peek(m,0x7400,0x7465)
    for _ in range(8):
        tick()
        assert held==T.peek(m,0x7400,0x7465) and r.plays==before
    tick(AreaMusicQueue=2,EventMusicQueue=1)
    tick(GamePauseStatus=0)
    assert r.inits[-1]==0x52
    tick(EventMusicQueue=128)
    before = r.plays
    for _ in range(3):
        tick()
        assert r.plays==before
    tick(AreaMusicQueue=1)
    assert r.inits[-1]==C.track(index,1)
    return dict(passed=True,opening=opening,cues=areas,SFX_bits=24,pause_updates=8,
                stop_and_resume=True,source=r.result())


def menu(image):
    CPU.recorder=None
    m=T.Q.P.start(image,'MARIO')
    rows=[]
    for variant in range(4):
        for index,role in enumerate(CUES):
            r=V.Recorder()
            CPU.recorder=r
            original=(variant+1)%4
            T.N.put(m,CrossoverMenuState=8,SoundTestHero=37+variant,SoundTestKind=0,
                    SoundTestIndex=index,SoundTestPlaying=0,CrossoverMenuPressed=128,
                    VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,FfVariant=original)
            T.N.invoke(m,'SoundTestInput')
            assert T.N.get(m,'SoundTestReserved')==22 and T.N.get(m,'FfVariant')==variant
            for _ in range(6):
                T.normal_nmi(m)
            expected=([C.track(variant,1)] if index>=7 else [])+[C.track(variant,role)]
            assert r.inits==expected and T.N.get(m,'RgAudioSong')==role,(variant,index,expected,r.inits)
            assert r.plays==6-len(expected)
            before=r.plays
            T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0)
            T.N.invoke(m,'SoundTestInput')
            T.normal_nmi(m)
            assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf4 and T.N.get(m,'FfVariant')==original
            rows.append([variant,index,role,r.inits,r.result()['trace_SHA256']])
    return dict(passed=True,requests=rows,stops_restore_prior_class=True)


def vectors(image):
    CPU.recorder=None
    heads={row['pc'] for row in C.program()['selector']['instructions']}
    cycles=[]
    seen=set()
    for variant,name in enumerate(C.NAMES):
        m=T.Q.P.start(image,name)
        for area,event in ((2,0),(0,1)):
            T.N.put(m,AreaMusicQueue=area,EventMusicQueue=event)
            seed=T.N.fork(m)
            reference=IRQ.full(m)
            def watch(c):
                tag,pc=T.point(c)
                if tag!=C.CORE_TAG or pc not in heads:
                    return
                key=variant,area,pc,c.sp,c.p&4
                if key in seen:
                    return
                seen.add(key)
                if c.p&4:
                    before=T.regs(c)
                    c.irq()
                    assert T.regs(c)==before
                    return
                for pending in (0,128):
                    cost,_=IRQ.vector(c,pending,reference)
                    cycles.append(cost)
            IRQ.full(seed,watch)
    assert {x[0] for x in seen}==set(range(4)) and set(cycles)=={120}
    return dict(passed=True,heads=len(heads),reached=len({x[2] for x in seen}),cuts=len(seen),
                vectors=len(cycles),IRQ_cycles=120,resumed_NMI_exact=True)


if __name__=='__main__':
    main()
