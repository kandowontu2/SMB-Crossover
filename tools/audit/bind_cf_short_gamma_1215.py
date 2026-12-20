"""Bind the short-gamma trial using the CF-only controls and exact new costs."""
from pathlib import Path
import sys
from unittest.mock import patch
import bind_cf_direct_only_1215 as previous
import check_cf_short_gamma_1215 as trial

proof='cf-short-gamma-qualification-1215.json'

def qualify():
    raw=previous.D.T.B.ROM.read_bytes()
    image=trial.R.compose(raw)
    assert previous.D.H(raw)==trial.BASE and previous.D.H(image)==trial.IMAGE
    a,old=trial.trial.runs.program()
    b,new=trial.trial.program()
    assert old['Literal']==new['Literal']
    prefix=old['Literal']-0xa000
    assert a[:prefix]==b[:prefix]
    assert b[0x57:0x5d]==bytes.fromhex('8da17d8d1651')
    with patch.object(previous,'R',trial.R),patch.object(previous,'PROOF',proof):
        run=trial.Q.adapt(previous,previous.qualify,[
            ('343900','105702'),('(181,169)','(169,165)'),('(165,153)','(153,149)'),
            ('Twelve fewer','Four fewer'),
            ('files = [Path(__file__),','files = [Path(__file__), Path(binding), Path(tests), Path(direct),')
        ])
        run.__globals__.update(binding=__file__,tests=trial.__file__,direct=trial.trial.runs.__file__)
        run()

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        previous.D.install(previous.D.ROOT/'docs/qa'/proof,trial.trial,previous.OUT,'cf-short-gamma-delivery-1215.json')
    else:
        qualify()
