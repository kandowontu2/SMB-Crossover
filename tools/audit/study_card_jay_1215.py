"""Private combined roster schedule and Jay/Steve decoder trial."""
import study_card_schedule_1215 as schedule
import study_jay_pass_1215 as decoder


def compose(raw):
    return decoder.compose(schedule.compose(raw))


def inverse(image):
    return schedule.inverse(decoder.inverse(image))
