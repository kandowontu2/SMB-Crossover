"""Private Thomas portrait-origin probe on the ready/UI parent."""
import compose_ready_ui_checkpoint_1215 as UI
import compose_thomas_lives_pose_1215 as Thomas


def compose(raw):return Thomas.compose(UI.compose(raw))
def inverse(raw):return UI.inverse(Thomas.inverse(raw))
