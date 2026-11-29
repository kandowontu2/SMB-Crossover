"""Compare actual cold-to-X404 Prince CPU routes; stdout, no gameplay seeds."""
import json
import argparse
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import compose_prince_pipe_face_1126 as Fix
import check_prince_pipe_controls_1123 as Replay


def prefix(raw,walk_contact=False):
    Game,N=Replay.Game,Replay.Game.N
    packet=SimpleNamespace(extract=Replay.packet,COOKIE=Replay.Lift.Packet.COOKIE)
    with patch.object(Game,'proof_parent',Replay.packet),patch.object(Game,'Replay',SimpleNamespace(Packet=packet)):
        model,opening=Game.cold(raw)
    text=Replay.controller(raw,9)
    before='local function probeTick(s)'
    assert text.count(before)==1
    if walk_contact:
        text=text.replace(before,'''local faceStart=nil
local faceMin=65535
local faceMax=0
local faceSourceMax=0
local function probeTick(s)
 do
  pad=1
  if s.x>=430 and read(0x782)>0 then faceStart=faceStart or commits end
  if faceStart then
   faceMin=math.min(faceMin,s.x);faceMax=math.max(faceMax,s.x)
   faceSourceMax=math.max(faceSourceMax,source(0x60f)+256*source(0x610))
   if commits-faceStart>=64 then
    final=probeState(s);final.hold_min=faceMin;final.hold_max=faceMax;final.source_max=faceSourceMax
    finish(faceMin>=431 and faceMax<=434 and s.hp==5 and s.lives==2,'Source native wall hold64');return
   end
  end
  if commits-changedAt>=350 then final=probeState(s);finish(false,'Source native wall hold timeout')end
  return
 end
''',1)
    else:
        text=text.replace(before,before+"\n if s.x>=404 then final=probeState(s);finish(true,'Actual source prefix404');return end\n",1)
    Base=N.NesMPU;events=[]
    class Trace(Base):
        def step(self):
            if self.memory is model and self.pc in(0xA8A7,0xA9B3,0xA9F3,0xAA51)and model.rawtags[1]==3:
                if len(events)<48:
                    s=model.ram[2]
                    events.append(dict(pc=hex(self.pc),A=self.a,X=self.x,Y=self.y,SP=self.sp,
                        x=N.get(model,'Player_X_Position')+256*N.get(model,'Player_PageLoc'),
                        source=int.from_bytes(s[0x60f:0x611],'little'),action=s[0x616],mode=s[0x618],
                        timer=N.get(model,'SideCollisionTimer'),pad=model[0xDC],side=model[0x6EBA]))
            return super().step()
    with patch.object(Game,'controller',lambda image:text),patch.object(N,'NesMPU',Trace):
        proof=Game.route(model,raw,800)
    return dict(ROM_SHA256=Fix.H(raw),opening=opening,proof=proof,first_events=events)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--candidate-only',action='store_true');parser.add_argument('--walk-contact',action='store_true');args=parser.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    import compose_prince_fourth_landing_1129 as Landing
    if Fix.H(raw)==Landing.CANDIDATE:
        raw=Landing.inverse(raw)
    assert Fix.H(raw)==Fix.PARENT
    for image in((Fix.compose(raw),)if args.candidate_only else(raw,Fix.compose(raw))):
        q=prefix(image,args.walk_contact)
        print(json.dumps(q,separators=(',',':')),flush=True)
