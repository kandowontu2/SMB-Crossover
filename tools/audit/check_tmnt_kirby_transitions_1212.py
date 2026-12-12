"""Current Kirby transition/first-read closure for conditional TMNT slots.

No music bytes, patch or lease is emitted. The full fresh source recurrence
has no read of an uninitialized persistent source-ZP byte. Actual current
A102 Init clears every source-work byte and maps before importing that ZP.
Cross-track interruptions execute the real host Init and E109 loan bridge.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json

import review_kirby_page8_reads_1211 as Review
import compose_scrooge_fast_1212 as Current

C, H, ROOT = Review.C, Review.H, Review.ROOT
OUT = ROOT / 'build/tmnt-kirby-transitions-1212/receipt.json'
FROZEN = ROOT / 'docs/qa/kirby-page8-read-review-1211.json'
RECENT = ROOT / 'docs/qa/tmnt-kirby-holes-1212.json'
CURRENT = '49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'
SLOTS = ((104,0xa000,0xa044),(104,0xab00,0xc000),(107,0xaa00,0xc000))
ALIASES = set(C.Kirby.V1.ZP.values())
WORK = set(range(0x7600,0x7800))
PRIVATE = ALIASES | WORK


def slot(bank, pc):
    at = 0xa000 + (pc & 8191)
    return any(bank == b and a <= at < z for b,a,z in SLOTS)


class Tracked(Review.Bus):
    allowed = {}
    last = None
    def __init__(self,image):
        super().__init__(image)
        # Review.replay models the actual host's clear immediately before Init.
        self.written = set(WORK)
        self.cold = set()
        self.cold_sites = set()
        self.status = 0
        self.alias_writes = set()
        self.work_writes = set()
        self.effects = []
        self.status_reads = 0
        self.calls = 0
        type(self).last = self
    def peek(self,key):
        if key >= 0x8000:
            bank = self.tags[(key-0x8000)//8192]
            assert not slot(bank,key), ('Retired Kirby slot read/fetch',bank,hex(key),hex(self.pc))
        return super().peek(key)
    def __getitem__(self,key):
        if isinstance(key,int):
            if key == 0x4015:
                self.status_reads += 1
                return self.status
            core = 0xc000 <= self.pc < 0xd000 and self.tags[2] == 108
            if core and key in PRIVATE and key not in self.written:
                self.cold.add(key)
                self.cold_sites.add((self.pc,key))
            if key >= 0x8000 and not self.fetch[0] <= key < self.fetch[1]:
                bank = self.tags[(key-0x8000)//8192]
                if bank in range(104,109):
                    assert key & 8191 in self.allowed.get(bank,set()), ('Outside frozen domain',bank,hex(key),hex(self.pc))
        return super().__getitem__(key)
    def __setitem__(self,key,value):
        core = 0xc000 <= self.pc < 0xd000 and self.tags[2] == 108
        if key in WORK:
            # A102's explicit constant clear is a valid initializer too.
            self.written.add(key)
            self.work_writes.add(key)
        if core and key in ALIASES:
            # E109 imports are prior caller values, not initialized source data.
            self.written.add(key)
            self.alias_writes.add(key)
        if 0x4000 <= key <= 0x4017:
            self.effects.append((key,value&255))
        return super().__setitem__(key,value)


def copy_bus(old):
    m=Tracked(old.image)
    list.__setitem__(m,slice(None),list.__getitem__(old,slice(None)))
    m.tags=list(old.tags)
    m.logical_apu=bytearray(old.logical_apu)
    return m


def private(m):
    return bytes(list.__getitem__(m,slice(0x7600,0x7800)))+bytes(list.__getitem__(m,slice(0x7400,0x7408)))


def invoke(m,entry,a=0):
    c=C.Kirby.NesMPU(memory=m)
    c.pc,c.a,c.x,c.y,c.p,c.sp=entry,a,0,0,0x20,255
    c.stPushWord(0x7eff)
    m.effects=[]
    for _ in range(100000):
        if (c.pc,c.sp)==(0x7f00,255):break
        m.pc=c.pc
        op,mode=c.disassemble[m.peek(c.pc)]
        assert op not in ('BRK','???'), ('Bad source instruction',hex(c.pc),op)
        n=C.Kirby.V1.Study.SIZES[mode]
        m.fetch=(c.pc,c.pc+n)
        c.step()
    else:raise AssertionError(('Current host/core call bound',hex(entry),hex(c.pc)))
    m.calls+=1
    return (c.a,c.x,c.y,c.p&0xcf,c.sp),tuple(m.effects)


def initial(raw,s):
    m=Tracked(raw)
    m.tags=[126,102,38,109]
    for name,value in (('SelectedCharacter',13),('OperMode',1),('JExpectedTag',0xf2),
                       ('CurrentBankC',0xa6),('CurrentBank',0xe6),('GamePauseStatus',0)):
        list.__setitem__(m,s[name],value)
    return m


def reset_observer(m):
    m.written=set()
    m.cold=set()
    m.cold_sites=set()
    m.alias_writes=set()
    m.work_writes=set()


def host_init(m,s,role,variant,status=0,mask=0):
    m.tags[1]=102
    m.tags[2]=38
    m.tags[3]=109
    m.status=status
    for name,value in (('KbVariant',variant),('RgAudioRequest',role),('GuestMixMask',mask),
                       ('SelectedCharacter',13),('JExpectedTag',0xf2),('CurrentBankC',0xa6)):
        list.__setitem__(m,s[name],value)
    reset_observer(m)
    result=invoke(m,s['JInitTrack'])
    assert m.work_writes == WORK, ('Host failed512B clear',len(m.work_writes))
    assert not m.cold, ('Stale imported source dependency', sorted(m.cold_sites))
    assert list.__getitem__(m,slice(0x7641,0x7646)) == [0]*5, 'Old FX voices survived init'
    assert m.tags[1:]==[102,38,109], ('Init mapping return',m.tags)
    return result


def host_play(m,s,status=0,mask=0):
    m.status=status
    list.__setitem__(m,s['JMode'],1)
    list.__setitem__(m,s['JParam'],0)
    list.__setitem__(m,s['GuestMixMask'],mask)
    result=invoke(m,C.program()['symbols']['JCallBridge'])
    assert not m.cold, ('Stale source dependency after transition', sorted(m.cold_sites))
    assert list.__getitem__(m,slice(0x7641,0x7646)) == [0]*5, 'Old FX voice reactivated'
    assert m.tags[1:]==[102,38,109], ('Play mapping return',m.tags)
    return result


def run():
    raw=C.ROM.read_bytes()
    assert H(raw)==CURRENT
    proof=json.loads(FROZEN.read_bytes())
    recent=json.loads(RECENT.read_bytes())
    assert proof['passed'] and proof['complete'] and recent['passed']
    assert recent['ROM_SHA256']==CURRENT
    allowed={}
    for row in proof['tracks'].values():
        for d in row['ROM_data_domains']:
            allowed.setdefault(d['bank'],set()).update(at&8191 for a,z in d['CPU_half_open'] for at in range(a,z))
    # The frozen full replays enter KCallInit/Play directly. Real host calls
    # additionally read their statically bounded C108 dispatch tables.
    extra_static = set()
    for row in proof['static']['indexed_C_ROM_reads']:
        a,z=row['CPU']
        extra_static.update(range(a,z))
    for pc,op,target in proof['static']['direct_C_ROM_reads']:
        if 0xc000 <= target < 0xd000:extra_static.add(target)
    extra_static -= {0xc000+at for at in allowed.get(108,set())}
    allowed.setdefault(108,set()).update(at&8191 for at in extra_static)
    Tracked.allowed=allowed
    # Current core plus all four score banks must still be original exact bytes.
    payload=C.Kirby.V1.source()[0][128:]
    for b in range(104,108):
        at=C.off(b,0xa000)
        assert raw[at:at+8192]==payload[(b-104)*8192:(b-103)*8192]
    for row in proof['static']['executable_and_literal_tables']:
        a,z=row['CPU']
        assert H(raw[C.off(108,a):C.off(108,z-1)+1])==row['SHA256']
    host=Current.program()
    s=host['symbols']
    for name,blob in host['a']['images'].items():
        at=Current.Host.SLOTS[name][0]
        assert raw[C.off(102,at):C.off(102,at)+len(blob)]==blob
    # Bind the actual full host clear/reset instead of just assuming clean RAM.
    for name in ('JInitTrack','JClearWork','JMaps'):
        assert name in s
    src=host['sources']['a'] if 'sources' in host else ''
    paths=(Path(__file__),Path(Review.__file__),Path(C.__file__),Path(Current.__file__),FROZEN,RECENT)
    bindings={str(p.resolve().relative_to(ROOT)):H(p.read_bytes()) for p in paths}
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,patch_implemented=False,lease_granted=False,
      current_SHA256=CURRENT,bindings=bindings,slots=SLOTS,full_fresh=[],transition_cases=0,
      additional_protected_C108_static_domains=Review.spans(extra_static),
      current_host=dict(init=s['JInitTrack'],clear=s['JClearWork'],maps=s['JMaps']),
      scope='Registered initialized Kirby/Meta music requests. No direct old effect-entry, corrupt-state or asynchronous IRQ proof.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n',encoding='utf-8')
    save()
    try:
        # This is also a proof about arbitrary initial persistent ZP values:
        # no old value can influence a branch/address before its first write.
        with patch.object(Review,'Bus',Tracked):
            for track in Review.Complete.WITNESSES:
                r=Review.replay(raw,track)
                m=Tracked.last
                assert not m.cold, ('Full fresh first-read dependency',track,sorted(m.cold_sites))
                ref=proof['tracks'][str(track)]
                assert json.loads(json.dumps(r))==ref, ('Frozen complete trace changed',track)
                q['full_fresh'].append(dict(track=track,play_calls=r['play_calls'],instructions=r['instructions'],
                  source_ZP_cold_reads=len(m.cold),initialized_ZP_aliases=sorted(m.alias_writes),
                  source_work_bytes_read_before_write=0,source_status_reads=m.status_reads,
                  frozen_full_recurrence_and_all_ROM_domains_exact=True))
                print('KIRBY_FIRST_READ',track,r['play_calls'],flush=True)
                save()
        # Actual current host role/variant lookup: twelve distinct registered IDs.
        ktable=s['JKirbyTracks']
        tracks=list(raw[C.off(102,ktable):C.off(102,ktable)+12])
        targets={}
        for variant in (0,1):
            for role,track in enumerate(tracks,1):
                if variant and role==1:track=13
                targets.setdefault(track,(role,variant))
        assert set(targets)==set(Review.Complete.WITNESSES),targets
        bases={}
        for track,(role,variant) in targets.items():
            for status in (0,16):
                for mask in (0,8):
                    m=initial(raw,s)
                    answer=[(host_init(m,s,role,variant,status,mask),private(m))]
                    for _ in range(8):answer.append((host_play(m,s,status,mask),private(m)))
                    bases[track,status,mask]=answer
        cutpoints=(0,1,8,31,127)
        snapshots=Counter()
        for old,(oldrole,oldvariant) in targets.items():
            m=initial(raw,s)
            host_init(m,s,oldrole,oldvariant)
            for tick in range(max(cutpoints)+1):
                if tick:host_play(m,s)
                if tick not in cutpoints:continue
                snapshots[old]+=1
                for new,(role,variant) in targets.items():
                    for status in (0,16):
                        for mask in (0,8):
                            x=copy_bus(m)
                            # Deliberate inactive voice garbage is cleared by the
                            # actual host. Imported scratch bytes remain arbitrary.
                            for at in WORK:list.__setitem__(x,at,(at*37+old+tick)&255)
                            for i in range(14):list.__setitem__(x,s['JZpImage']+i,(i*47+old*3+tick)&255)
                            caller=bytes(list.__getitem__(x,slice(0,256)))
                            expected=bases[new,status,mask]
                            got=host_init(x,s,role,variant,status,mask)
                            assert (got,private(x))==expected[0], ('Transition init differs',old,new,tick,status,mask)
                            assert bytes(list.__getitem__(x,slice(0,256)))==caller, 'Caller ZP loan changed'
                            for step in range(8):
                                got=host_play(x,s,status,mask)
                                assert (got,private(x))==expected[step+1], ('Transition play differs',old,new,tick,status,mask,step)
                                assert bytes(list.__getitem__(x,slice(0,256)))==caller
                            q['transition_cases']+=1
                print('KIRBY_TRANSITIONS',old,tick,q['transition_cases'],flush=True)
            save()
        # The only hardware-status reader is terminal, so neither status class
        # can choose another score command, mapper or future voice-state path.
        p=C.program()['symbols']
        status_cases=0
        for status in range(256):
            m=initial(raw,s)
            m.tags[2]=108
            m.status=status
            regs,effects=invoke(m,p['K823C'])
            assert regs[0]==status&16 and regs[1:3]==(0,0) and not effects
            assert bool(regs[3]&2)==(not bool(status&16))
            assert not m.cold
            status_cases+=1
        q.update(passed=True,registered_tracks=sorted(targets),prior_track_cuts=cutpoints,
          fresh_play_calls=sum(r['play_calls'] for r in q['full_fresh']),
          transitions_per_pair=len(cutpoints)*4,post_transition_play_calls=8*q['transition_cases'],
          all144_track_pairs=True,source_status_all256_values=status_cases,
          status_classes=[0,16],noise_SFX_masks=[0,8],
          all256_caller_ZP_bytes_exact=True,
          arbitrary_prior_512B_work_and14_imported_ZP_values=True,
          old_effect_voice_timers_zero_half_open=[0x7641,0x7646],
          host_clear_work_half_open=[0x7600,0x7800],host_reset_source_maps=8,
          prior_full_ROM_data_domains_plus_frozen_static_tables_cover_transitions=True,
          proposed_slots_read_fetch_hits=0,uninitialized_source_ZP_reads=0,
          interpretation='Actual host clears every old voice/score work byte and resets maps before Init. '
            'All12 complete recurrences read every persistent source-ZP dependency only after a source write. '
            'Therefore arbitrary imported old scratch values cannot alter any initialized prefix or future repeated cycle. '
            'Old inactive FX voices remain zero; exact eight-play interruption pairs additionally match fresh host state and ordered hardware writes. '
            'Physical DMC completion/IRQ timing is outside this source proof; the retained109 sample span stays required.')
        for path,digest in bindings.items():assert H((ROOT/path).read_bytes())==digest,path
        assert C.ROM.read_bytes()==raw
    except BaseException as e:
        q['failure']=repr(e)[:1000]
        raise
    finally:save()
    print('KIRBY_TRANSITIONS_DONE '+json.dumps(dict(cases=q['transition_cases'],fresh=q['fresh_play_calls'],
      receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':run()
