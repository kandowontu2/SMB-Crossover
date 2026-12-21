"""Fresh batching header/refusal/retry, using actual physical-RAM4 setup."""
from pathlib import Path
import argparse,inspect
import qualify_music_literal_batch_context_1221 as Context
import qualify_music_literal_inline_admission_1221 as Prior


def runner():
    text=inspect.getsource(Prior.runner).replace('fresh-literal-inline-admission','fresh-literal-batch-admission')
    scope=dict(vars(Prior));scope.update(S=Context.Study.S,Context=Context,__file__=__file__)
    exec(compile(text,__file__+'::fresh-batch-runner','exec'),scope)
    return scope['runner']()


def run(output):
    # Instantiate the sealed physical-RAM fixture against both new objects;
    # execute every refusal/retry anew, never copy the prior results.
    text=inspect.getsource(Prior.run).replace('LITERAL_INLINE_ADMISSION','LITERAL_BATCH_ADMISSION')
    scope=dict(vars(Prior));scope.update(Context=Context,runner=runner,__file__=__file__)
    exec(compile(text,__file__+'::fresh-batch-admission','exec'),scope)
    scope['run'](output)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
