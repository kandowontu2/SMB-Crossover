"""Root-native adapter for the explicitly granted reset-only splash.

No emulator/ROM/output writer. profile_boot_native_1214 can import this
adapter; root owns captures, actual title observation and warm-reset tests.
"""
import compose_visible_boot_splash_1214 as C
import profile_boot_native_1214 as Profile

def compose(raw):return C.compose(raw,grant=True)
def inverse(raw):return C.inverse(raw,grant=True)
def controller(image):return Profile.controller(image)
