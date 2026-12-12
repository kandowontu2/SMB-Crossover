"""Versioned original TMNT roles: six distinct sustained areas, real jingles."""
from pathlib import Path
import json
import traceback

import relocate_tmnt_original_music_1211 as T

ROOT,H=T.ROOT,T.H
OUT=ROOT/'build/tmnt-music-roles-v2-1211/receipt.json'
CLOSURE_SHA='621b84748e0019837acd41ffe5c17ad93995a72503f3b170c8b5d048e66e1e86'
ROLES=dict(normal=2,water=5,underground=3,castle=10,bonus=8,intro=1,star=7,die=14,game_over=16,win=13,win_castle=11,hurry=6)
LABELS={1:'Title / Introduction',2:'Overworld / Streets',3:'Sewers / Stage theme1',4:'Buildings / Stage theme2',5:'Underwater / Dam',
    6:'Underwater hurry',7:'Underwater panic',8:'Night time / Secret base',9:'Caverns',10:'Boss / Miniboss',
    11:'Boss defeated',12:'Big boss',13:'Area clear',14:'Turtle caught',15:'Ending',16:'Game over'}


def endpoint(data,song,limit=2000):
    m=T.Memory(data);T.call(m,0xc000,song-1);stores=len(m.events);digest=__import__('hashlib').sha256()
    assert any(m[0x10a+i]for i in range(6))
    for frame in range(1,limit+1):
        c,_,_=T.call(m,0x8644)
        for at,value in m.events:digest.update(bytes((at-0x4000,value)))
        stores+=len(m.events)
        if not any(m[0x10a+i]for i in range(6)):
            return dict(passed=True,song=song,label=LABELS[song],play_calls_to_all6_channels_inactive=frame,
                ordered_APU_stores=stores,play_APU_SHA256=digest.hexdigest(),original_driver_endpoint=True,
                scope='Actualoriginalsound-engine channel completion; not hardwareDMCtail/DAC/native waveform qualification.')
    raise AssertionError(('Expected source jingle did not terminate',song,limit))


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,host_mounted=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        path,raw,data,spec=T.original();closure=ROOT/'build/tmnt-dmc-closure-1211/receipt.json';assert H(closure.read_bytes())==CLOSURE_SHA
        graph=json.loads(closure.read_bytes());assert graph['passed']
        rows={r['song']:r for r in graph['drum_graph']};areas=('normal','water','underground','castle','bonus','intro')
        assert len({ROLES[role]for role in areas})==6
        assert all(rows[ROLES[role]]['ending']=='cycle'for role in(*areas,'star','hurry'))
        q['roles']={role:dict(track=song,source_Init_A=song-1,label=LABELS[song],kind='jingle'if role in('die','game_over','win','win_castle')else'sustained',
            source_request=raw[128+0x4018+song-1],drum_control_graph=rows[song]['ending'])for role,song in ROLES.items()}
        q['all4_turtles_same_original_game_roles']=['LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO']
        q['six_area_tracks_distinct']=True;q['frozen_old_plan_unchanged']=True
        q['changes_from_staged_old_plan']={role:dict(before=spec['tracks'][role],after=track)for role,track in ROLES.items()if spec['tracks'][role]!=track}
        q['catalog_sources']=[dict(url='https://www.vgmpf.com/Wiki/index.php?title=Teenage_Mutant_Ninja_Turtles_(NES)',
            role='Track names/area context; its curated recording order is not treated as this NSF index authority.'),
            dict(url='https://nesninja.com/game/nes/teenage-mutant-ninja-turtles/music',
            role='16-track NSF/NSFe display list supports Introduction/Streets/Dam/Miniboss/defeat/Ending/GameOver labels. Binary initializer map and source endpoints decide our exact indices.')]
        q['jingle_endpoints']={};save()
        for song in(11,13,14,16):
            q['jingle_endpoints'][str(song)]=endpoint(data,song);save();print('TMNT_JINGLE '+json.dumps(q['jingle_endpoints'][str(song)],separators=(',',':')),flush=True)
        p=T.build(data);q['new_track_source_port_pairs']={}
        oldtracks=set(spec['tracks'].values())
        for song in sorted(set(ROLES.values())-oldtracks):
            q['new_track_source_port_pairs'][str(song)]=T.paired(data,p,song,256);save();print('TMNT_NEW_ROLE_SOURCE_PAIR '+str(song),flush=True)
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(T.__file__),T.PLAN,path,closure)}
        q['scope']='Versionedsource-onlyroleproposal. AreaandStar/Hurry choices are sustained original tracks; defeat/gameover/clear use actual terminating source jingles. No generic jingle substitutes for a looping area. Originalscore stays executable/full; no replay loop truncation or host/native grant.'
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('TMNT_ROLES_V2_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
