"""Private CF cold-reader child on the qualified UI/lives integration."""
import compose_lives_ui_checkpoint_1215 as UI
import compose_cf_cold_put_loops_1215 as Cold


def compose(raw):return Cold.compose(UI.compose(raw))
def inverse(raw):return UI.inverse(Cold.inverse(raw))
