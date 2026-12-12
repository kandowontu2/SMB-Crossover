"""Root-owned original Kirby/SMB3 music observations, with controller input.

Uses the existing two-file queue and compact stdout receipts. No captures or
automatic installation. Source intents are observed before the shared mixer;
physical APU writes and actual native lag remain separately recorded.
"""
import argparse
import importlib
import json
from pathlib import Path
import re

import port_kirby_original_music_v4_1211 as Kirby
import component_smb3_dictionary_music_1211 as Smb3
import run_music_current_native_1204 as Base

ROOT = Kirby.ROOT
OUT = ROOT/'build/kirby-smb3-music-native-1211/receipt.json'
NAMES = ('KIRBY', 'META KNIGHT', 'SMB3 MARIO', 'SMB3 LUIGI',
         'SMB3 TOAD', 'SMB3 PEACH', 'SMB3 BOWSER')


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new, 1)


def controller(image, row, component):
    p = component.program()
    # The base observer checks the old mirrors' vectors. The additional
    # source-funded E views must have exactly the same actual NMI target.
    text = Base.controller(image, row, component.H(image))
    vectors = [int.from_bytes(image[16+b*8192+0x1ffa:16+b*8192+0x1ffc], 'little')
               for b in (43, 109, 110, 119, 120, 125, 127)]
    assert len(set(vectors)) == 1
    text = once(text,
        'if bank~=43 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end',
        'if bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end')
    symbols = p['symbols']
    from check_shared_empty_sfx_mix_1202 import W as NativeSymbols
    irq_pc=NativeSymbols.address(NativeSymbols.Symbols.bundle(),'IrqScrollSplit')
    cfg = dict(entries=[dict(pc=symbols[label], kind=kind) for label, kind in (
        ('KCallInit', 'kirby_init'), ('KCallPlay', 'kirby_play'),
        ('B323Start', 'smb3_start'), ('B323Tick', 'smb3_tick'))],
        return_pc=symbols['JCoreReturn'],
        kirby_zp=list(Kirby.V1.ZP.values()),
        writers=[dict(pc=symbols[label], address=address, indexed=indexed)
                 for label, address, indexed in (
                     ('JWrite0X', 0x4000, True), ('JWrite4X', 0x4004, True),
                     ('JWrite8X', 0x4008, True), ('JWriteCX', 0x400c, True),
                     ('JWrite10', 0x4010, False), ('JWrite12', 0x4012, False),
                     ('JWrite13', 0x4013, False), ('JWrite15', 0x4015, False),
                     ('JWrite17', 0x4017, False))],
        b3_writer=symbols['B323WriteApu'], b3_sample=symbols['JSelectSample'],irq_pc=irq_pc,
        status_result_pc=symbols['K823F'])
    lua = Base.O.G.Current.Cadence.Previous.Timing.value(cfg)
    extra = r'''
local JC=@@CONFIG@@
local function jointPhysical(pc,bank)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesPrgRom and q.address//8192==bank
end
emu.addMemoryCallback(guarded(function()
 if not audio or not audio.active then return end
 local line=emu.getState()['ppu.scanline']
 local key=tostring(line);joint.irq_lines[key]=(joint.irq_lines[key]or 0)+1
 joint.irq_calls=joint.irq_calls+1
end),emu.callbackType.exec,JC.irq_pc)
for _,entry in ipairs(JC.entries)do
 emu.addMemoryCallback(guarded(function()
  if not jointPhysical(entry.pc,108)then return end
  assert(not joint.pending,'No overlapping original music calls')
  local s=emu.getState()
  local q={kind=entry.kind,regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},
   owner=r(0x6f37),family=r(0x727d),events={},status_reads={},semantic_status_reads={},begin=s['cpu.cycleCount']}
  joint.calls[#joint.calls+1]=q;joint.pending=q
  assert(#joint.calls<=384,'Bounded original music calls')
 end),emu.callbackType.exec,entry.pc)
end
for _,writer in ipairs(JC.writers)do
 emu.addMemoryCallback(guarded(function()
  local q=joint.pending
  if not q or not q.kind:find('kirby',1,true)or not jointPhysical(writer.pc,108)then return end
  local s=emu.getState();local offset=writer.indexed and s['cpu.x']or 0
  assert(not writer.indexed or offset<=3,'Original source channel offset')
  q.events[#q.events+1]={writer.address+offset,s['cpu.a']}
 end),emu.callbackType.exec,writer.pc)
end
emu.addMemoryCallback(guarded(function()
 local q=joint.pending
 if not q or not q.kind:find('smb3',1,true)or not jointPhysical(JC.b3_writer,108)then return end
 local s=emu.getState();assert(s['cpu.x']<=0x17,'Original SMB3 register index')
 q.events[#q.events+1]={0x4000+s['cpu.x'],s['cpu.a']}
end),emu.callbackType.exec,JC.b3_writer)
emu.addMemoryCallback(guarded(function()
 local q=joint.pending
 if not q or not q.kind:find('smb3',1,true)or not jointPhysical(JC.b3_sample,108)then return end
 local s=emu.getState();q.events[#q.events+1]={0x401b,s['cpu.a']}
end),emu.callbackType.exec,JC.b3_sample)
emu.addMemoryCallback(guarded(function(address,value)
 local q=joint.pending
 if q and q.kind:find('kirby',1,true)then q.status_reads[#q.status_reads+1]=value end
end),emu.callbackType.read,0x4015)
emu.addMemoryCallback(guarded(function()
 local q=joint.pending
 if not q or not q.kind:find('kirby',1,true)or not jointPhysical(JC.status_result_pc,108)then return end
 q.semantic_status_reads[#q.semantic_status_reads+1]=emu.getState()['cpu.a']
 assert(#q.semantic_status_reads==1,'Sole original status instruction completed once')
end),emu.callbackType.exec,JC.status_result_pc)
emu.addMemoryCallback(guarded(function()
 if not jointPhysical(JC.return_pc,109)and not jointPhysical(JC.return_pc,110)then return end
 local q=joint.pending
 if not q then return end
 if q.kind:find('kirby',1,true)then
  q.zp={};q.ram={};q.maps={}
  for _,at in ipairs(JC.kirby_zp)do q.zp[#q.zp+1]=r(at)end
  for at=0x7600,0x77ff do q.ram[#q.ram+1]=r(at)end
  for at=0x7400,0x7407 do q.maps[#q.maps+1]=r(at)end
 end
 q.cycles=emu.getState()['cpu.cycleCount']-q.begin;q.begin=nil
 joint.pending=nil
end),emu.callbackType.exec,JC.return_pc)
'''.replace('@@CONFIG@@', lua)
    text = once(text, 'local function finish(ok,why)',
                'local joint={calls={},pending=nil,irq_lines={},irq_calls=0}\nlocal function finish(ok,why)')
    text = once(text, 'audio=audio,phases=phases,',
                'audio=audio,joint=joint,phases=phases,')
    text = once(text, 'local function frames(n)', extra+'\nlocal function frames(n)')
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def empty_array(value):
    return [] if value == {} else value


