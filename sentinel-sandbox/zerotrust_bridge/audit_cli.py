from __future__ import annotations

import argparse

from zerotrust_bridge.audit import verify


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the ZeroTrust bridge's Sentinel JSONL audit chain.")
    parser.add_argument("log", help="path to the JSONL audit log")
    args = parser.parse_args()
    intact, message = verify(args.log)
    print(message)
    return 0 if intact else 1


if __name__ == "__main__":
    raise SystemExit(main())
