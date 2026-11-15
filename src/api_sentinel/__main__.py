import argparse
from pathlib import Path
import sys

from dotenv import load_dotenv

from .client import SentinelError, request_intake


def main() -> int:
    parser = argparse.ArgumentParser(description="API Sentinel: preliminary LLM intake; no API scan.")
    parser.add_argument("goal", help="Assessment goal; do not include secrets or real private data.")
    args = parser.parse_args()
    # Read only the explicitly chosen working directory, not arbitrary parent .env files.
    load_dotenv(Path.cwd() / ".env", override=False)
    try:
        result = request_intake(args.goal)
    except SentinelError as exc:
        print(f"API Sentinel: {exc}", file=sys.stderr)
        return 1
    print(result.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
