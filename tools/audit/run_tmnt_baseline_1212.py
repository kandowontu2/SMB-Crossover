"""Time the four turtle openings and verify other music on shared banks."""
from unittest.mock import patch
import run_scrooge_openings_1212 as Old
import run_wwf_continuous_1212 as Current

PARENT=Current.PIN
B,H=Old.B,Old.H
TURTLES=('LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO')
NAMES=(*TURTLES,*Old.NAMES,'MARIO','MEGA MAN')
OUT=B.ROOT/'build/tmnt-baseline-1212/receipt.json'


def run(raw,mode,out,names=NAMES):
    with patch.object(Old.Open,'PARENT',PARENT):
        return Old.Open.run(raw,mode,out,names)


if __name__=='__main__':run(B.ROM.read_bytes(),'baseline',OUT)
