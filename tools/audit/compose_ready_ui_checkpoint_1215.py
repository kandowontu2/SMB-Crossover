"""Private ready/DK palette integration; remaining lives repairs are separate."""
import compose_delta_menu_checkpoint_1214 as UI
import compose_lives_ready_1215 as Ready


def compose(raw):return Ready.compose(UI.compose(raw),grant=True)
def inverse(raw):return UI.inverse(Ready.inverse(raw,grant=True))
