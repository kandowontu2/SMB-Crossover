"""Isolate the late-card music queue on the five-bank reset build."""
import study_lives_early_music_1215 as music


def compose(raw):
    return music.change(raw, False)


def inverse(image):
    return music.change(image, True)
