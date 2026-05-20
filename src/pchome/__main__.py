"""CLI entry point: `uv run python -m pchome <subcommand>`.

Wired to `pchome.pipeline.main()` in Phase 3.
"""

import sys


def main() -> int:
    print("pchome-scraper CLI — implemented in Phase 3", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
