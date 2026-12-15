"""Private character-select NMI timing probe; not delivery-qualified."""
import compose_delta_menu_checkpoint_1214 as UI
import compose_menu_nmi_header_1215 as Header


def compose(raw):return Header.compose(UI.compose(raw),grant=True)
def inverse(raw):return UI.inverse(Header.inverse(raw,grant=True))
