"""CLI entry point: python tools/lingua_validate [--profile P] (--message T | --input F | --corpus [F])."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from validate import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv))