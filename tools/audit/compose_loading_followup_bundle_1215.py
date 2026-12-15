"""Disjoint loading-speed children of the verified b27 Downloads build.

This local wrapper is reversible without a ROM backup. Source/native
qualification and final Downloads delivery are recorded separately.
"""
import compose_common_cold_verify_pair_1215 as Common
import compose_jay_steve_byte_group_1215 as Jay
import compose_wwf_cold_pair_copy_1215 as WWF


def compose(raw):
    return Common.compose(WWF.compose(Jay.compose(raw)))


def inverse(raw):
    return Jay.inverse(WWF.inverse(Common.inverse(raw)))
