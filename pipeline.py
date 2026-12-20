"""Run the five-shot film offline, or run a single stage."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = ("flow", "finish", "score", "encode", "check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", nargs="?", default="all", choices=["all", "preview", *STAGES])
    args = parser.parse_args()
    for stage in STAGES if args.stage == "all" else [args.stage]:
        print(f"\nChroma / {stage}", flush=True)
        subprocess.run([sys.executable, "-u", str(ROOT / "src" / f"{stage}.py")], check=True)


if __name__ == "__main__":
    main()
