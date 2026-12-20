"""Private portrait replay diagnostic, retaining two native screenshots."""
from pathlib import Path
import argparse
import probe_jay_pending_native_1215 as probe
import study_jay_pending_portrait_1215 as candidate


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--name', default='JAY MCCRAY')
    args=parser.parse_args()
    probe.run(args.output, component=candidate, save_images=True, name=args.name)
