"""Private positive native probe; cold fault/ISR qualification is separate."""
import compose_delta_menu_checkpoint_1214 as UI
import compose_jay_steve_cold_bit_reader_1215 as Cold


def compose(raw):return Cold.compose(UI.compose(raw))
def inverse(raw):return UI.inverse(Cold.inverse(raw))
