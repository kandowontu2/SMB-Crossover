"""Apply Prince lifetime and full failure/retry fixtures to the new transfer."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import check_prince_stage_recovery_1215 as old
import study_prince_verify_read_1215 as build
from qualify_cf_history_cursor_1215 import adapt
LifeReadBus = old.lifetime.Base.Bus


def life_read(self, at):
    value = LifeReadBus.__getitem__(self, at)
    if getattr(self, 'life_armed', False) and isinstance(at, int) and self.private_offset(at) in range(254):
        if self.ram[2][old.mount.CONFIG_INDEX & 8191] == 32 and self.prince_point in ((2, old.mount.DATA_OP), (2, old.mount.DATA_OP+2)):
            mode = self.ram[2][old.mount.DATA_OP & 8191]
            key = 'verify' if mode == 0xc9 else 'copy_compare'
            self.life_mount_reads[key][at & 8191] += 1
    return value


class MountBus(old.mount.Bus):
    def __getitem__(self, at):
        value = super().__getitem__(at)
        fault = getattr(self, 'mount_fault', None)
        if fault and isinstance(at, int) and fault[0] == 'readback' and at == 0xc000+fault[1] and self.mount_context():
            if self.prince_point == (2, old.mount.DATA_OP+2) and self.ram[2][old.mount.DATA_OP & 8191] == 0xc9:
                self.mount_fault_reads += 1
                return value ^ 1
        return value


def run(name, build=build, namespace='prince_verify_read_1215',
        expected_parent='9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4'):
    raw = build.I.T.ROM.read_bytes()
    parent = build.H(raw)
    assert parent == expected_parent
    data = json.loads(old.gate.OUT.read_bytes())
    q = data[namespace]
    assert q['parent'] == parent and q['image'] == build.H(build.compose(raw))
    assert q['source'] == build.H(Path(build.__file__).read_bytes())
    fixture = dict(lifetime=old.lifetime, mount=old.mount, faults=old.faults)[name]
    codec = build.parent.codec if hasattr(build.parent, 'codec') else build.parent.parent.codec
    trial = SimpleNamespace(Build=codec.Build, P=build.P, H=build.H,
        compose=build.compose, inspect=build.inspect, __file__=build.__file__)
    with (patch.object(fixture, 'Change', trial), patch.object(trial.Build.C, 'INSTALLED', parent),
          patch.object(build.I.Base, 'Transport', build.I.Transport),
          patch.object(build.I.Cold.C, 'compatibility', trial.Build.compatibility)):
        if name == 'mount':
            with patch.object(fixture, 'Bus', MountBus):
                result = fixture.run(old.Receipt())
        elif name == 'lifetime':
            # Keep the write and immediate comparison, then count one genuine
            # independent reread from the new C9/real-CMP pair.
            check = adapt(fixture, fixture.run, [
                ("m.life_mount_reads['verify']==Counter({i:2 for i in range(254)})",
                 "m.life_mount_reads['verify']==Counter({i:1 for i in range(254)})"),
                ('independently reread and compared twice', 'independently reread and compared once')])
            with patch.object(fixture.Bus, '__getitem__', life_read):
                result = check(old.Receipt())
        else:
            result = fixture.run(old.Receipt())
    assert result['passed'] and result['candidate_SHA256'] == q['image']
    latest = json.loads(old.gate.OUT.read_bytes())
    latest[namespace][name] = result
    old.gate.OUT.write_text(json.dumps(latest))


if __name__ == '__main__':
    for name in sys.argv[1:]:
        run(name)
