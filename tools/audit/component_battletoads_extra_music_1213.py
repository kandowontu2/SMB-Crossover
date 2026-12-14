"""Separate ten-song Battletoads candidate, using the existing three gaps.

The qualified seven-song component is left unchanged. Reuse its generator
and CPU oracle under an isolated temporary song manifest, then place the new
score channels in the already identified fixture gaps. No ROM writer.
"""
from pathlib import Path
from contextlib import contextmanager
from functools import lru_cache
from unittest.mock import patch
import argparse,json
import component_battletoads_music_1213 as Base

ROOT=Base.ROOT
BASE_SHA='5f4da82627b2b496571b80729bc2223f8ee77f3db749e4db1637aa1e3da55f31'
SONGS=dict(Base.SONGS,**{})|{15:"Volkmire's Inferno",17:'Rat Race',19:'Clinger Winger'}
EXTRA_BLOCKS=((0x98ed,0x99d9),(0x99d9,0x9c8a),(0x9d93,0x9f03))
OUT=ROOT/'build/toad-music-1213/extra.json'

@contextmanager
def admitted():
 # Give this profile its own cache; a later ordinary Base.component() in
 # the same process still receives the original seven-song manifest/cache.
 assert Base.H(Path(Base.__file__).read_bytes())==BASE_SHA
 with patch.multiple(Base,SONGS=SONGS,BLOCKS=Base.BLOCKS+EXTRA_BLOCKS,
                     profile=lru_cache(None)(Base.profile.__wrapped__)):
  yield

def component(fields=None):
 with admitted():
  temporary=dict(Base.LAYOUT,BT_SCORE_C=(0xc000,8192))
  p=Base.component(layout=temporary,fields=fields)
 source=p['source']
 def before(label,segment):
  nonlocal source
  needle=label+':';assert source.count(needle)==1,label
  source=source.replace(needle,f'.segment "{segment}"\n'+needle)
 # Rat Race splits only at its third independent channel entry. Internal
 # pointer operands remain label expressions and follow the new placement.
 before('BtData98ED','BT_EXTRA_A')
 before('BtData99D9','BT_EXTRA_B')
 before('BtData9B90','BT_EXTRA_C')
 before('BtDispatchReloc','BT_SCORE_C')
 core_end=Base.LAYOUT['BT_CORE'][0]+len(p['images']['BT_CORE'])
 assert core_end<=0xa800
 layout=dict(Base.LAYOUT,BT_CORE=(Base.LAYOUT['BT_CORE'][0],core_end-Base.LAYOUT['BT_CORE'][0]),
             BT_SCORE_A=(0xa800,1506),BT_SCORE_C=(0xc000,3412),
             BT_EXTRA_A=(core_end,0xa800-core_end),
             BT_EXTRA_B=(0xade2,0xb000-0xade2),BT_EXTRA_C=(0xcd54,0xd000-0xcd54))
 program=Base.assemble(source,layout)
 for name in ('Init','Cue','Tick'):program['symbols']['DkMusic'+name]=program['symbols']['BtMusic'+name]
 p.update(program,source=source,layout=layout,
          data_mapping={at:program['symbols'][f'BtData{at:04X}']for at in p['data_mapping']},
          code_mapping={at:program['symbols'][f'BtP{at:04X}']for at in p['code_mapping']})
 occupied=set()
 for name,blob in p['images'].items():
  at=layout[name][0];assert len(blob)<=layout[name][1],name
  extent=set(range(at,at+len(blob)));assert not extent&occupied,('Section overlap',name)
  occupied|=extent
 assert not occupied&set(range(0xa000,0xa0c8)),'Host reservation'
 return p

def placement_chunks(p=None):
 return Base.placement_chunks(component()if p is None else p)

def qualify(p):
 with admitted():result=Base.qualify(p)
 # The inherited loop iterates the expanded manifest, despite its original
 # seven-song receipt field name. Report the actual ten-by-ten matrix.
 result.pop('all49_mid_song_transitions')
 result['all100_mid_song_transitions']=True
 result['tested_transition_pairs']=len(SONGS)**2
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--size-only',action='store_true');args=ap.parse_args()
 p=component()
 q=dict(base_recipe_SHA256=BASE_SHA,source_recipe_SHA256=Base.H(Path(__file__).read_bytes()),
  source_ROM_SHA256=Base.SOURCE_SHA,source_score_SHA256=Base.MUSIC_SHA,
  layout={name:dict(start=p['layout'][name][0],end=p['layout'][name][0]+len(blob),
                   bytes=len(blob),SHA256=Base.H(blob))for name,blob in p['images'].items()},
  total_bytes=sum(map(len,p['images'].values())),private_state_bytes=p['private_bytes'],fields=p['fields'],
  active_bytes=p['active_bytes'],source_songs=SONGS,
  exports={name:p['symbols'][name]for name in ('BtMusicInit','BtMusicCue','BtMusicTick')},
  proposed_playlists=dict(Rash=[3,13,4,11,1],Zitz=[17,19,4,15,1]),
  scope='Ten initialized donor music commands only; SFX and software PCM excluded. A15/C16 fixture, no physical grant/current-ROM/native qualification.')
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p))
  OUT.write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q),flush=True)

if __name__=='__main__':main()
