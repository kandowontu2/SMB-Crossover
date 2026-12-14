"""A/B all prior music rows, both SFX label endpoints and pitch events."""
import run_cv3_regression_1214 as R
import compose_celeste_host_1214 as C
base=R.controller
def controller(*args):
    t=base(*args)
    return t.replace("'Audio advances once per physical frame '..name","'Cadence '..name..' '..ticks..'/'..nmis..' peak='..maxCycles..' frame='..frame")
if __name__=='__main__':
    R.OUT=C.OUT
    C.NAMES=()
    R.controller=controller
    R.main(C,66,True)
