"""Private integration of qualified UI, lives reveal and cold-reader repairs.

Final late palettes and the CF reader remain separate until qualified.
"""
import compose_delta_menu_checkpoint_1214 as UI
import compose_lives_ready_1215 as Ready
import compose_thomas_lives_pose_1215 as Thomas
import compose_prince_cold_bit_reader_1215 as Prince
import compose_jay_steve_cold_bit_reader_1215 as JaySteve
import compose_menu_nmi_header_1215 as Header


def compose(raw):
    image=Ready.compose(UI.compose(raw),grant=True)
    image=Thomas.compose(image)
    image=Prince.compose(image)
    image=JaySteve.compose(image)
    return Header.compose(image,grant=True)


def inverse(raw):
    image=Header.inverse(raw,grant=True)
    image=JaySteve.inverse(image)
    image=Prince.inverse(image)
    image=Thomas.inverse(image)
    return UI.inverse(Ready.inverse(image,grant=True))
