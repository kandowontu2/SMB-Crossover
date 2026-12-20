"""Reached byte-decoder and transfer cuts for the end-address prototype."""
import check_prince_verify_read_1215 as gate
import study_prince_output_end_1215 as build


if __name__ == '__main__':
    gate.run(build=build, namespace='prince_output_end_1215', extra_scope=True,
             expected_parent='9dbd3b4c6968f0922933134790a90776eaded443bb9ccff2a4f1d3666fcd9983',
             frames_saved=10)
