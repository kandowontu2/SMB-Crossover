"""NMI sample on unmodified ordinary 1-1 openings. No frame captures."""
from unittest.mock import patch
import run_parodius_openings_1212 as Open
import compose_pit_core_1212 as C

NAMES=C.NAMES+Open.NAMES
OUT=C.ROOT/'build/pit-openings-base-1212/receipt.json'


def run(image,mode,out,names=NAMES):
    with patch.object(Open,'PARENT',C.PARENT):
        return Open.run(image,mode,out,names)


if __name__=='__main__':
    import sys
    import compose_pit_area_1212 as Host
    if sys.argv[1:]==['--candidate']:
        run(Host.compose(Host.parent()),'candidate',C.ROOT/'build/pit-openings-1212/receipt.json')
    else:run(C.Gate.parent(),'baseline',OUT)
