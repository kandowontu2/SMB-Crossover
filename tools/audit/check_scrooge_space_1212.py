"""Retire exact old Parodius controls on87fc; in-memory poison and read traps.

One numeric receipt only. Ownership is for initialized registered source APIs,
not corrupt pointers, arbitrary synthesized map stores or stale save states.
"""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_pit_fast_1212 as C
import check_pit_shared_1212 as Shared
import check_parodius_retire_1212 as Retire
from verify_native_relocation import NesMPU

ROOT,H,off,T,N=C.ROOT,C.H,C.off,Shared.T,Shared.N
PIN='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
OUT=ROOT/'build/scrooge-space-1212/receipt.json'
SLOTS=((42,0xbcb9,0xbd7a),(103,0xb812,0xb958),
       (51,0xb400,0xb4cc),(51,0xb4d0,0xb54c))
NAMES=(*Shared.NAMES,'PIT','GB PIT','VIC VIPER','SCROOGE MCDUCK','CHIP','DALE','SMB3 LUIGI','RYGAR')
PHASES=tuple((f'{field}:{1<<bit}',{field:1<<bit,'EventMusicQueue'if field=='AreaMusicQueue'else'AreaMusicQueue':0})
    for field in('AreaMusicQueue','EventMusicQueue')for bit in range(8))+(
    ('reacquire',dict(AreaMusicQueue=1,EventMusicQueue=0)),
    ('SFX',dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1)),
    ('pause',dict(GamePauseStatus=1,PauseSoundQueue=1)),
    ('paused_queue',dict(AreaMusicQueue=4,EventMusicQueue=4)),
    ('resume',dict(GamePauseStatus=0,PauseSoundQueue=2)),
    ('release',dict(SelectedCharacter=0,AreaMusicQueue=1,EventMusicQueue=0)))


def spans():return tuple((off(b,a),off(b,z-1)+1)for b,a,z in SLOTS)


def preimages():
    p=Retire.Old.V3.program()
    return (bytes(p['universal']['images']['OM24_UNIVERSAL_AUDIO']),
            bytes(p['helpers']['images']['OM24_PRE']),
            bytes(p['helpers']['images']['OM24_STATUS']),
            bytes(p['helpers']['images']['OM24_RESETS']))


def preimage(bank,pc,n):
    """Exact old control bytes from frozen source, independent of Downloads."""
    for (b,lo,hi),blob in zip(SLOTS,preimages()):
        if bank==b and lo<=pc<pc+n<=hi:return blob[pc-lo:pc-lo+n]
    raise AssertionError(('Outside exact retired source code',bank,pc,n))


