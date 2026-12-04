"""Actual current cold/Start and source-audio routing, one aggregate only.

Record executed source paths rather than trusting playlist labels. This is
dispatch evidence, not full-tune or physical-waveform/native qualification.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_empty_sfx_mix_1202 as T
import compose_shared_ff_frame_cache_1203 as Cache

ROOT=Cache.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
WATCH=('AudioUpdate','ExpandedAudioUpdate','ExpandedAudioTick','VgAudioDispatch','KbAudioFamily',
 'RosterAudioUpdate','MegaManAudioUpdate','MegaManAudioNativeUpdate','ProtoNativeAudioUpdate',
 'SamusAudioUpdate','GradiusAudioUpdate','LmNativeMusicUpdate','StNativeMusicUpdate')


class RouteCPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if getattr(m,'music_audit_enabled',False):
            here=T.point(self)
            if here==(0xff,0xf05d):
                self.music_active=True
                self.music_stop=((list.__getitem__(m,0x101+self.sp)|list.__getitem__(m,0x102+self.sp)<<8)+1,self.sp+2)
            if getattr(self,'music_active',False):
                m.music_bank_cycles[here[0]]+=1
                for name,where in m.music_watch.items():
                    if here==where:m.music_entries[name]+=1
                if here==(0xa6,0xcbc5):
                    self.music_family_return=((list.__getitem__(m,0x101+self.sp)|list.__getitem__(m,0x102+self.sp)<<8)+1,self.sp+2)
                if here[0]in(1,2,3):m.music_private_heads.add(here)
                if getattr(self,'music_family_return',None)==(self.pc,self.sp):
                    m.music_families[self.a]+=1;self.music_family_return=None
                if(self.pc,self.sp)==self.music_stop:self.music_active=False
        return super().step()


def census(raw):
    collect=T.J.P.Current.Cadence.Previous.roster.__wrapped__
    return collect(raw)


def actual_route(raw,name):
    m=T.Q.P.start(raw,name)
    w=T.W;b=m.bundle;watch={}
    for symbol in WATCH:
        try:at=w.location(b,symbol);pc=w.address(b,symbol)
        except KeyError:continue
        watch[symbol]=(((at-16)//8192)|128,pc)
    m.music_watch=watch;m.music_audit_enabled=True
    m.music_entries=Counter();m.music_families=Counter();m.music_bank_cycles=Counter();m.music_private_heads=set()
    # Explicit source-API cue after genuine cold/menu/Start, not a fabricated
    # uninitialized raw audio helper or controller-earned transition claim.
    T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    costs=[T.normal_nmi(m),T.normal_nmi(m)]
    families=set(m.music_families)
    known={0:'SMB1',6:'Kid Icarus',7:'Rygar',9:'Mega Man10',10:'Ninja Gaiden',11:'Blaster Master',12:'DuckTales',13:'Kirby',14:'Kirby/Meta'}
    source='unclassified typed/native route'
    if m.music_entries['ExpandedAudioTick']:
        if len(families)==1:source=known.get(next(iter(families)),f'packed family{next(iter(families))}')
    for symbol,label in [('RosterAudioUpdate','Contra/Zelda1/Castlevania1 native family'),
       ('MegaManAudioUpdate','MegaMan native family'),('SamusAudioUpdate','Metroid native family'),
       ('GradiusAudioUpdate','Gradius'),('LmNativeMusicUpdate','Punch-Out'),('StNativeMusicUpdate','StarTropics')]:
        if m.music_entries[symbol]:source=label
    rawid=T.N.get(m,'SelectedCharacter')
    return dict(passed=True,name=name,postStart_raw=rawid,executed_entries=dict(m.music_entries),
      executed_packed_family_return_values=dict(m.music_families),source_path_classification=source,
      actual_private_audio_instruction_heads=[list(q)for q in sorted(m.music_private_heads)],
      source_audio_bank_instruction_counts=dict(m.music_bank_cycles),normal_NMI_CPU_cycles=costs,
      context='Genuine cold/menu/Start plus twoactualnormalNMIcalls; explicitSourceAPIOverworld1cue. No tune/waveform/native timing/wholecampaign claim.')


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--names',nargs='+');p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    raw=Cache.Begin.ROM.read_bytes()
    if H(raw)==Cache.CANDIDATE:raw=Cache.inverse(raw)
    assert H(raw)==Cache.PARENT
    result=json.loads(args.output.read_bytes());result.setdefault('current_routing_audit',dict(passed=False,parent_SHA256=H(raw),rows={}))
    audit=result['current_routing_audit']
    with T.context(),patch.object(T.N,'NesMPU',RouteCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',RouteCPU):
        roster=census(raw);audit['actual_101_native_menu_rows']=roster
        for name in args.names or roster:
            if name in audit['rows']:continue
            row=actual_route(raw,name);audit['rows'][name]=row
            audit['passed']=set(audit['rows'])==set(roster)
            audit['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in(Path(__file__),Path(T.__file__),Path(Cache.__file__))}
            args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
            print('CURRENT_MUSIC_ROUTE '+json.dumps(dict(name=name,source=row['source_path_classification'],entries=row['executed_entries'],families=row['executed_packed_family_return_values']),separators=(',',':')),flush=True)