def original_kirby_call(cpu, entry, a, flags):
    """Execute the NSF with the actual host input I bit, without masking it."""
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=flags;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[]
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        assert Kirby.V2.MPU.disassemble[m[cpu.pc]][0] not in ('BRK','???'),hex(cpu.pc)
        cpu.step()
    else:raise AssertionError('Original Kirby native replay bound')
    assert cpu.sp==255 and not m.bad_writes


def menu_controller(image, component):
    import run_sound_menu_current_1130 as Menu
    roster=Base.O.G.Current.Cadence.Previous.roster(image)
    opening=controller(image,roster['KIRBY'],component)
    start=opening.index('local JC=')
    stop=opening.index('local function frames(n)',start)
    extra=opening[start:stop]
    extra=once(extra,'owner=r(0x6f37),family=r(0x727d),events={}',
        'owner=r(0x6f37),family=r(0x727d),hero=r(L.SoundTestHero),events={}')
    extra=once(extra,"assert(#joint.calls<=384,'Bounded original music calls')",
        "assert(#joint.calls<=2048,'Bounded original music calls')")
    extra=re.sub(r'\br\(', 'jointRead(', extra)
    extra='local function jointRead(address)return emu.read(address,emu.memType.nesDebug)end\n'+extra
    text=Menu.controller(image)
    text=once(text,'local function finish(ok,why)',
        'local joint={calls={},pending=nil,irq_lines={},irq_calls=0}\nlocal function finish(ok,why)')
    text=once(text,'characters=#results,results=results,captures=0,files_written=0',
        'joint=joint,characters=#results,results=results,captures=0,files_written=0')
    text=once(text,'local function wait(n)',extra+'\nlocal function wait(n)')
    Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def source_replay(calls):
    """Check original calls independently of the host's source checker."""
    raw, _ = Kirby.V1.source()
    count = writes = 0
    source = cpu = None
    b3_frames = b3_index = None
    inputs = Smb3.inputs()
    roles = Smb3.program()['roles']
    for row in calls:
        kind = row['kind']; actual = empty_array(row['events'])
        if kind.startswith('kirby'):
            if kind == 'kirby_init':
                source = Kirby.V2.SourceStatus(raw, 0)
                cpu = Kirby.NesMPU(memory=source)
            assert cpu is not None, 'Native original initialization required'
            statuses = empty_array(row['status_reads'])
            semantic=row.get('semantic_status_reads')
            if semantic is None:
                # The source-CPU recorder has no DMA bus replay: its one
                # observation is the actual original LDA result.
                assert len(statuses)<=1,('Unexpected modeled source read',kind,statuses)
                semantic=statuses
            else:
                semantic=empty_array(semantic)
                assert len(semantic)<=1
                assert len(statuses)<=4,'Bounded physical bus rereads retained'
                assert bool(semantic)==bool(statuses)
                if semantic:
                    assert semantic[0]==statuses[-1],('Actual post-LDA result',kind,statuses,semantic)
            source.status=semantic[0] if semantic else 0
            # Registered host entry uses the original NSF A/X/Y/P contract.
            assert row['regs'][1:3] == [0, 0]
            assert row['regs'][3] & 0xcf in (0,4)
            original_kirby_call(cpu, 0xffef if kind == 'kirby_init' else 0xff28,
                               row['regs'][0],row['regs'][3])
            assert actual == [list(v) for v in source.events], ('Native original Kirby APU intents', count)
            projected = []
            for at in Kirby.V1.ZP:
                value = list.__getitem__(source, at)
                projected.append(0x76 if at == 0x25 and value == 6 else value)
            assert row['zp'] == projected, ('Native original Kirby ZP', count)
            assert row['ram'] == list(list.__getitem__(source, slice(0x600, 0x800))), ('Native original Kirby RAM', count)
            assert row['maps'] == list(source.maps), ('Native original Kirby maps', count)
        elif kind == 'smb3_start':
            role = roles[row['regs'][1]]
            intro = next(v['plain'] for v in inputs[1] if v['role'] == role and v['kind'] == 'intro')
            loop = next(v['plain'] for v in inputs[1] if v['role'] == role and v['kind'] == 'loop')
            b3_frames = (Smb3.frames(intro), Smb3.frames(loop)); b3_index = 0
            assert not actual
        else:
            assert kind == 'smb3_tick' and b3_frames is not None
            intro, loop = b3_frames
            expected = intro[b3_index] if b3_index < len(intro) else loop[(b3_index-len(intro)) % len(loop)]
            assert actual == [list(v) for v in expected], ('Native original SMB3 commands', count, b3_index)
            b3_index += 1
        count += 1; writes += len(actual)
    assert count >= 32 and writes > 0
    return dict(passed=True,original_calls=count,ordered_source_intents=writes,
                scope='Observed real original calls and numeric Kirby state; SMB3 exact source command frames. Hardware mixer/DMC and lag are recorded separately.')


