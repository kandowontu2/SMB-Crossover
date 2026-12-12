"""One bounded Mesen queue. Keep short empty-section profiles, no media."""
from unittest.mock import patch
import run_parodius_openings_1212 as Open

PARENT='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
B,H=Open.B,Open.H
NAME='SCROOGE MCDUCK'
NAMES=(NAME,'DARKWING DUCK','PIT','GB PIT',*(name for name in Open.NAMES if name!='DARKWING DUCK'))
BASE=B.ROOT/'build/scrooge-opening-base-1212/receipt.json'


def run(raw,mode,out,names=NAMES):
    with patch.object(Open,'PARENT',PARENT):
        return Open.run(raw,mode,out,names)


if __name__=='__main__':run(B.ROM.read_bytes(),'baseline',BASE)
