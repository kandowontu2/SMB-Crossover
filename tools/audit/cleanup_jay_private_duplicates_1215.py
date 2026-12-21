"""Remove only byte-identical, retained copies from named private study roots."""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[2]
BUILD=(ROOT/'build').resolve()
H=lambda b:sha256(b).hexdigest()
NAMES=('music-pair-copy-native-1221','music-pair-copy-bgm-1221',
       'karnov-header-hint-native-1221',
       'music-literal-batch-native-1221','music-literal-batch-bgm-1221',
       'karnov-header-hint-source-1221','lives-next-baseline-1221',
       'music-literal-inline-native-1221','music-literal-inline-bgm-1221',
       'music-shared-fetch-baseline-1221','music-shared-fetch-native-1221','music-shared-fetch-bgm-1221',
       'jay-compact-native-1215','jay-cooperative-faults-1215','jay-screen-identity-1215',
       'jay-fifo-visible-1215','jay-fifo-native-1215','jay-fifo32-native-1215',
       'jay-fifo-budget-native-1215','jay-stage-installed-1215','jay-fifo-quanta-1215',
       'jay-bg11-native-1215','steve-bg11-native-1215','jay-quota-native-1215',
       'steve-quota-native-1215','steve-stage-installed-1215',
       'jay-fifo-menu-1215','jay-fifo-menu-installed-1215','jay-fifo-menu-v3-1215',
       'jay-full-menu-1215','jay-menu-fast-alex-1215','jay-alex-menu-installed-1215',
       'menu-header-pixels-1215','jay-stage-calls-1215',
       'jay-deadline-alex-1215','jay-deadline-full-menu-1215',
       'jay-deadline-lives-1215','steve-deadline-lives-1215',
       'lives-shared-installed-1221','shared-chr-menu-1221',
       'shared-chr-lives-1221','shared-chr-bgm-1221',
       'jay-repaired-isr-1215','jay-repaired-faults-1215','prince-byte-native-1221',
       'prince-y-native-1221','prince-y-shared-1221',
       'lives-incremental-y-bgm-1221','lives-incremental-y-controls-1221',
       'lives-incremental-match-bgm-1221','prince-match-native-1221',
       'lives-incremental-match-controls-1221','music-entry-match-1221',
       'jay-quota92-current-native-1221','cf-fallthrough-installed-1221',
       'prince-control-immediate-1221','clear-current-installed-1221',
       'shared-clear-dummy-native-1221','shared-lives-clear-pair-1221',
       'cf-fallthrough-native-1221','lives-next-native-1221',
       'prince-next-repeat-1221','prince-immediate-native-1221',
       'lives-next-bgm-1221','lives-next-menu-1221','cf-elias-native-1221')
MIRRORS={'karnov-header-hint-nightly-qualification-1221':'karnov-header-hint-nightly-qualification-1221',
         'karnov-header-hint-nightly-delivery-1221':'karnov-header-hint-nightly-delivery-1221',
         'music-literal-batch-nightly-qualification-1221':'music-literal-batch-nightly-qualification-1221',
         'music-literal-batch-nightly-delivery-1221':'music-literal-batch-nightly-delivery-1221',
         'music-literal-inline-nightly-qualification-1221':'music-literal-inline-nightly-qualification-1221',
         'music-literal-inline-nightly-delivery-1221':'music-literal-inline-nightly-delivery-1221',
         'music-shared-fetch-nightly-qualification-1221':'music-shared-fetch-nightly-qualification-1221',
         'music-shared-fetch-nightly-delivery-1221':'music-shared-fetch-nightly-delivery-1221',
         'shared-chr-qualification-1221':'shared-chr-deadline-qualification-1221',
         'shared-chr-delivery-1221':'shared-chr-nightly-delivery-1221',
         'lives-incremental-match-qualification-1221':'lives-incremental-match-qualification-1221',
         'lives-incremental-match-delivery-1221':'lives-incremental-match-delivery-1221',
         'jay-quota92-dma-1221':'jay-pending-dma-1221',
         'lives-next-qualification-1221':'lives-next-qualification-1221',
         'lives-next-delivery-1221':'lives-next-delivery-1221',
         'cf-elias-nightly-qualification-1221':'cf-elias-nightly-qualification-1221',
         'cf-elias-nightly-delivery-1221':'cf-elias-nightly-delivery-1221'}


def main():
    removed=[];seen={}
    for name in NAMES+tuple(MIRRORS):
        directory=(BUILD/name).resolve();assert directory.is_relative_to(BUILD)
        for path in sorted(directory.glob('image-*.png')):
            assert path.resolve().parent==directory and not path.is_symlink()
            data=path.read_bytes();digest=H(data)
            if digest in seen:
                keeper=seen[digest];assert keeper.read_bytes()==data
                path.unlink()
                removed.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),SHA256=digest,
                    retained=keeper.relative_to(ROOT).as_posix()))
            else:seen[digest]=path
        path=directory/'receipt.json';keeper=ROOT/'docs/qa'/(MIRRORS.get(name,name)+'.json')
        if path.exists()and not keeper.exists():
            keeper.write_bytes(path.read_bytes())
        if path.exists()and keeper.exists():
            data=path.read_bytes();assert keeper.read_bytes()==data
            path.unlink()
            removed.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),SHA256=H(data),
                retained=keeper.relative_to(ROOT).as_posix()))
    # The census receipt stays live. Only its byte-identical exported summary
    # is disposable once the retained QA copy has been written.
    path=(BUILD/'roster-lives-costs-1221/summary.json').resolve()
    keeper=ROOT/'docs/qa/roster-lives-costs-1221.json'
    assert path.is_relative_to(BUILD)and not path.is_symlink()
    if path.exists():
        data=path.read_bytes();assert keeper.read_bytes()==data
        path.unlink()
        removed.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),SHA256=H(data),
            retained=keeper.relative_to(ROOT).as_posix()))
    record=ROOT/'docs/qa/jay-private-duplicate-cleanup-1215.json'
    prior=json.loads(record.read_bytes())if record.exists()else None
    q=dict(passed=True,scope='Only exact duplicate files in the named private roots; all unique images and retained QA receipts preserved.',
        removed=removed,freed_files=len(removed),freed_bytes=sum(q['bytes']for q in removed),
        source_SHA256=H(Path(__file__).read_bytes()))
    if prior:q['prior_runs']=prior.get('prior_runs',[])+[{k:v for k,v in prior.items()if k!='prior_runs'}]
    record.write_text(json.dumps(q,indent=2)+'\n')
    print('JAY_DUPLICATES_REMOVED',q['freed_files'],q['freed_bytes'],flush=True)


if __name__=='__main__':main()
