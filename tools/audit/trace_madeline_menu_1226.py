"""Inspect the current menu's real Mario-family Select writer in memory."""
from pathlib import Path
from unittest.mock import patch
import run_roster_empty_cadence_1122 as R

def run():
    raw=Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    b=dict(R.Authority.scoped_load(R.Authority.AUTHORITY),raw=raw)
    I=R.Census.I
    from collections import deque
    recent=deque(maxlen=20)
    def watch(c):
        m=c.memory
        if c.pc<0x8000:return
        tag=m.rawtags[(c.pc-0x8000)//8192]
        recent.append((tag,hex(c.pc),bytes(m[c.pc+j]for j in range(3)).hex()))
        if m[c.pc]in(0x8d,0x8e,0x8c,0xee):
            a=m[c.pc+1]+256*m[c.pc+2]
            if a in(0x730a,0x5fe5):print('WRITE',hex(a),c.a,list(recent),flush=True)
    m=I.UI.seed(b,0)
    for i in range(10):
        print('STATE',i,R.Census.menu_name(m)[0],I.N.get(m,'MarioVariant'),I.N.get(m,'FmAlts'),flush=True)
        I.N.put(m,VRAM_Buffer1_Offset=0,CrossoverMenuButtons=0,SavedJoypad1Bits=32,SavedJoypad2Bits=0)
        I.UI.F.invoke(m,'CrossoverMenuInput',watch=watch)

if __name__=='__main__':run()
