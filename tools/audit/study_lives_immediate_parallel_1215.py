"""Private comparison retaining immediate map writes and original portrait code."""
import study_lives_reset_parallel_1215 as Reset
import study_lives_stride_fill_1215 as Stride

def compose(raw):return Reset.compose(Stride.compose(raw))
def inverse(image):return Stride.inverse(Reset.inverse(image))
