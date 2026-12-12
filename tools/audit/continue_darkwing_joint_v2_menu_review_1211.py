"""Complete the real SoundTestEnter -> build-page -> active-page fixture.

SoundTestEnter deliberately leaves state7. The owning title input builds the
page and publishes state8; only then does the existing normal-NMI browser gate
play music. Keep all previous failed finite fixture evidence and source pins.
"""
from pathlib import Path
from unittest.mock import patch

import continue_darkwing_joint_v2_cold_review_1211 as Cold


def main():
    run=Cold.Run;self=Path(__file__).resolve()
    Cold.SELF=self;Cold.SHA=run.C.H(self.read_bytes())
    invoke=run.T.N.invoke
    def menu_invoke(m,name,*args,**kwargs):
        result=invoke(m,name,*args,**kwargs)
        if name=='SoundTestEnter':
            assert run.T.N.get(m,'CrossoverMenuState')==7
            run.T.N.put(m,Mirror_PPUMASK=0,SavedJoypad1Bits=0,SavedJoypad2Bits=0)
            invoke(m,'CrossoverMenuInput')
            assert run.T.N.get(m,'CrossoverMenuState')==8
        return result
    with patch.object(run.T.N,'invoke',menu_invoke):Cold.main()


if __name__=='__main__':main()
