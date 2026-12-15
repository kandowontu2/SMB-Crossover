"""Root adapter: invoke the explicit granted, still-private portrait layer."""
import json
from pathlib import Path
import compose_lives_chr_loan_1214 as P


def compose(raw):
    grant=json.loads(Path('docs/qa/ui-prg111-grant-1214.json').read_bytes())
    assert grant['granted']and grant['owners'][0]['capacity']==224
    return P.compose(raw,grant=True)


def inverse(raw):return P.inverse(raw,grant=True)
