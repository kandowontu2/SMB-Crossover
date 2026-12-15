"""Deliver the separately qualified CF480 child through the shared installer."""
import argparse
from pathlib import Path
import compose_cf_cold_source_fast_1215 as Change
import install_verified_nightly_v1 as Delivery

ROOT = Path(__file__).resolve().parents[2]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    Delivery.install(ROOT / 'docs/qa/cf-cold-source-qualification-1215.json', Change,
        args.output, 'cf-cold-source-delivery-1215.json')
