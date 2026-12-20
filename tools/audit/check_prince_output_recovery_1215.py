"""Lifetime and fail/retry fixtures on the end-address byte decoder."""
import sys
import check_prince_verify_recovery_1215 as prior
import study_prince_output_end_1215 as build


if __name__ == '__main__':
    for name in sys.argv[1:]:
        prior.run(name, build=build, namespace='prince_output_end_1215',
                  expected_parent='9dbd3b4c6968f0922933134790a90776eaded443bb9ccff2a4f1d3666fcd9983')
