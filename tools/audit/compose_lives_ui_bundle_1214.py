"""Private lives UI candidate; explicit granted portrait and canonical text layers."""
import compose_lives_chr_loan_1214 as Portrait
import compose_roster_canonical_names_1214 as Names


def compose(raw):
    image=Names.compose(Portrait.compose(raw,grant=True))
    assert Portrait.compose(Names.compose(raw),grant=True)==image
    return image


def inverse(raw):return Portrait.inverse(Names.inverse(raw),grant=True)
