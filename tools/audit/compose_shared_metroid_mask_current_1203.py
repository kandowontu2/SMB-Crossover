"""Strict native-harness ABI around the frozen62B source constructor."""
import compose_shared_metroid_mask_selector_1203 as Frozen

ROOT=Frozen.ROOT
PARENT=Frozen.PARENT
CURRENT_PARENT=PARENT
CANDIDATE='2f64071b2fe05e7b375b35cfbb66cde09a0428c669b506cd8d2c55e6e9d64878'
QUALIFIED=False
H=Frozen.H
off=Frozen.off


def compose(raw):
    result=Frozen.compose(raw)
    assert H(result)==CANDIDATE
    return result


def inverse(image,expected_parent=PARENT):
    assert H(image)==CANDIDATE
    return Frozen.inverse(image,expected_parent)


def static_extents():return Frozen.static_extents()


def describe(raw):
    result=Frozen.describe(raw)
    assert result['candidate_SHA256']==CANDIDATE
    return result
