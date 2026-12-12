"""Stage the Ryu reader and world-effects fixes on the full December 12 playlists."""
import compose_legacy_area_music_1211 as Legacy
import compose_area_music_1211 as Area
import compose_ryu_class_fast_1211 as Fast
import patch_ryu_status_return_bank_v3_1211 as Effects

ROOT,H,Joint,Base,Ry,program=Fast.ROOT,Fast.H,Fast.Joint,Fast.Base,Fast.Ry,Fast.program
PARENT='a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
PIN='9997c7050059f31075038393f41f7776e797da2e115db1b69038f5616344edec'


def compose(raw):
    assert H(raw)==PARENT
    parent=Area.inverse(Legacy.inverse(raw))
    trial=Effects.apply(Fast.compose(parent))
    dw=program()['symbols']['JDwTracks']
    result=Legacy.apply_tables(Area.apply_tables(trial,dw_table=dw))
    assert H(result)==PIN and len(result)==len(raw)
    assert raw[:16]==result[:16] and result[1048592:]==raw[1048592:]
    return result


def inverse(image):
    assert H(image)==PIN
    dw=program()['symbols']['JDwTracks']
    trial=Area.apply_tables(Legacy.apply_tables(image,True),True,dw)
    parent=Fast.inverse(Effects.inverse(trial))
    raw=Legacy.compose(Area.compose(parent))
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=Joint.ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
