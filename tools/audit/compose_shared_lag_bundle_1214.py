"""Compose the qualified CF, Sonic, Bowser and shared empty-actor layers.

CF's packed layer has a strict delivered parent, so apply it first and undo
it last. No install or file output. Source/root native qualifications retain
their individual scopes in the current lag receipt.
"""
import compose_cf_packed_tail_lag_1214 as CF
import compose_sonic_contact_exit_1214 as Sonic
import compose_bowser_warm_header_1214 as Bowser
import compose_shared_empty_actor_1214 as Empty


def transform(raw, reverse=False):
    raw = bytes(raw)
    if reverse:
        return CF.transform(Sonic.transform(Bowser.transform(Empty.transform(raw, True), True), True), True)
    result = Empty.transform(Bowser.transform(Sonic.transform(CF.transform(raw))))
    # The three outer local layers must commute and preserve CF's fixed art.
    assert result == Sonic.transform(Bowser.transform(Empty.transform(CF.transform(raw))))
    assert result[1048592 + 950 * 1024:1048592 + 969 * 1024] == raw[1048592 + 950 * 1024:1048592 + 969 * 1024]
    return result
