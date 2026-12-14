"""A/B all prior music rows, both SFX label endpoints and pitch events."""
import run_cv3_regression_1214 as R
import compose_celeste_host_1214 as C
if __name__=='__main__':
    R.OUT=C.OUT
    C.NAMES=()
    R.main(C,66,True)
