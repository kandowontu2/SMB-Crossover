"""Private integration of the two source/native-qualified loading/music layers."""
import visible_boot_splash_native_1214 as Splash
import zelda2_workspace_native_1214 as Zelda


def compose(raw):return Splash.compose(Zelda.compose(raw))


def inverse(raw):return Zelda.inverse(Splash.inverse(raw))
