"""Genuine Main/scene cooperative faults; no authored return-frame fabrication.

The local fix is composed in memory only. Never writes a ROM or changes the
shared pending/core composer. One bounded, resumable receipt is the only output.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from contextlib import contextmanager
import argparse
import inspect
import json
import traceback

import study_jay_pending_portrait_1215 as Portrait

Pending = Portrait.pending
S = Pending.Inputs.S
T, N, W = S.T, S.N, S.W
Driver = T.Q.P
ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
H = lambda value: sha256(value).hexdigest()
PIN = 'a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
PRIVATE = 'add518b7b18a04b9e4af09075c17fd3dd62f101132db8b63be350c3d903e7f9a'
OLD = 'Complete:\n bcc ReturnCold\n lda #128\n sta $bfcb\n'
NEW = 'Complete:\n lda $bfcb\n ror\n sta $bfcb\n asl\n'


def fix_source(text):
    text = text.replace(' dec $bfcb\n jmp $b9b4',' inc $bfcb\n jmp $b9b4')
    text = text.replace(OLD,NEW)
    return text.replace(' lda #2\n jsr $b9e1\nReturnInstruction:\n rts',
                        ' lda #2\nReturnInstruction:\n jmp $b9e1')


def compose(raw, fixed):
    if not fixed:
        return Portrait.compose(raw)
    assemble = Pending.Mount.assemble
    hits = []
    def local(text, *args, **kwargs):
        if OLD in text:
            assert text.count(OLD) == 1
            hits.append(True)
        return assemble(fix_source(text), *args, **kwargs)
    with patch.object(Pending.Mount, 'assemble', local):
        image = Portrait.compose(raw)
    assert hits
    return image


class StopStale(Exception):
    pass


class Bus(S.Bus):
    fault = None
    consumed = False
    failure = None
    stale = None
    frame = 0
    resumes = 0
    completions = 0
    state_events = None
    key_reads = None
    access_point = None
    original_key = None
    def __getitem__(self,address):
        if (isinstance(address,int) and 0x8000 <= address < 0x10000 and self.access_point):
            bank = self.rawtags[(address-0x8000)//8192]
            offset = address&8191
            old_key_live = ((bank == 1 and 0x1840 <= offset < 0x1850 and
                             bytes(self.ram[1][0x1840:0x1850]) == self.original_key) or
                            (bank == 3 and 0x40 <= offset < 0x50 and
                             bytes(self.ram[3][0x40:0x50]) == self.original_key))
            if old_key_live:
                if self.key_reads is None:
                    self.key_reads = {}
                key = str([bank,*self.access_point])
                self.key_reads[key] = self.key_reads.get(key,0)+1
        return super().__getitem__(address)
    def __setitem__(self, address, value):
        if (isinstance(address,int) and 0x8000 <= address < 0x10000 and
                self.rawtags[(address-0x8000)//8192] == 1 and address&8191 == 0x1FCB):
            if self.state_events is None:
                self.state_events = []
            if len(self.state_events) < 24:
                self.state_events.append([self.frame,value])
        return super().__setitem__(address,value)


LABELS = Pending.program()[1]


class CPU(S.CPU):
    def step(self):
        m = self.memory
        if isinstance(m,Bus):
            tag = m.rawtags[(self.pc-0x8000)//8192] if self.pc >= 0x8000 else -1
            m.access_point = (tag,self.pc)
            if tag == 1 and self.pc == 0xBA63 and m.fault:
                # add518b7 rebases the older9e7 coroutine header. Its actual
                # PutByte branches on BACE; it is not the later91/C9 writer.
                assert bytes(m.ram[1][0x1A63:0x1A6C]) == bytes.fromhex('aecebad0029103d103')
                phase = m.ram[1][0x1ACE]
                assert phase in (0,1)
                target = m[3]+256*m[4]
                if (phase,m.rawtags[2],target) == m.fault:
                    self.a ^= 1
                    m.consumed = True
                    m.fault = None
            if tag == 1 and self.pc == LABELS['Complete']:
                m.completions += 1
                if m.consumed and not self.p&1:
                    m.failure = dict(frame=m.frame,PC=self.pc,carry=0,job_before=m.ram[1][0x1FCB])
            if tag == 1 and self.pc == LABELS['Resume']:
                m.resumes += 1
                if m.failure:
                    m.stale = dict(frame=m.frame,job=m.ram[1][0x1FCB],
                        headers=[m.ram[bank][0x1FE0] for bank in (1,2,3)])
                    raise StopStale(m.stale)
        try:
            return super().step()
        finally:
            if isinstance(m,Bus):
                m.access_point = None


@contextmanager
def context():
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),\
            patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
            patch.object(T.B.Profile,'normal_nmi',S.Profile.normal_nmi):
        yield


def step(m):
    m.frame += 1
    Driver.B.main_step(m,0,Driver.E.Cold())


def menu_start(image,name):
    # Keep the existing genuine MenuResolve/Select/Start path and stop before
    # its Main loop. No stack bytes, PC returnwords or private contexts change.
    text = inspect.getsource(Driver.start)
    assert text.count('    for _ in range(300):') == 1
    text = text.split('    for _ in range(300):',1)[0]+'    return memory\n'
    scope = dict(vars(Driver))
    exec(compile(text,__file__+'::menu-start','exec'),scope)
    m = scope['start'](image,name)
    m.frame = 0
    for _ in range(80):
        step(m)
        if m.ram[1][0x1FCB] == 1:
            assert m.jay_active
            return m
    raise AssertionError(('No real pending cold job',name,H(image),m.ram[1][0x1FCB],m.state_events))


def headers(m):
    return [bytes(m.ram[bank][0x1FE0:0x1FF0]).hex() for bank in (1,2,3)]


def ready(m,cookie):
    for _ in range(650):
        step(m)
        if tuple(N.get(m,key) for key in ('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position')) == (1,3,8,176):
            assert all(bytes(m.ram[b][0x1FE0:0x1FF0]) == cookie for b in (1,2,3)), headers(m)
            return
    raise AssertionError(('Retry did not reach stage',m.ram[1][0x1FCB],headers(m)))


def run_case(seed,spec,fixed,cookie,retry):
    m = N.fork(seed)
    m.fault = tuple(spec)
    m.consumed = False
    m.failure = m.stale = None
    m.state_events = []
    begin = m.frame
    for _ in range(400):
        step(m)
        if m.failure:
            break
    else:
        raise AssertionError(('Fault failed to reach rejection',spec,m.fault))
    assert m.consumed and m.fault is None
    assert all(m.ram[bank][0x1FE0] == 0 for bank in (1,2,3)), headers(m)
    state = m.ram[1][0x1FCB]
    assert state == (0 if fixed else 1), (fixed,state)
    failed = dict(frames=m.frame-begin,job=state,headers=headers(m),failure=m.failure)
    try:
        for _ in range(16):
            step(m)
    except StopStale:
        assert not fixed
    if fixed:
        assert not m.stale
    row = dict(fixed=fixed,fault_consumed=True,failed=failed,stale_resume=m.stale,
               completion_job_states=m.state_events,key_reads=m.key_reads,
               after_16_updates=dict(job=m.ram[1][0x1FCB],resumes=m.resumes,
                   modes=[N.get(m,key) for key in ('OperMode','OperMode_Task','ScreenRoutineTask','GameEngineSubroutine')]))
    if fixed and retry:
        before = m.frame
        # Call the real public ContinueGame routine. It resets the ordinary
        # level modes; ensuing Main creates the genuine scene/descriptor frame.
        m.failure = None
        m.consumed = False
        N.invoke(m,'NativeRareContinueGame')
        ready(m,cookie)
        row['retry'] = dict(frames=m.frame-before,headers=headers(m),job=m.ram[1][0x1FCB],
                            genuine_public_ContinueGame_then_Main=True)
        row['key_reads_after_retry'] = m.key_reads
    return row,m


def run(args):
    raw = ROM.read_bytes()
    assert H(raw) == PIN
    image = Portrait.compose(raw)
    assert H(image) == PRIVATE
    fixed = compose(raw,True)
    old_core,old_labels,old_front,old_fl,fit = Pending.program()
    assembler = Pending.Mount.assemble
    def local(text,*a,**kw):
        return assembler(fix_source(text),*a,**kw)
    with patch.object(Pending.Mount,'assemble',local):
        new_core,new_labels,new_front,new_fl,new_fit = Pending.program()
    assert {key for key in old_labels if old_labels[key] != new_labels[key]} == {'ReturnCold','ReturnInstruction'}
    assert old_fl == new_fl and len(old_core) == len(new_core)
    assert old_front == new_front and fit == new_fit
    start = old_labels['Complete']-Pending.Mount.CORE
    assert old_core[start:start+7] == bytes.fromhex('9005a9808dcbbf')
    assert new_core[start:start+8] == bytes.fromhex('adcbbf6a8dcbbf0a')
    packet = Portrait.current.packet.P
    Bus.original_key = packet.carrier(image)[64:80]
    cookies = [packet.carrier(code)[0x3A5:0x3B5] for code in (image,fixed)]
    path = args.output/'receipt.json'
    result = json.loads(path.read_text()) if path.exists() else dict(rows=[])
    result.update(passed=False,source_only=True,native_qualified=False,installable=False,
        parent_SHA256=H(raw),private_parent_SHA256=H(image),isolated_fixed_SHA256=H(fixed),
        fix=dict(original='9005a9808dcbbf',replacement='adcbbf6a8dcbbf0a',
                 initial_pending_marker='INC BFCB instead of DEC;2->3 then Complete yields1',
                 one_byte_funding='LDA#2;JMP B9E1 replaces LDA#2;JSR B9E1;RTS',
                 changed_labels={key:[old_labels[key],new_labels[key]] for key in old_labels if old_labels[key]!=new_labels[key]},
                 core_and_front_sizes=fit),
        phase_contract=dict(PC=0xBA63,bytes='aecebad0029103d103',phase='RAM1:BACE;0write/1verify',
                            installed_91_C9_SMC_writer_not_in_this_private_header=True),ROM_files=0,Mesen=False)
    def save():
        result['source_SHA256'] = H(Path(__file__).read_bytes())
        args.output.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(result,indent=2)+'\n')
    save()
    try:
        with context():
            for name in ('JAY MCCRAY','STEVE HERMANN'):
                specs = [(phase,bank,addr) for phase in (0,1)
                         for bank,addr in ((2,0xC100),(2,0xC1EE),(2,0xC500),(3,0xDF1F))]
                todo = [spec for spec in specs if not any(r['name']==name and r['fault']==list(spec) for r in result['rows'])]
                if not todo:
                    continue
                seeds = [menu_start(code,name) for code in (image,fixed)]
                for spec in todo:
                    pair = [run_case(seed,spec,bool(i),cookies[i],True) for i,seed in enumerate(seeds)]
                    result['rows'].append(dict(name=name,fault=spec,parent=pair[0][0],fixed=pair[1][0]))
                    save()
                    print('COOPERATIVE_FAULT',name,spec,'parentjob',pair[0][0]['failed']['job'],
                          'stale',bool(pair[0][0]['stale_resume']),'fixed retry passed',flush=True)
                    if args.limit and len(result['rows']) >= args.limit:
                        return result
        result['passed'] = len(result['rows']) == 16
        result['remaining'] = ['Foreign-owner and warm/repeated-life source paths',
            'Interrupt/failure ABI and native timing/rendering qualification']
        save()
        return result
    except BaseException as error:
        result['failure'] = dict(error=repr(error),traceback=traceback.format_exc())
        save()
        raise
    finally:
        assert ROM.read_bytes() == raw


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--limit',type=int,default=0)
    run(parser.parse_args())
