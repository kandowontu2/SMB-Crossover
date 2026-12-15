"""Deliver the separately qualified output-tail child with no ROM backup."""
import argparse
from pathlib import Path
import compose_jay_output_tail_1215 as Change
import install_verified_nightly_v1 as Delivery

ROOT = Path(__file__).resolve().parents[2]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    Delivery.install(ROOT / 'docs/qa/jay-output-tail-qualification-1215.json', Change,
        args.output, 'jay-output-tail-delivery-1215.json')
