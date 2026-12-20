"""Private measurement of grouped reset with late map initialization."""
import study_lives_reset_parallel_1215 as Reset
import study_lives_late_map_1215 as Late

def compose(raw):return Reset.compose(Late.compose(raw))
def inverse(image):return Late.inverse(Reset.inverse(image))
