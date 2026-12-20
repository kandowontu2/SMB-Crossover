"""Apply the shared fetch after the Gimmick cache layout has been verified."""
import study_music_fetch_1215 as fetch
import study_gimmick_refill_1215 as refill


def compose(raw):
    return fetch.change(refill.compose(raw))


def inverse(image):
    return refill.inverse(fetch.restore(image))
