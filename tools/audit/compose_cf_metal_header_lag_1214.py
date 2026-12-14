"""Compose the disjoint qualified CF and Metal initialized-header layers."""
import compose_cf_header_lag_1214 as CF
import compose_metal_warm_header_1214 as Metal


def transform(raw, reverse=False):
    raw = bytes(raw)
    if reverse:
        result = Metal.transform(CF.transform(raw, reverse=True), reverse=True)
        assert transform(result) == raw
        return result
    result = CF.transform(Metal.transform(raw))
    assert result == Metal.transform(CF.transform(raw)), 'Disjoint layer order'
    assert Metal.transform(CF.transform(result, reverse=True), reverse=True) == raw
    return result