def validate_identity(calls, name):
    is_kirby = name in ('KIRBY','META KNIGHT')
    prefix, owner, family = ('kirby',0xf2,13) if is_kirby else ('smb3',0xf3,27 if name=='SMB3 BOWSER' else 17)
    assert calls and all(row['kind'].startswith(prefix) for row in calls), ('Actual soundtrack family', name)
    assert all((row['owner'],row['family']) == (owner,family) for row in calls), ('Actual native music ownership', name)
    if is_kirby:
        inits = [row for row in calls if row['kind']=='kirby_init']
        assert inits and inits[-1]['regs'][0] == (12 if name=='META KNIGHT' else 1), ('Actual ground tune', name)
        assert sum(row['kind']=='kirby_play' for row in calls) >= 32
    else:
        inits = [row for row in calls if row['kind']=='smb3_start']
        assert inits and inits[-1]['regs'][1] == Smb3.program()['roles'].index('normal'), ('Actual SMB3 ground tune', name)
        assert sum(row['kind']=='smb3_tick' for row in calls) >= 32


def baseline_check(path):
    q=json.loads(path.read_bytes())
    assert q['passed'] and q['mode']=='baseline'
    assert [row['name'] for row in q['cases']]==list(NAMES)
    image=Base.ROM.read_bytes();pin=Kirby.H(image)
    assert q['parent_SHA256']==q['candidate_SHA256']==pin
    roster=Base.O.G.Current.Cadence.Previous.roster(image)
    stats=[]
    for row in q['cases']:
        v=row['result']; receipt=v['receipt']
        assert v['passed'] and v['returncode']==0 and v['ROM_SHA256']==pin
        assert not v['images'] and not v['outputs_written']
        # Bind the bytes Mesen actually executed, independently of later
        # candidate-only additions to this Python orchestration module.
        text=Base.controller(image,roster[row['name']],pin)
        assert Kirby.H(text.encode())==v['script_SHA256'],('Exact recorded baseline controller',row['name'])
        assert receipt['measured_Main']==64
        stats.append(dict(name=row['name'],updates=64,lag_NMI=receipt['native_lag_NMI']))
    print('JOINT_NATIVE_BASELINES '+json.dumps(dict(passed=True,
        receipt_SHA256=Kirby.H(path.read_bytes()),all_actual_controller_bytes_exact=True,
        rows=stats,Mesen_rerun=False),separators=(',',':')),flush=True)


