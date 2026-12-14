"""Uniform native-qualification adapter for the frozen two-query Sonic layer."""
import compose_sonic_two_query_exit_1214 as Layer


def transform(raw,reverse=False):
    return Layer.inverse(raw) if reverse else Layer.compose(raw)
