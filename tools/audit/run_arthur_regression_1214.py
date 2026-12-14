"""Compare the prior 67-row music browser to the Arthur build."""
import run_cv3_regression_1214 as R
import compose_arthur_music_1214 as C
if __name__=='__main__':
    R.OUT=C.OUT
    C.NAMES=()
    R.main(C,67,True)
