"""Root native aggregate of repeated hidden-portrait DMA, no image files."""
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from hashlib import sha256
import argparse,json
import component_jay_quota92_current_1221 as Component
import probe_jay_fifo_visible_1215 as Visible

ORIGINAL=Visible.controller


def controller(*args,**kwargs):
    text=ORIGINAL(*args,**kwargs);marker='local hardwareNmiStart=nil'
    assert text.count(marker)==1
    hook='''
qm.pending_dma={count=0,all_Y_hidden=0,hardware_already_identical=0,source_pages={},different_examples={}}
emu.addMemoryCallback(guarded(function(a,value)
 if jayJob()~=1 then return end
 local q=qm.pending_dma;q.count=q.count+1
 local hidden=true;local same=true
 for i=0,255 do
  local source=r(value*256+i)
  if i%4==0 and source<240 then hidden=false end
  if source~=emu.read(i,emu.memType.nesSpriteRam)then same=false end
 end
 if hidden then q.all_Y_hidden=q.all_Y_hidden+1 end
 if same then q.hardware_already_identical=q.hardware_already_identical+1 end
 local key=tostring(value);q.source_pages[key]=(q.source_pages[key]or 0)+1
 if not same and #q.different_examples<4 then
  q.different_examples[#q.different_examples+1]={frame=frame,page=value,hidden=hidden,task=r(0x73f),mask=hardwareMask}
 end
end),emu.callbackType.write,0x4014)
'''
    return text.replace(marker,hook+'\n'+marker,1)


def run(out):
    with patch.object(Visible,'controller',controller),redirect_stdout(StringIO()):
        q=Visible.run(out,Component,'JAY MCCRAY',save_images=False)
    profile=q['receipt']['qm']['pending_dma']
    assert q['checks']['final_card_exact']and q['checks']['loading_crop_stable']and profile['count']>0
    q.update(profile_only=True,profile_passed=True,profile=profile,producer_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Actual4014 writes while genuine job1 is active. Matching hidden OAM measures an opportunity only; no DMA omission is implemented or qualified.')
    blob=(json.dumps(q,indent=2)+'\n').encode();(out/'receipt.json').write_bytes(blob)
    (Path(__file__).resolve().parents[2]/'docs/qa/jay-pending-dma-1221.json').write_bytes(blob)
    print('JAY_PENDING_DMA',profile,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
