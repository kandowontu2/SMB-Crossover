"""Private Prince/CF loading-speed children; final qualification separate.

Apply to the verified0a43 UI build. Each local transform accepts disjoint
children; reversing both restores that exact UI build without a ROM backup.
"""
import compose_prince_byte_restore_1215 as Prince
import compose_cf_cold_batch_1215 as CF


def compose(raw):return CF.compose(Prince.compose(raw))
def inverse(raw):return Prince.inverse(CF.inverse(raw))
