"""Scan current Census names for illegal execution or bounded Main failures.

Uses the existing logical cold-menu/NMI controller model. No ROM, game state,
terrain, position, readiness flag, receipt or emulator output is written.
The usual factory creates fresh memory; navigation/Select/Start then use the
compiled menu input handler. This is not native timing or 1-1 certification.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
from unittest.mock import patch

import check_mike_draw_return_1130 as Q

P,N,W,B = Q.P,Q.N,Q.W,Q.B
ROOT = Path(__file__).resolve().parents[2]
FLYERS = frozenset(('VIC VIPER','OCTOPUS','TWINBEE','PENTAROU'))
SELECTORS = frozenset(('MacVariant','RcVariant','RlVariant','M3Variant','VvVariant',
    'CdVariant','Z2Variant','MarioVariant','BillVariant','RdVariant','IcVariant',
    'TnVariant','Cv3Variant','KbVariant','DarkwingVariant','ProtoVariant',
    'PitVariant','FfVariant','S2Variant','X5MenuVariants','FmAlts'))
TRANSIENT_VARIANT_FIELDS = frozenset(('RcSavedVariant','SoundTestSavedVariantValue',
    'SoundTestSavedVariantHi','SoundTestSavedVariantLo','SoundTestVariantActive',
    'M3PaletteVariant','Cv3HudVariant','Cv3PickupVariant','Cv3ActiveVariant'))
GETSU_CONFIRM = bytes.fromhex('0848e005d00cade75fc904d005a92a8d026068284c6fb4')


class ReadinessBound(AssertionError):
    pass


class MainBound(AssertionError):
    def __init__(self, report):
        self.report = report
        super().__init__(report)


class TrackingStrict(Q.Strict):
    last = None

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        TrackingStrict.last = self

    def step(self):
        TrackingStrict.last = self
        return super().step()


def snapshot(memory):
    return dict(mode=N.get(memory,'OperMode'),task=N.get(memory,'OperMode_Task'),
        engine=N.get(memory,'GameEngineSubroutine'),
        x=N.get(memory,'Player_X_Position')+256*N.get(memory,'Player_PageLoc'),
        y=N.get(memory,'Player_Y_Position'),state=N.get(memory,'Player_State'),
        lives=N.get(memory,'NumberofLives'),raw=N.get(memory,'SelectedCharacter'),
        maps=list(memory.rawtags))


def failure_cpu(cpu):
    if cpu is None:
        return None
    memory = cpu.memory
    tag = memory.rawtags[(cpu.pc-0x8000)//8192] if cpu.pc>=0x8000 else -1
    return dict(logical_tag=tag,physical_PRG=(tag&127) if tag>=128 else None,
        pc=cpu.pc,SP=cpu.sp,opcode=memory[cpu.pc],AXYP=[cpu.a,cpu.x,cpu.y,cpu.p],
        previous=list(cpu.recent),maps=list(memory.rawtags),
        live_stack=Q.peek(memory,0x101+cpu.sp,0x200).hex(),
        SMC=Q.peek(memory,0x15A,0x17B).hex(),state=snapshot(memory))


class CompleteMain:
    def run(self,cpu,stop):
        for _ in range(2500000):
            if (cpu.pc,cpu.sp)==stop:
                self.end=(cpu.pc,cpu.sp)
                return
            cpu.step()
        raise MainBound(failure_cpu(cpu))


def identity(memory,contract,*,menu=False):
    owner=contract['menu_raw'] if menu else contract['backend_raw']
    assert N.get(memory,'SelectedCharacter')==owner,('Raw identity',snapshot(memory))
    for name,(address,value) in contract['selectors'].items():
        assert memory[address]==value,('Alternate identity',name,hex(address),
            value,memory[address],snapshot(memory))
    if contract['prototype'] is not None:
        assert memory[0x730B]&0x60==contract['prototype'],('Mike/Jay/Steve identity',snapshot(memory))


def identity_contract(memory,row):
    assert N.get(memory,'SelectedCharacter')==row['raw']
    bundle=memory.bundle
    for name,value in row['variants'].items():
        assert name in SELECTORS or name in TRANSIENT_VARIANT_FIELDS,('Unclassified Census variant',name)
        if name in SELECTORS:
            assert N.get(memory,name)==value,('Menu selector',name,value,N.get(memory,name))
    selectors={name:(W.address(bundle,name),N.get(memory,name)) for name in SELECTORS}
    backend=row['raw']
    if row['name']=='GETSU FUMA':
        assert row['slot']==5 and row['raw']==5 and selectors['Cv3Variant'][1]==4
        at=16+29*8192+(0xB97C&8191)
        assert bundle['raw'][at:at+len(GETSU_CONFIRM)]==GETSU_CONFIRM
        backend=42
    prototype={'MIKE JONES':0,'JAY MCCRAY':0x20,'STEVE HERMANN':0x40}.get(row['name'])
    return dict(menu_raw=row['raw'],backend_raw=backend,selectors=selectors,prototype=prototype)


def start(raw,row,progress):
    bundle=dict(W.Symbols.bundle(),raw=raw)
    progress['phase']='cold factory / initial menu'
    with patch.object(N,'Bus',W.ControllerBus):
        memory=P.O.UI.seed(bundle,0)
    assert N.get(memory,'CrossoverMenuIndex')==0
    progress['phase']='compiled menu navigation'
    for button in [4]*(row['slot']//8)+[1]*(row['slot']%8):
        P.O.UI.key(memory,button)
    assert N.get(memory,'CrossoverMenuIndex')==row['slot']
    progress['phase']='compiled Select cycle'
    for _ in range(row['cycle']):
        P.O.UI.key(memory,32)
    actual=P.O.UI.menu_name(memory)[0]
    assert actual==row['name'],('Decoded menu name',actual,row['name'])
    contract=identity_contract(memory,row)
    identity(memory,contract,menu=True)
    progress['phase']='compiled Start'
    begin=P.O.UI.key(memory,16)
    assert N.get(memory,'CrossoverMenuState')==0
    progress['phase']='normal native Start continuation'
    N.invoke(memory,'NativeRareGameMenuRoutineCore::ChkContinue',
        a=begin['A'],x=begin['X'],y=begin['Y'],p=begin['P'])
    N.invoke(memory,'PauseRoutine',a=0)
    flying=row['raw']==18 and row['name'] in FLYERS
    if row['raw']==18:
        assert flying,('Unclassified flying roster entry',row)
    first_gameplay=None
    for age in range(300):
        identity(memory,contract)
        state=snapshot(memory)
        gameplay=(state['mode'],state['task'],state['engine'])==(1,3,8)
        if gameplay and first_gameplay is None:
            first_gameplay=dict(update=age,state=state)
        if gameplay and (flying or state['y']==176):
            break
        progress['phase']='constructor readiness Main '+str(age)
        B.main_step(memory,0,CompleteMain())
    else:
        raise ReadinessBound(dict(first_gameplay=first_gameplay,terminal=snapshot(memory),
            expected='mode1/task3/engine8 plus identity'+(' (source flying owner18)' if flying else '/Y176')))
    ready=snapshot(memory)
    ready_update=age
    for age in range(4):
        progress['phase']='constructor settled Main '+str(age)
        B.main_step(memory,0,CompleteMain())
        identity(memory,contract)
    return memory,contract,dict(menu_navigation_from_slot0=True,Select=row['cycle'],Start=True,
        readiness_updates=ready_update,
        first_gameplay=first_gameplay,ready=ready,warm_Main=4,
        readiness='source flight: mode1/task3/engine8 plus identity' if flying else
                  'mode1/task3/engine8/Y176 plus identity',
        no_position_or_readiness_RAM_override=True)


def scan(raw,offset=0,count=18):
    assert Q.C.H(raw)==Q.C.CANDIDATE,('Expected installed Mike-corrected parent',Q.C.H(raw))
    roster=P.Current.Cadence.Previous.roster(raw)
    assert len(roster)==101
    names=list(roster)[offset:offset+count]
    assert names and 1<=count<=20 and offset>=0
    rows,failures=[],[]
    beginning=time.monotonic()
    # Reuse the frozen strict contextmanager. Only the class binding inside
    # this isolated process is temporarily extended to retain bound context.
    with patch.object(Q,'Strict',TrackingStrict),Q.strict_opcodes():
        for name in names:
            row=roster[name]
            progress=dict(phase='begin')
            started=time.monotonic()
            record=dict(name=name,slot=row['slot'],cycle=row['cycle'],raw=row['raw'])
            try:
                memory,contract,readiness=start(raw,row,progress)
                record['constructor']=readiness
                record['identity']=contract
                samples=[]
                for phase,pad in (('idle',0),('Right',1),('A',128)):
                    progress['phase']='measured '+phase+' Main'
                    before=snapshot(memory)
                    cycles=B.main_step(memory,pad,CompleteMain())
                    identity(memory,contract)
                    samples.append(dict(phase=phase,pad=pad,Main_NMI_cycles=cycles,
                        before=before,after=snapshot(memory)))
                record.update(status='passed',Main=samples)
            except Q.FirstBad as error:
                issue=dict(name=name,phase=progress['phase'],category='first_bad_opcode',
                    first_bad=error.report)
                failures.append(issue)
                record.update(status=issue['category'],failure_index=len(failures)-1)
            except ReadinessBound as error:
                issue=dict(name=name,phase=progress['phase'],category='constructor_readiness',
                    detail=error.args[0],last_cpu=failure_cpu(TrackingStrict.last))
                failures.append(issue)
                record.update(status=issue['category'],failure_index=len(failures)-1)
            except MainBound as error:
                issue=dict(name=name,phase=progress['phase'],category='Main_instruction_bound',
                    last_cpu=error.report)
                failures.append(issue)
                record.update(status=issue['category'],failure_index=len(failures)-1)
            except Exception as error:
                issue=dict(name=name,phase=progress['phase'],category='model_or_constructor_assertion',
                    exception_type=type(error).__name__,detail=str(error),
                    last_cpu=failure_cpu(TrackingStrict.last))
                failures.append(issue)
                record.update(status=issue['category'],failure_index=len(failures)-1)
            record['seconds']=round(time.monotonic()-started,3)
            rows.append(record)
            print('ROSTER_STRICT_CASE '+json.dumps(dict(name=name,status=record['status'],
                phase=progress['phase'],seconds=record['seconds']),separators=(',',':')),flush=True)
    counts=Counter(row['status'] for row in rows)
    return dict(passed=not failures,ROM_SHA256=Q.C.H(raw),source_CPU_only=True,Mesen=False,
        roster_entries=101,offset=offset,requested_count=count,attempted=len(rows),
        names=names,status_counts=dict(counts),rows=rows,failures=failures,
        seconds=round(time.monotonic()-beginning,3),files_written=0,
        source_SHA256=Q.C.H(Path(__file__).read_bytes()),
        strict_checker_SHA256=Q.C.H(Path(Q.__file__).read_bytes()),
        identity_source_contract=dict(selectors=sorted(SELECTORS),
            excluded_cache_or_sound_panel_fields=sorted(TRANSIENT_VARIANT_FIELDS),
            GetSu='Exact native9D:B97C confirms menu raw5/Cv3Variant4 as backend42',
            GetSu_confirmation_bytes=GETSU_CONFIRM.hex(),
            sources={str(path.relative_to(ROOT)).replace('\\','/'):Q.C.H(path.read_bytes())
                for path in (ROOT/'src/cv3_state.inc',ROOT/'src/cv3_core.s',
                    ROOT/'src/smb3_mario_state.inc',ROOT/'src/smb3_mario_render.s',
                    ROOT/'src/river_city_state.inc',ROOT/'src/river_city_core.s',
                    ROOT/'src/sound_test.s',ROOT/'tools/audit/audit_getsu_frontend_1110.py')}),
        flyer_readiness_source=dict(raw=18,names=sorted(FLYERS),
            Vv_source_SHA256=Q.C.H((ROOT/'src/vic_adapter.s').read_bytes())),
        scope='Compiled menu/navigation/Select/Start, constructor readiness and three returned Main with normal logical NMI. Unsupported/KIL opcodes trapped before execution. No native timing, clear, physics, traversal or cosmetics certification.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--count',type=int,default=18)
    args=parser.parse_args()
    result=scan(args.parent.read_bytes(),args.offset,args.count)
    print('ROSTER_STRICT_AGGREGATE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
