"""Private complete menu integration; final native/receipt qualification pending."""
import compose_menu_ui_checkpoint_1214 as UI
import compose_shared_ui_preview_1214 as Shared
import component_bgm_delta_queue_1214 as Browser
import component_bgm_queue_fence_1214 as Fence
import compose_menu_palette_budget_1214 as Budget
import compose_menu_preview_alignment_1214 as Alignment
import compose_menu_preview_floor_1214 as Floor
import json
from pathlib import Path
from hashlib import sha256

H=lambda b:sha256(b).hexdigest()
BASE='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8'
PROOF=Path(__file__).resolve().parents[2]/'docs/qa/ui-menu-delivery-1215.json'
_BROWSER_JOURNAL=None
_LAST_IMAGE=None


def compose(raw):
    global _BROWSER_JOURNAL,_LAST_IMAGE
    if _LAST_IMAGE==H(raw):return bytes(raw)
    if PROOF.exists():
        proof=json.loads(PROOF.read_bytes())
        if proof.get('image')==H(raw):
            _BROWSER_JOURNAL=proof['browser_journal'];_LAST_IMAGE=H(raw);return bytes(raw)
    assert H(raw)==BASE,'Use the exact qualified parent or recorded final image'
    parent=Shared.compose(UI.compose(raw));built=Browser.build(parent)
    _BROWSER_JOURNAL=built['journal']
    image=Floor.compose(Alignment.compose(Fence.compose(Budget.compose(built['image']))))
    _LAST_IMAGE=H(image)
    return image


def inverse(raw):
    if H(raw)==BASE:return bytes(raw)
    records=_BROWSER_JOURNAL
    if records is None:
        proof=json.loads(PROOF.read_bytes());assert proof['image']==H(raw)
        records=proof['browser_journal']
    image=Budget.inverse(Fence.inverse(Alignment.inverse(Floor.inverse(raw))))
    result=UI.inverse(Shared.inverse(Browser.inverse(image,records)))
    assert H(result)==BASE
    return result


def browser_journal():
    assert _BROWSER_JOURNAL is not None,'Compose the exact parent first'
    return _BROWSER_JOURNAL
