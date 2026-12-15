"""Private integration of qualified menu walking routes and earlier UI fixes."""
import compose_menu_ui_checkpoint_1214 as UI
import compose_menu_walk_preview_1214 as Walk


def compose(raw):
    image=Walk.compose(UI.compose(raw))
    assert UI.compose(Walk.compose(raw))==image
    return image


def inverse(raw):return UI.inverse(Walk.inverse(raw))
