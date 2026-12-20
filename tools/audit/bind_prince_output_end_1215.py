"""Bind the end-address decoder to the restored actor and native behavior."""
import sys
from pathlib import Path
import bind_prince_verify_read_1215 as prior
import study_prince_output_end_1215 as build
import check_prince_output_end_1215 as gate
import check_prince_output_recovery_1215 as recovery
import check_prince_output_repeat_1215 as repeat

PROOF = 'prince-output-end-qualification-1215.json'


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        prior.install.install(prior.install.ROOT/'docs/qa'/PROOF, build, prior.OUT,
                              'prince-output-end-delivery-1215.json')
    else:
        prior.qualify(build=build, namespace='prince_output_end_1215', proof_name=PROOF,
            expected_parent='9dbd3b4c6968f0922933134790a90776eaded443bb9ccff2a4f1d3666fcd9983',
            expected_child='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1',
            cuts=355, saved=10, extra_sources=[__file__, build.parent.parent.__file__,
                gate.__file__, recovery.__file__, repeat.__file__])
