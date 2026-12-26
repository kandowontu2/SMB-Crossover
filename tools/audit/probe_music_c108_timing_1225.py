"""Root-only native timing variants; genuine idle frames before serial Start."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import probe_music_c108_native_1225 as Base

H=lambda b:sha256(b).hexdigest()


def main(a):
 a.output.mkdir(parents=True,exist_ok=True);path=a.output/'receipt.json'
 assert not path.exists(),'Use only a new unqualified timing root'
 q=dict(rows=[],timing_trials=[],adapter_source_SHA256=H(Path(__file__).read_bytes()),
  base_source_SHA256=H(Path(Base.__file__).read_bytes()))
 def save():
  t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
 save();original=Base.script
 for delay in a.delays:
  q['active_delay_frames']=delay;save();before=len(q['rows'])
  def script(*args):
   text=original(*args);marker='qm.confirm_frame=frame;'
   assert text.count(marker)==1
   return text.replace(marker,f'for n=1,{delay} do coroutine.yield()end\n '+marker,1)
  with patch.object(Base,'script',script):Base.main(a)
  q=json.loads(path.read_bytes());new=q['rows'][before:];assert len(new)==4
  for row in new:row['pre_Start_idle_frames']=delay
  q['timing_trials'].append(dict(idle_frames=delay,rows=[
   dict(name=r['name'],kind=r['kind'],music=r['qm']['music_probe'],images=r['image_SHA256'])for r in new]))
  save()
 q.update(timing_variants_completed=True,active_delay_frames=None,
  scope='Private native diagnostic: additional genuine idle frames before Start, actual input/NMI/PPU and exact images checked. No state writes, installation or universal timing qualification.')
 save();print('C108_NATIVE_TIMING_VARIANTS',len(q['timing_trials']),len(q['rows']),flush=True)


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
 p.add_argument('--delays',nargs='+',type=int,default=[1,2,7,15])
 for name in('module','expected'):p.add_argument('--'+name,required=True)
 for name in('layout','fallback','readers','public10','public11'):p.add_argument('--'+name,required=True,type=Path)
 a=p.parse_args();assert all(0<=d<=60 for d in a.delays);main(a)
