"""Private corrected menu: timing, blue frame and all101 foot alignment."""
import compose_palette_ui_checkpoint_1214 as UI
import compose_menu_preview_alignment_1214 as Alignment


def compose(raw):return Alignment.compose(UI.compose(raw))


def inverse(raw):return UI.inverse(Alignment.inverse(raw))