def self_test():
    """Exercise the oracle with real source CPU calls, never mock melodies."""
    raw, _ = Kirby.V1.source(); p = Kirby.program()
    kirby={}
    for flags in (0x20,0x24):
        source = Kirby.V2.SourceStatus(raw, 0); cpu = Kirby.NesMPU(memory=source)
        rows = []
        for tick in range(65):
            source.io_reads.clear()
            a = 1 if tick == 0 else 0
            original_kirby_call(cpu, 0xffef if tick == 0 else 0xff28, a, flags)
            rows.append(dict(kind='kirby_init' if tick == 0 else 'kirby_play',
                regs=[a,0,0,flags],events=[list(v) for v in source.events],
                status_reads=[0]*source.io_reads.get(0x4015,0),
                semantic_status_reads=[0]*source.io_reads.get(0x4015,0),
                zp=[0x76 if at == 0x25 and list.__getitem__(source,at) == 6
                    else list.__getitem__(source,at) for at in Kirby.V1.ZP],
                ram=list(list.__getitem__(source,slice(0x600,0x800))),maps=list(source.maps)))
        kirby[hex(flags)]=source_replay(rows)
    observed=next(row for row in rows if row['status_reads'])
    observed['status_reads'].append(0)
    source_replay(rows)
    observed['semantic_status_reads']=[16]
    try:source_replay(rows)
    except AssertionError:pass
    else:raise AssertionError('Incorrect post-LDA result was accepted')
    p = Smb3.program(); bus = Smb3.Bus(p,Smb3.inputs()[3]); cpu=Smb3.NesMPU(memory=bus)
    rows=[]
    for tick in range(65):
        Smb3.invoke(cpu,p['symbols']['B323Start' if tick == 0 else 'B323Tick'])
        rows.append(dict(kind='smb3_start' if tick == 0 else 'smb3_tick',
            regs=[0,0,0,0x24],events=[list(v) for v in bus.events]))
    smb3 = source_replay(rows)
    # Corrupt a genuine command and require the independent source oracle to
    # reject it, so a quiet/missing callback cannot appear to pass.
    changed = next(row for row in rows if row['events'])
    changed['events'][0][1] ^= 1
    try:
        source_replay(rows)
    except AssertionError:
        pass
    else:
        raise AssertionError('Corrupted native event was accepted')
    print('JOINT_NATIVE_ORACLE_SELF_TEST '+json.dumps(dict(passed=True,
        kirby=kirby,smb3=smb3,corrupted_command_rejected=True,
        physical_bus_reread_semantic_once=True,bad_semantic_result_rejected=True,
        Mesen=False,ROM_files=0,captures=0),separators=(',',':')),flush=True)


def prepare():
    C=importlib.import_module('compose_kirby_smb3_host_1211')
    raw=Base.ROM.read_bytes();image=C.compose(raw)
    assert C.inverse(image)==raw
    roster=Base.O.G.Current.Cadence.Previous.roster(raw)
    rows=[]
    for name in NAMES:
        text=controller(image,roster[name],C)
        rows.append(dict(name=name,bytes=len(text.encode()),SHA256=Kirby.H(text.encode())))
    text=menu_controller(image,C)
    rows.append(dict(name='AUDIO TEST',bytes=len(text.encode()),SHA256=Kirby.H(text.encode())))
    print('JOINT_NATIVE_CONTROLLERS '+json.dumps(dict(passed=True,
        candidate_SHA256=Kirby.H(image),controllers=rows,ROM_files=0,Mesen=False),separators=(',',':')),flush=True)


