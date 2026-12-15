"""Exact private integration for the next UI nightly; qualification pending.

No installer or ROM output here. Keep every child inverse before its parent.
"""
import compose_lives_ui_checkpoint_1215 as Core
import compose_thomas_lives_palette_1215 as Thomas
import compose_rogue_status_partial_1215 as RogueFunding
import compose_lives_rogue_palette_1215 as Rogue
import compose_cf_cold_put_loops_1215 as CF


def compose(raw):
    image=Thomas.compose(Core.compose(raw))
    image=RogueFunding.compose(image)
    image=Rogue.compose(image)
    return CF.compose(image)


def inverse(raw):
    image=CF.inverse(raw)
    image=Rogue.inverse(image)
    image=RogueFunding.inverse(image)
    return Core.inverse(Thomas.inverse(image))
