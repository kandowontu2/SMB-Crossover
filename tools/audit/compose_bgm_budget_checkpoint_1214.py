"""Private BGM timing/floor integration; source and native checks remain required."""
import compose_bgm_ui_checkpoint_1214 as UI
import compose_menu_palette_budget_1214 as Budget
import compose_menu_preview_floor_1214 as Floor


def compose(raw):return Floor.compose(Budget.compose(UI.compose(raw)))


def inverse(raw):return UI.inverse(Budget.inverse(Floor.inverse(raw)))
