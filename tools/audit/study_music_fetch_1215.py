"""Private faster fragment reader for generic extended music loads."""
import compose_zelda2_loader_workspace_1214 as workspace
import study_lives_mirror_palette_1215 as parent

START = 0xda85
AT = workspace.EXT + START - workspace.MAIN


def reader():
    old = bytes.fromhex(
        'ad26da0d27dad0698a48ae67d7bd68d729038d3051bd07db8d27518d2b512c0220'
        'bd68d74a4a4a4a4a48091c8d0620bd68d7291c0a0a0a8d062049ff1869018d26da'
        '68490369008d27daad0720e010901bad07208d26daad07208d27daad07209d07dbad07209d68d7'
        '4cf4daee67d768aaad072048ad26dad003ce27dace26da6860')
    assert old[:8] == bytes.fromhex('ad26da0d27dad069')
    assert old[-25:] == bytes.fromhex('4cf4daee67d768aaad072048ad26dad003ce27dace26da6860')
    # Nonzero low byte goes to DB00. Nonzero high alone borrows at DAFD.
    # The fragment switch moves two bytes intact including its relative BCC.
    # After a switch restore X and check the new low byte before decrement.
    new = (bytes.fromhex('ad26dad076ad27dad06e') + old[8:-25] +
           bytes.fromhex('4cf6daee67d768aaad26dad003ce27dace26daad072060'))
    assert len(new)==len(old)
    return old,new


def change(base):
    old,new = reader()
    assert base.startswith(old,AT)
    return base[:AT]+new+base[AT+len(old):]


def restore(image):
    old,new = reader()
    assert image.startswith(new,AT)
    return image[:AT]+old+image[AT+len(new):]


def compose(raw):
    return change(parent.compose(raw))


def inverse(image):
    return parent.inverse(restore(image))
