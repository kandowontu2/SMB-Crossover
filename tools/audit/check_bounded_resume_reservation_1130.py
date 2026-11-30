"""Exercise bounded-runner capacity/cleanup behavior with in-memory fixtures.

No child commands, filesystem fixtures, screenshots or output files are made.
Full workspace capacity must permit an existing full task to overwrite its
own files, while fresh growth and qualified-root reuse must still be refused.
"""
from contextlib import ExitStack
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run_bounded_build_v1 as Runner


def case(name, *, resume, initial=2, file_cap=2, global_files=None,
         full_bytes=False, qualified=False, grow=False, success=True):
    G = Runner.G
    root = (G.BUILD/'virtual-reservation-fixture').resolve()
    files = {root/f'original{i}.bin' for i in range(initial)}
    original_files = set(files)
    initial_bytes = G.TASK_BYTES if full_bytes else 16*initial
    budget = G.TASK_BYTES-initial_bytes
    used_bytes = G.BUILD_BYTES-budget
    used_files = G.BUILD_FILES if global_files is None else global_files
    state = dict(started=False, killed=[], reservations=[], running=False)
    originals = (Path.exists, Path.is_dir, Path.is_file, Path.rglob, Path.unlink)

    def exists(p):
        if p == root:
            return resume
        if p == root/'source-stage.json':
            return qualified
        if p.is_relative_to(root):
            return p in files
        return originals[0](p)

    def inventory(p, byte_cap, count_cap):
        assert Path(p) == root
        if len(files) > count_cap:
            raise G.BuildStorageExceeded('Owned virtual file cap exceeded')
        assert initial_bytes <= byte_cap
        return initial_bytes, len(files)

    def preflight(*, reserved_bytes=0, reserved_files=0, **kwargs):
        state['reservations'].append((reserved_bytes, reserved_files))
        if used_bytes+reserved_bytes > G.BUILD_BYTES or (
                used_files+len(files)-len(original_files)+reserved_files > G.BUILD_FILES):
            raise G.BuildStorageExceeded('Virtual global capacity exceeded')
        return {}

    def spawn(command, **kwargs):
        assert command == ['virtual-owned-command']
        state['started'] = state['running'] = True
        if grow:
            files.add(root/'new.bin')
        return SimpleNamespace(pid=1234567, stdout=iter(()),
            poll=lambda: None if grow and state['running'] else 0,
            wait=lambda **k: 0)

    def kill(command, **kwargs):
        assert command == ['taskkill', '/PID', '1234567', '/T', '/F']
        state['killed'].append(command)
        state['running'] = False

    def unlink(p, *args, **kwargs):
        assert p == root/'new.bin' and p not in original_files
        files.remove(p)

    argv = ['run_bounded_build_v1.py', '--output', str(root),
            '--max-files', str(file_cap), '--timeout', '5']
    if resume:
        argv.append('--resume')
    argv += ['--', 'virtual-owned-command']
    with ExitStack() as stack:
        replacements = (
            (Path, 'exists', exists),
            (Path, 'is_dir', lambda p: True if p == root else originals[1](p)),
            (Path, 'is_file', lambda p: p in files if p.is_relative_to(root) else originals[2](p)),
            (Path, 'rglob', lambda p, pattern: iter(sorted(files)) if p == root else originals[3](p, pattern)),
            (Path, 'unlink', unlink),
            (G, 'inventory', inventory), (G, 'preflight', preflight),
            (Runner.subprocess, 'Popen', spawn), (Runner.subprocess, 'run', kill),
            (Runner.sys, 'argv', argv))
        for owner, attribute, value in replacements:
            stack.enter_context(patch.object(owner, attribute, value))
        try:
            result = Runner.main()
            assert result == 0 and success, (name, result)
        except (G.BuildStorageExceeded, AssertionError) as exc:
            if success:
                raise
            if qualified:
                assert isinstance(exc, AssertionError) and 'Qualified output' in str(exc)
            elif grow:
                assert 'Owned virtual file cap exceeded' in str(exc)
            else:
                assert 'Virtual global capacity exceeded' in str(exc)
    assert files == original_files, (name, 'Existing files changed')
    assert bool(state['started']) == (success or grow)
    assert bool(state['killed']) == grow
    return dict(name=name, passed=True, started=state['started'],
                owned_tree_kills=len(state['killed']), reservations=state['reservations'])


def main():
    assert Runner.os.name == 'nt', 'This exercises the Windows process-tree path'
    rows = [
        case('resume at full file capacity', resume=True),
        case('resume at full byte and file capacity', resume=True, full_bytes=True),
        case('fresh output still reserves new capacity', resume=False, initial=0,
             file_cap=1, success=False),
        case('resume cannot promise excess file growth', resume=True,
             file_cap=3, success=False),
        case('only remaining task growth reserved', resume=True,
             file_cap=3, global_files=Runner.G.BUILD_FILES-1),
        case('qualified output still immutable', resume=True, qualified=True, success=False),
        case('overgrowth kills owned tree and retains existing files', resume=True,
             global_files=Runner.G.BUILD_FILES-1, grow=True, success=False),
    ]
    print(json.dumps(dict(passed=True, cases=rows, real_files=0, real_processes=0,
                         limits_changed=False)), flush=True)


if __name__ == '__main__':
    main()
