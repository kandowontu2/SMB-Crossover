"""Verified intermediate only: names, six portraits, music workspace and splash.

Does not contain the unfinished global portrait/layout or revised BGM browser.
"""
import compose_lives_ui_bundle_1214 as Lives
import compose_splash_zelda2_candidate_1214 as Loading


def compose(raw):
    image=Loading.compose(Lives.compose(raw))
    assert Lives.compose(Loading.compose(raw))==image
    return image


def inverse(raw):return Lives.inverse(Loading.inverse(raw))
