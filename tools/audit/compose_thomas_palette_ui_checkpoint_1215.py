"""Private Thomas late-palette child on the current combined integration."""
import compose_lives_ui_checkpoint_1215 as UI
import compose_thomas_lives_palette_1215 as Palette


def compose(raw):return Palette.compose(UI.compose(raw))
def inverse(raw):return UI.inverse(Palette.inverse(raw))
