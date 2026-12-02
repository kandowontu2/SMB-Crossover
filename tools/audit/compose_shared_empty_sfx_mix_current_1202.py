"""UNQUALIFIED current1621 integration of the frozen empty-SFX component.

Memory-only composition. The frozen9D component has its own d553 source proof;
this wrapper pins the actual newer parent and exact commuting joint image.
No ROM write, installation, emulator or publishing API.
"""
from pathlib import Path

import compose_shared_empty_sfx_mix_1202 as Component
import compose_shared_sonic_epoch_exit_1202 as Epoch

PARENT='162150086b92963695fcf40a9b39791d1eaf5744d7d7f0f73c205092086c5216'
CANDIDATE='0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
QUALIFIED=False
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=Component.H
off=Component.off


def static_extents(raw=None):
 return Component.static_extents(raw)


def transform(raw,reverse=False):
 return Component.transform(raw,reverse)


def compose(raw):
 assert H(raw)==PARENT==Epoch.CANDIDATE,'Exact current1621 parent'
 image=Component.transform(raw)
 assert H(image)==CANDIDATE
 return image


def inverse(image,expected_parent=None):
 assert H(image)==CANDIDATE,'Exact current joint image'
 raw=Component.inverse(image,expected_parent=PARENT)
 if expected_parent is not None:assert H(raw)==expected_parent
 assert compose(raw)==bytes(image)
 return raw
