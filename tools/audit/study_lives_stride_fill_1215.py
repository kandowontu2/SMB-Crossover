"""Private combined timing trial only."""
import study_lives_strides_1215 as Stride
import study_lives_fill_1215 as Fill

def compose(raw):
    return Fill.transform(Stride.compose(raw),False)

def inverse(image):
    return Stride.inverse(Fill.transform(image,True))
