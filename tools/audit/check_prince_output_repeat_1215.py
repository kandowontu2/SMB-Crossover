"""Three controller lives with the end-address decoder."""
import runpy
import sys
from unittest.mock import patch
import study_prince_output_end_1215 as trial


if __name__ == '__main__':
    with (patch.dict(sys.modules, study_lives_mirror_palette_1215=trial),
          patch.object(sys, 'argv', [__file__, '--mirror', *sys.argv[1:]])):
        runpy.run_module('study_lives_phase_cost_1215', run_name='__main__')
