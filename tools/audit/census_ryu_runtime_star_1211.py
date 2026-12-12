"""Targeted accepted-DW raw10 STAR runtime census, one source aggregate."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import compose_darkwing_joint_host_v3_1211 as C
import check_darkwing_joint_host_v3_1211 as Check
import study_music_storage_long_match_v2_1204 as Codec

T,ROOT,H=Check.T,C.ROOT,C.H
OUT=ROOT/'build/ryu-runtime-star-1211/receipt.json'
PARENT='c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
PIN='b70f9fe6829a323ee9d6dd9caf9b7be3777d17168d68773167af0a8438dcad18'


class CPU(Check.CPU):
    recorder=None
    def step(self):
        m=self.memory
        if getattr(m,'ng_star_active',False):
            point=T.point(self)
            for name in m.ng_star_watch.get(point,()):m.ng_star_counts[name]+=1
            m.ng_star_banks[point[0]]+=1
        return super().step()


def fields(m):
    names=('SelectedCharacter','FmAlts','RgAudioCharacter','RgAudioSong','RgAudioRequest','RgAudioSilenced',
        'XgAudioCharacter','XgAudioSelection','XgAudioStatus','XgAudioDelay','XgAudioBank',
        'AreaMusicQueue','AreaMusicBuffer','EventMusicQueue','EventMusicBuffer','MusicDataLow','MusicDataHigh',
        'MusicOffset_Square1','MusicOffset_Square2','MusicOffset_Triangle','MusicOffset_Noise',
        'GuestNativeEnable','GuestCombinedEnable','GuestMixMask','StarInvincibleTimer')
    out={}
    for name in names:
        if name in m.bundle['syms']:out[name]=T.N.get(m,name)
    return out


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        assert H(Path(C.__file__).read_bytes())==PIN
        raw=C.compose(C.parent());assert H(raw)==PARENT
        lease=ROOT/'docs/qa/kirby-bank-lease-review-1211.json';authority=json.loads(lease.read_bytes())
        row=next(r for r in authority['packing']['placements']if r['id']==8);lo,hi=row['new_span'];encoded=raw[lo:hi]
        assert H(encoded)==row['SHA256']
        decoded=Codec.decode(encoded,4);assert decoded==bytes.fromhex('1500feff')
        selector=[]
        for table in range(4):
            index=table*63+(10-6)*7+6;identity=raw[C.off(38,0xc000)+index]
            selector.append(dict(table=table,role_index6=True,selector_CPU=0xc000+index,record=identity))
        assert [r['record']for r in selector]==[8,8,57,57]
        q.update(parent_SHA256=PARENT,record8=dict(bytes=5,encoded=encoded.hex(),decoded=decoded.hex(),span=[lo,hi],root=row['new_root'],SHA256=H(encoded)),
            four_table_role6_selectors=selector,rows=[])
        save()
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            for hero in('RYU HAYABUSA','THOMAS'):
                seed=T.Q.P.start(raw,hero)
                assert T.N.get(seed,'SelectedCharacter')==10
                bundle=seed.bundle;watch={};symbols={}
                names=('AudioUpdate','ExpandedAudioUpdate','ExpandedAudioTick','KbAudioFamily','SoundEngine','MusicHandler',
                    'AreaMusicLoopB','StarPowerMusic','LoadStarCloudMusic','StarMusic','SMBStar','SMBSoundEngine','MusicHandlerNoReload')
                names+=tuple(name for name in bundle['syms']if 'star' in name.lower()and'music'in name.lower())
                for name in dict.fromkeys(names):
                    if name not in bundle['syms']:continue
                    address=T.W.address(bundle,name)
                    try:where=T.W.location(bundle,name);point=(((where-16)//8192)|128,address)
                    except(ValueError,KeyError,AssertionError):symbols[name]=dict(value=address);continue
                    symbols[name]=dict(PC=address,tag=point[0]);watch.setdefault(point,[]).append(name)
                q['runtime_symbols']=symbols
                for fm in(0,255):
                    m=T.N.fork(seed);m.ng_star_active=True;m.ng_star_watch=watch;m.ng_star_counts=Counter();m.ng_star_banks=Counter()
                    T.N.put(m,FmAlts=fm,AreaMusicQueue=64,EventMusicQueue=0,GamePauseStatus=0)
                    snapshots=[];digest=__import__('hashlib').sha256();writes=0;first=[]
                    for tick in range(8):
                        T.clear(m);T.normal_nmi(m)
                        apu=[(at,value)for at,value in m.joint_io_writes if 0x4000<=at<=0x4017 or 0x5010<=at<=0x5015]
                        for at,value in apu:digest.update(bytes((at&255,value)))
                        writes+=len(apu)
                        if tick==0:first=apu
                        snapshots.append(fields(m))
                    result=dict(hero=hero,FmAlts=fm,snapshots=snapshots,executed_entries=dict(m.ng_star_counts),
                        instruction_counts_by_tag=dict(m.ng_star_banks),ordered_APU_stores=writes,ordered_APU_SHA256=digest.hexdigest(),first_tick_APU=first)
                    q['rows'].append(result);save();print('RYU_STAR_RUNTIME '+json.dumps(dict(hero=hero,FmAlts=fm,entries=result['executed_entries'],snapshot=snapshots[-1]),separators=(',',':')),flush=True)
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(C.__file__),Path(Check.__file__),Path(Codec.__file__),lease)}
        q['conclusion']='Runtime family10 AreaSTAR role7 selects sharedrecord8 in bothArea tables; eventtable role-index6 is separate HURRY record57. OriginalAS_NSFnull does not replace this actual runtime dispatch. Preserve native SMBStar behavior and packed disable/stop command.'
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_STAR_RUNTIME_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
