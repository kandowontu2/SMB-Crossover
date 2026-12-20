"""Inspect current actor reader domains for the existing CHR331 font decoder."""
import inspect
import json
import audit_cf_carrier_readers_1214 as source


def review(raw):
    text = inspect.getsource(source.review).split('    # The preexisting graphics publisher', 1)[0]
    text += '    return dict(tables=tables,more=more,domains=domains)\n'
    scope = dict(vars(source), TARGET={331})
    exec(compile(text, __file__+'::current-tables', 'exec'), scope)
    record = scope['review'](raw)
    hits = {name: values for name, values in record['domains'].items() if 331 in values}
    print(json.dumps(dict(current_SHA256=source.H(raw), actor_domain_hits=hits,
        domains=len(record['domains']), scoped_proof_only=True,
        music_and_native_transport_not_qualified=True), indent=2), flush=True)
    return record, hits


if __name__ == '__main__':
    review(source.Resident.M.ROM.read_bytes())
