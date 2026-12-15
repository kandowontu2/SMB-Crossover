"""Private BGM picture integration; remaining source/native qualification required."""
import compose_menu_ui_checkpoint_1214 as UI
import compose_shared_ui_preview_1214 as Shared
import component_bgm_pictures_1214 as Browser


def compose(raw):return Browser.compose(Shared.compose(UI.compose(raw)))


def inverse(raw):return UI.inverse(Shared.inverse(Browser.inverse(raw)))