def physical(m,address):
    if not 0x8000<=address<=0xffff:return None
    tag=m.rawtags[(address-0x8000)//8192]
    return off(tag&127,address)if tag&128 else None


def forbidden(at):return at is not None and any(a<=at<z for a,z in spans())


ALIASES={bank:tuple((lo&8191,hi&8191)for b,lo,hi in SLOTS if b==bank)
         for bank in{b for b,lo,hi in SLOTS}}


def protected(m,address):
    if address<0x8000:return False
    tag=m.rawtags[(address-0x8000)//8192]
    limits=ALIASES.get(tag&127)if tag&128 else None
    return bool(limits)and any(lo<=address&8191<hi for lo,hi in limits)


class Bus(T.AuditBus):
    reads=0
    def __getitem__(self,address):
        if isinstance(address,int):
            assert not protected(self,address),('Retired control read',
                getattr(self,'space_reader',None),address,physical(self,address))
            if address>=0x8000:type(self).reads+=1
        return super().__getitem__(address)


class CPU(Shared.CPU):
    def step(self):
        m=self.memory;m.space_reader=T.point(self)
        assert not protected(m,self.pc),('Retired control fetch',T.point(self))
        return super().step()


def layout(raw):
    rows=[];poison=bytearray(raw)
    for (bank,lo,hi),blob in zip(SLOTS,preimages()):
        a,z=off(bank,lo),off(bank,hi-1)+1
        assert len(blob)==hi-lo and raw[a:z]==blob
        poison[a:z]=b'\0'*(z-a)
        rows.append(dict(bank=bank,A=[lo,hi],C=[lo+8192,hi+8192],file=[a,z],bytes=z-a,SHA256=H(blob)))
    assert [r['bytes']for r in rows]==[193,326,204,124]and sum(r['bytes']for r in rows)==847
    image=bytes(poison);authority=C.Joint.authority();records=[]
    for r in authority['packing']['placements']:
        a,z=r['new_span'];assert raw[a:z]==image[a:z]and H(raw[a:z])==r['SHA256']
        assert not any(max(a,b)<min(z,y)for b,y in spans())
        records.append(dict(id=r['id'],file=[a,z],bytes=z-a,SHA256=r['SHA256']))
    live60=next(r for r in records if r['id']==60)
    assert live60['file'][0]==off(42,0xbd7a)and live60['bytes']==621
    gap=raw[off(51,0xb4cc):off(51,0xb4d0)]
    assert image[off(51,0xb4cc):off(51,0xb4d0)]==gap
    return image,dict(passed=True,rows=rows,new_retired_bytes=847,
        preferred_no_A51_bytes=519,preferred_single_span_bytes=326,
        A51_new_code_bytes=328,A51_existing_free=[0xb4cc,0xb4cf],A51_existing_free_bytes=3,
        A51_excluded_guard=[0xb4cf,0xb4d0],A51_gap4_SHA256=H(gap),
        A42_live60=live60,all54_live_payloads_literal=True,records=records,
        A103_next_live_root=[0xb958,0xbf82],A103_prefix_guard_preserved=0xb811,
        no_duplicate_existing_free_credit=True,poison_probe_SHA256=H(image))


class GateBus(list):
    def __init__(self,raw):super().__init__([0]*65536);self.raw=raw;self.A=0xd7
    def __getitem__(self,at):
        if isinstance(at,int):
            if 0xc000<=at<0xe000:return self.raw[off(38,at)]
            if 0xa000<=at<0xc000:return self.raw[off(self.A&127,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,v):
        if at==0x5115:self.A=v
        return list.__setitem__(self,at,v)


def roots(raw):
    p=C.program();old=Retire.Old;u=Retire.Old.V3.program()
    assert raw[off(38,0xdfe8):off(38,0xdfe8)+23]==C.Base.Gate.NEW
    cases=0;m=GateBus(raw)
    for owner in range(256):
        for flags in range(256):
            list.__setitem__(m,0x6002,owner);m.A=0xd7
            c=NesMPU(memory=m,pc=0xdfe8);c.a,c.x,c.y,c.p,c.sp=0xa5,37,91,flags,224
            for _ in range(12):
                if c.pc in(0xbe60,0x99fe):break
                c.step()
            else:raise AssertionError('Finite resident bound')
            assert(c.pc,m.A)==((0xbe60,0xe6)if owner in(6,18)else(0x99fe,0xd7))
            assert(c.x,c.y,c.sp)==(37,91,224);cases+=1
    # Both other old external roots were in the private E43 view. The
    # literal old reset/browser residents were never mounted; authenticate
    # their original source instead of calling dead proposed helper labels.
    ed=C.Joint.program()['ed']['images']['JED']
    for b in(43,109,110):assert raw[off(b,0xed0a):off(b,0xed0a)+len(ed)]==ed
    assert raw[off(43,0xf061):off(43,0xf06f)]==b'\xa9\xe6\x8d\x15\x51\x4c'+p['symbols']['JUniversal'].to_bytes(2,'little')+bytes.fromhex('20eca44ccef0')
    unmounted=[]
    for name in('OM24_RESET_RESIDENT','OM24_SOUND_RESIDENT'):
        b,pc,before=old.V3.V2.Old.HOOKS[name]
        assert raw[off(b,pc):off(b,pc)+len(before)]==before
        after=u['helpers']['images'][name];assert before!=after
        unmounted.append(dict(name=name,bank=b,PC=pc,bytes=len(before),SHA256=H(before)))
    assert not any(r['op']in('JSR','JMP')and r.get('operand') in(0xbd30,0xb812,0xb400,0xb4d0)
        for r in p['a']['instructions'])
    return dict(passed=True,all256_raw_and256_P_resident_cases=cases,
        resident_only_raw6_18_map_A102=True,old_C38_to_A42_pre_root_removed=True,
        E43_ED_status_now_current_A102=True,E43_F061_universal_maps_A102=True,
        old_reset_and_browser_proposed_residents_never_mounted=unmounted,
        no_new_A102_direct_entry_to_four_old_helpers=True,
        scope='Three mounted old external roots replaced. Remaining old helpers reference only one another and old player. No arbitrary raw opcode or synthesized far-pointer execution claim.')


def tick_pair(pair,label,fields=None):
    for m in pair:
        if fields:N.put(m,**fields)
    cpus=[Shared.full(m)for m in pair]
    T.equal(*pair,label,[T.regs(c)for c in cpus])
    assert cpus[0].processorCycles==cpus[1].processorCycles
    return cpus


def family(raw,image,name):
    pair=[T.Q.P.start(code,name)for code in(raw,image)]
    T.equal(*pair,(name,'actual cold/menu/Start'),[m.joint_last_Main for m in pair])
    minimum=255;loans=0
    for phase,fields in PHASES:
        cpus=tick_pair(pair,(name,phase),fields)
        minimum=min(minimum,cpus[1].shared_summary['minimum_SP'])
        loans+=cpus[1].shared_summary['Parodius_exact19_loans']
    return dict(passed=True,name=name,NMI_pairs=len(PHASES),actual_cold_menu_Start=True,
        all_nonstack_RAM_private_WRAM_ordered_hardware_exact=True,all33_SMC_live_stack_exact=True,
        cycles_exact=True,minimum_SP=minimum,Parodius_exact19_loans=loans,retired_reads_or_fetches=0)


def menus(raw,image):
    pair=[T.Q.P.start(code,'MARIO')for code in(raw,image)];count=0
    for row in range(42):
        for kind in(0,1):
            # Both actual registered Play and Stop paths, including variant
            # restoration, run through unchanged control code on both images.
            for m in pair:
                N.put(m,CrossoverMenuState=8,SoundTestHero=row,SoundTestKind=kind,
                    SoundTestIndex=0,SoundTestPlaying=0,CrossoverMenuPressed=128,
                    VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0)
                N.invoke(m,'SoundTestInput')
            tick_pair(pair,('menu',row,kind,'Play'))
            for m in pair:
                N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);N.invoke(m,'SoundTestInput')
            tick_pair(pair,('menu',row,kind,'Stop'));count+=1
    return dict(passed=True,registered_rows=42,music_and_SFX_Play_Stop_pairs=count,NMI_pairs=count*2,
        retired_reads_or_fetches=0,complete_state_ordered_hardware_cycles_SMC_stack_exact=True)


def main():
    q=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,stages={},families=[])
    if OUT.exists():
        q=json.loads(OUT.read_bytes());assert q['input_SHA256']==PIN
        own=Path(__file__).relative_to(ROOT).as_posix()
        assert all(p==own or H((ROOT/p).read_bytes())==v for p,v in q['bindings'].items())
        if q['bindings'][own]!=H(Path(__file__).read_bytes()):
            q.setdefault('observer_revisions',[]).append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=q.get('failure'),
                reason='Owned observer revision only: use retained ED source, cache exact span comparisons, and use actual VIC VIPER roster label. No candidate or completed-stage change.'))
        q['passed']=False;q.pop('failure',None)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=C.ROM.read_bytes();assert H(raw)==PIN
        image,funding=layout(raw);q.update(input_SHA256=PIN,poison_SHA256=H(image),funding=funding)
        paths=[Path(__file__),Path(C.__file__),Path(C.Base.__file__),Path(Shared.__file__),Path(Retire.__file__),
            Path(Retire.Old.V3.__file__),ROOT/'docs/qa/scrooge-native-music-1212.json']
        q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
        if 'roots'not in q['stages']:q['stages']['roots']=roots(raw);save();print('SCROOGE_SPACE_ROOTS_PASS',flush=True)
        if 'directories'not in q['stages']:q['stages']['directories']=Retire.directories(raw,image);save();print('SCROOGE_SPACE_DIRECTORIES_PASS',flush=True)
        q['stages']['IRQ']=Shared.IRQ.fixed(raw,image)
        assert raw[off(49,0x8000):off(49,0x8044)]==image[off(49,0x8000):off(49,0x8044)]==raw[off(126,0x8000):off(126,0x8044)]
        assert raw[off(43,0xf140):off(43,0xf641)]==image[off(43,0xf140):off(43,0xf641)]
        q['stages']['IRQ'].update(Darkwing_lower49_clone_literal=True,Parodius_DMC1281_literal=True)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.W,'ControllerBus',Bus))
            stack.enter_context(patch.object(N,'NesMPU',CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi));stack.enter_context(patch.object(Shared,'CPU',CPU))
            for name in NAMES:
                if any(r['name']==name for r in q['families']):continue
                q['families'].append(family(raw,image,name));save();print('SCROOGE_SPACE_FAMILY_PASS',name,flush=True)
            if 'menus'not in q['stages']:q['stages']['menus']=menus(raw,image);save();print('SCROOGE_SPACE_MENUS_PASS',flush=True)
        assert all(H((ROOT/p).read_bytes())==v for p,v in q['bindings'].items())
        q.update(passed=True,bindings_unchanged=True,observed_ROM_reads=Bus.reads,retired_fetch_or_data_reads=0,
            retirement_granted_for_registered_initialized_APIs=True,
            conditions=['Retain all54 encoded records and66 root triplets; A42 BD7A is live60, A103 B958 begins live55.',
                'Keep A51 B4CF guard and do not double count the existing B4CC..B4CF three-byte pool.',
                'Never alter physical126/49 IRQ copies, E vectors, live Parodius sample/writer or driver data.',
                'New A/C execution still needs its own bank publication, loan, IRQ-cut and native timing qualification.',
                'Arbitrary corrupted cursors, synthesized mapper stores and pre-retirement save states are outside this ownership contract.'])
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save();print('SCROOGE_SPACE_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
