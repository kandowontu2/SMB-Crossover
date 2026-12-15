"""Private integration: qualified UI checkpoint, atomic CHR guard and right silhouettes.

The organized BGM pictures and idle walking animation are not included.
"""
import compose_verified_ui_checkpoint_1214 as UI
import compose_menu_chr_atomicity_1214 as Atomic
import compose_menu_right_silhouettes_1214 as Facing


def compose(raw):
    image=Facing.compose(Atomic.compose(UI.compose(raw)))
    assert UI.compose(Atomic.compose(Facing.compose(raw)))==image
    return image


def inverse(raw):return UI.inverse(Atomic.inverse(Facing.inverse(raw)))