def run(mode, names, menu=False):
    installed = Base.ROM.read_bytes()
    if mode == 'baseline':
        import compose_mario_music_current_1211 as Prior
        assert Kirby.H(installed) == Prior.CANDIDATE
        raw = image = installed; C = None
        out = ROOT/'build/kirby-smb3-music-baseline-1211/receipt.json'
    else:
        C = importlib.import_module('compose_kirby_smb3_host_1211')
        composer_source=Path(C.__file__).read_bytes()
        raw, image = (installed, C.compose(installed)) if mode == 'candidate' else (C.inverse(installed), installed)
        assert C.H(raw) == C.PARENT and C.compose(raw) == image
        assert Path(C.__file__).read_bytes()==composer_source,'Composer changed during construction'
        out = ROOT/'build/kirby-smb3-music-menu-native-1211/receipt.json' if menu else OUT
    assert not menu or mode!='baseline'
    target, script = Base.SHARED/'candidate.nes', Base.SHARED/'controller.lua'
    assert set(Base.SHARED.iterdir()) == {target,script} and target.read_bytes() == installed
    previous = script.read_bytes(); guard = Base.check(Base.ROM)
    assert not guard['matching_patch_files']
    roster = Base.O.G.Current.Cadence.Previous.roster(raw)
    result = dict(passed=False,mode=mode,parent_SHA256=Kirby.H(raw),candidate_SHA256=Kirby.H(image),
                  cases=[],captures=0,Mesen=True,no_releases=True,diagnostic_only=True,delivery_qualified=False,
                  adapter_SHA256=Kirby.H(Path(__file__).read_bytes()),
                  composer_SHA256=Kirby.H(composer_source) if C else None)
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(result,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in ('AUDIO TEST',) if menu else names:
            script.write_bytes((menu_controller(image,C) if menu else controller(image,roster[name],C) if C else
                Base.controller(image,roster[name],Kirby.H(image))).encode())
            observed=Base.Native.run(script,Base.ROM if mode=='downloads'else target,
                Base.SHARED/'capture',Kirby.H(image),240 if menu else 120,long_no_capture=True)
            result['cases'].append(dict(name=name,result=observed));save()
            assert observed['passed'] and not observed['images'] and not observed['outputs_written']
            if C:
                calls=observed['receipt']['joint']['calls']
                if menu:
                    assert observed['receipt']['characters']==37
                    assert {v['hero'] for v in calls}=={21,22,27,28}
                    for hero,identity in ((21,'KIRBY'),(22,'META KNIGHT'),(27,'SMB3 MARIO'),(28,'SMB3 LUIGI')):
                        cohort=[v for v in calls if v['hero']==hero]
                        validate_identity(cohort,identity)
                        assert sum(v['kind'].endswith(('init','start')) for v in cohort)<=2,('Music Test repeatedly restarts',identity)
                else:validate_identity(calls,name)
            proof=source_replay(observed['receipt']['joint']['calls']) if C else dict(
                passed=True,scope='Unchanged installed native opening and actual lag baseline; no new-driver claim.')
            if C and not menu:
                proof['IRQ_calls']=observed['receipt']['joint']['irq_calls']
                proof['IRQ_scanlines']=observed['receipt']['joint']['irq_lines']
                assert proof['IRQ_calls']>0,'Actual gameplay split IRQ observed'
            result['cases'][-1]['original_source']=proof;save()
            print('KIRBY_SMB3_NATIVE '+json.dumps(dict(name=name,mode=mode,**proof,
                lag=observed['receipt'].get('native_lag_NMI')),separators=(',',':')),flush=True)
        result['passed']=True
    except BaseException as error:
        result['failure']=repr(error);raise
    finally:
        script.write_bytes(previous);target.write_bytes(installed);save()
        assert Base.ROM.read_bytes()==target.read_bytes()==installed
        assert Base.check(Base.ROM)==guard and set(Base.SHARED.iterdir())=={target,script}


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--self-test',action='store_true')
    ap.add_argument('--baseline-check',type=Path)
    ap.add_argument('--menu',action='store_true')
    ap.add_argument('--prepare',action='store_true')
    ap.add_argument('--mode',choices=('candidate','downloads','baseline'),default='candidate')
    ap.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES))
    args=ap.parse_args()
    if args.self_test:self_test()
    elif args.baseline_check:baseline_check(args.baseline_check)
    elif args.prepare:prepare()
    else:run(args.mode,args.names,args.menu)
