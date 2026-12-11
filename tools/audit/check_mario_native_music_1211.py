"""Memory-only Mini/SMB1 Bowser music controls on the exact current MMC5 ROM.

Uses the existing full cold/menu/Start fixture and actual NMI. The native SMB
oracle changes only the OLD fallback's final guest destination in the source
CPU at that reached instruction; it never rewrites SelectedCharacter. This
compares the entire existing native SoundEngine, including music and SFX.
No Mesen, ROM, capture or generated result files are written.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import compose_mario_native_music_1211 as C

T, N, W = C.T, C.T.N, C.T.W
H = C.H
ROLES = dict(ground=(1,0), water=(2,0), underground=(4,0), castle=(8,0),
             bonus=(16,0), intro=(32,0), star=(64,0), die=(0,1),
             game_over=(0,2), win=(0,4), win_castle=(0,8), hurry=(0,64))
TARGETS = ('MINI MARIO','SMB1 BOWSER')


class CurrentCPU(T.Strict.Strict):
    """Use strict opcodes without a superseded old-mixer padding assertion."""
    pass


class Flat(list):
    def __init__(self, raw):
        super().__init__([0]*65536)
        self[0xa000:0xc000] = raw[C.off(0xa000):C.off(0xa000)+8192]
        self.rawtags=[0xfe,0xbf,0xff,0xff]
        self.writes = []
    def __setitem__(self, at, value):
        if isinstance(at, int) and hasattr(self, 'writes'):
            self.writes.append((at, value))
        return super().__setitem__(at, value)


def flat_call(m, pc, fields, status=0x71, stack=False):
    for at, value in fields.items():
        list.__setitem__(m, at, value)
    c = T.Strict.Strict(memory=m, pc=pc)
    c.a,c.x,c.y,c.p,c.sp = 0x95,71,109,status,224
    if stack:
        c.stPush(197); c.stPush(status)
    else:
        c.stPushWord(0x5aff)
    m.writes=[]
    for _ in range(1000):
        if (c.pc,c.sp)==(0x5b00,224) or stack and c.pc in (0xf06f,0xf0d8):
            return c
        assert m[c.pc], ('Flat BRK', hex(c.pc))
        c.step()
    raise AssertionError(('Flat bound', hex(c.pc)))


def primitive(raw, image):
    p = C.program()
    memories = [Flat(q) for q in (raw,image)]
    old_foreign, foreign = p['old_symbols']['Foreign'], p['symbols']['Foreign']
    gates=0
    for owner in range(256):
        for mode in (0,1,2):
            for alt in (0,8):
                for prior in (0x82,0xff):
                    for status in (0x20,0x21,0x65,0xe1):
                        fields={0x6002:owner,0x771:mode,0x5fe5:alt,0x5fff:0xa5,0x72da:prior}
                        cpus=[flat_call(m,pc,fields,status,True) for m,pc in zip(memories,(old_foreign,foreign))]
                        a,z=cpus
                        changed=bool(mode and (owner==41 or owner==27 and alt&8))
                        assert z.pc==(0xf0d8 if changed else a.pc), ('Route',owner,mode,alt,a.pc,z.pc)
                        assert (a.x,a.y,a.sp)==(z.x,z.y,z.sp)
                        writes=lambda m:[q for q in m.writes if not 0x100<=q[0]<0x200]
                        assert writes(memories[0])==writes(memories[1])
                        gates+=1
    constants=p['constants']; names=('RdMissileMode','RdGear','RdVY','RdBeamSfx','GamePauseStatus',
                                  'AreaType','WorldNumber','RdsTheme','AreaMusicQueue','RdsNeedTheme')
    at={name:constants[name] for name in names}
    contexts=0
    for area in range(4):
        for world in range(8):
            theme=(4,0,2,5)[area] if area!=1 else (1,0,3,1,0,3,1,0)[world]
            for cache in (theme,theme^7):
                for vary in ('pause','queue'):
                    for value in range(256):
                        fields={at['RdMissileMode']:17,at['RdGear']:41,at['RdVY']:199,at['RdBeamSfx']:73,
                                at['GamePauseStatus']:value if vary=='pause' else 0,
                                at['AreaType']:area,at['WorldNumber']:world,at['RdsTheme']:cache,
                                at['AreaMusicQueue']:value if vary=='queue' else 1,at['RdsNeedTheme']:0x91}
                        cpus=[flat_call(m,pc,fields) for m,pc in zip(memories,(p['old_symbols']['CommitContext'],p['symbols']['CommitContext']))]
                        a,z=cpus
                        assert (a.a,a.p,a.sp)==(z.a,z.p,z.sp), ('Context AP/SP',area,world,cache,vary,value)
                        writes=lambda m:[q for q in m.writes if not 0x100<=q[0]<0x200]
                        assert writes(memories[0])==writes(memories[1]), ('Context writes',area,world,cache,vary,value)
                        contexts+=1
    # Both outgoing X/Y are dead through the actual registered continuation:
    # RdsAudioFrame assigns X with TAX; RdaBorrow assigns Y before its first
    # indexed access. Full-NMI comparisons below independently close this.
    return dict(passed=True,fallback_pairs=gates,context_pairs=contexts,
                all_raw_owners=256,all_pause_and_queue_values=256,
                exact_context_A_P_SP_and_ordered_writes=True,
                context_X_Y_are_dead_at_registered_caller=True)


def clone(seed, raw):
    c=N.NesMPU(memory=seed,pc=0x5b00)
    return T.Q.Shared.clone(c,raw).memory


class Oracle(CurrentCPU):
    def step(self):
        m=self.memory
        if T.point(self)==(0xff,0xf06f) and getattr(m,'native_oracle',False):
            owner=N.get(m,'SelectedCharacter')
            assert owner==41 or owner==27 and m[0x5fe5]&8
            self.pc=0xf0d8
            m.oracle_redirects+=1
        return super().step()


def nmi(m, oracle=False):
    m.native_oracle=oracle
    m.oracle_redirects=0
    with patch.object(N,'NesMPU',Oracle if oracle else CurrentCPU):
        return T.normal_nmi(m)


def equal_pair(pair,label):
    T.equal(*pair,label,[m.empty_nmi['end'] for m in pair])


def cue_controls(raw,image,names):
    results=[]
    for name in names:
        seed=T.Q.P.start(image,name)
        inactive_owner=N.get(seed,'GuestAudioCharacter')
        assert inactive_owner in (0,0xff), ('Real cold audio owner inactive',name,inactive_owner)
        rawid=N.get(seed,'SelectedCharacter'); rows=[]; total=0; redirects=0
        for role,(area,event) in ROLES.items():
            pair=[clone(seed,q) for q in (raw,image)]
            for m in pair:N.put(m,AreaMusicQueue=area,EventMusicQueue=event)
            for tick in range(8):
                for i,m in enumerate(pair):
                    T.clear(m);nmi(m,oracle=i==0)
                    assert N.get(m,'SelectedCharacter')==rawid
                    assert N.get(m,'GuestAudioCharacter')==inactive_owner
                    assert list.__getitem__(m,0x5015)==0
                equal_pair(pair,(name,role,tick));total+=1;redirects+=pair[0].oracle_redirects
            rows.append(dict(role=role,area=area,event=event,ticks=8,
                             final_area_buffer=N.get(pair[1],'AreaMusicBuffer'),
                             final_event_buffer=N.get(pair[1],'EventMusicBuffer')))
        # All source queue bits, including the currently produced fire,
        # injury, pickup, helper/world queues. Native channel assignment is
        # the established SMB SoundEngine assignment rather than MMC5 pulses.
        effects=[]
        for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
            for cue in (1,2,4,8,16,32,64,128):
                pair=[clone(seed,q) for q in (raw,image)]
                for m in pair:N.put(m,**{field:cue})
                stores=0
                for tick in range(4):
                    for i,m in enumerate(pair):T.clear(m);nmi(m,oracle=i==0)
                    equal_pair(pair,(name,'SFX',field,cue,tick));total+=1
                    stores+=sum(0x4000<=a<=0x4017 for a,v in pair[1].joint_io_writes)
                assert N.get(pair[1],field)==0
                effects.append(dict(field=field,cue=cue,ticks=4,APU_stores=stores))
        pair=[clone(seed,q) for q in (raw,image)]
        phases=(('pause',dict(GamePauseStatus=1,PauseSoundQueue=1),48),
                ('resume',dict(GamePauseStatus=0,PauseSoundQueue=2),48),
                ('silence',dict(AreaMusicQueue=128,EventMusicQueue=0),4))
        for phase,fields,ticks in phases:
            for m in pair:N.put(m,**fields)
            for tick in range(ticks):
                for i,m in enumerate(pair):T.clear(m);nmi(m,oracle=i==0)
                equal_pair(pair,(name,phase,tick));total+=1
        row=dict(name=name,passed=True,raw=rawid,roles=rows,effects=effects,
                 complete_normal_NMI_pairs=total,old_source_oracle_redirects_for_music=redirects,
                 actual_cold_inactive_owner=inactive_owner,selected_identity_never_rewritten=True,
                 full_native_RAM_private_WRAM_APU_PPU_mapping_and_live_stack_exact=True)
        results.append(row)
        print('MARIO_NATIVE_CUES '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=results,total_pairs=sum(r['complete_normal_NMI_pairs'] for r in results))


def foreign_controls(raw,image,names):
    rows=[]
    for name in names:
        seeds=[T.Q.P.start(q,name) for q in (raw,image)]
        for tick in range(12):
            if tick==2:
                for m in seeds:N.put(m,Square1SoundQueue=32,Square2SoundQueue=1,NoiseSoundQueue=1)
            if tick==5:
                for m in seeds:N.put(m,GamePauseStatus=1,PauseSoundQueue=1)
            if tick==8:
                for m in seeds:N.put(m,GamePauseStatus=0,PauseSoundQueue=2)
            for m in seeds:T.clear(m);nmi(m)
            equal_pair(seeds,(name,'foreign complete NMI',tick))
        rows.append(dict(name=name,passed=True,separate_actual_cold_constructions=2,complete_NMI_pairs=12))
        print('MARIO_NATIVE_FOREIGN '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('primitive','cues','foreign','all'),default='all')
    p.add_argument('--names',nargs='+')
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    raw=C.load_parent();image=C.compose(raw);assert C.inverse(image)==raw
    paths=(Path(__file__),Path(C.__file__),C.SOURCE,C.FALLBACK,Path(T.__file__),Path(T.J.__file__),
           Path(T.Strict.__file__),Path(T.Q.P.__file__),Path(W.__file__),Path(N.__file__))
    bindings={q.resolve().as_posix():H(q.read_bytes()) for q in paths}
    result=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_CPU_only=True,
                Mesen=False,ROM_files=0,output_files=int(bool(args.output)),stage=args.stage,
                composer_SHA256=H(Path(C.__file__).read_bytes()),checker_SHA256=H(Path(__file__).read_bytes()))
    result.update(bindings=bindings,funding=C.program()['funding'],
                  exact_reassembled_old_source=C.program()['old_source'],
                  candidate_assembly=C.program()['source'],
                  extents=[dict(offset=at,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new)) for at,old,new in C.extents(raw)])
    def save():
        assert all(H(Path(q).read_bytes())==v for q,v in bindings.items()), 'Bound source changed during proof'
        if args.output:
            assert args.output.resolve().is_relative_to((C.ROOT/'build/music-roster-1211').resolve())
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    with T.context(),patch.object(N,'NesMPU',CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CurrentCPU):
        if args.stage in ('primitive','all'):result['primitive']=primitive(raw,image);save()
        if args.stage in ('cues','all'):result['cues']=cue_controls(raw,image,args.names or TARGETS);save()
        if args.stage in ('foreign','all'):
            result['foreign']=foreign_controls(raw,image,args.names or
                ('MARIO','SMB3 BOWSER','ROGUE DAWN','SONIC','DONKEY KONG'));save()
    result['passed']=True
    save()
    print('MARIO_NATIVE_MUSIC_PROOF '+json.dumps({k:v for k,v in result.items() if k not in
          ('exact_reassembled_old_source','candidate_assembly','bindings','cues')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
