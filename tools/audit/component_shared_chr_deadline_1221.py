"""Shared129-byte CHR publisher only; no coroutine or loading changes."""
import study_jay_menu_deadline_1215 as Deadline


def compose(raw):
    image=Deadline.local(raw)
    assert Deadline.local(image,True)==raw
    return image


def inverse(image,raw):
    restored=Deadline.local(image,True)
    assert restored==raw
    return restored
