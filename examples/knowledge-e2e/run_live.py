#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness  # type: ignore

REQUIRED_ENV = ["E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL"]


def discover_cases():
    cases = []
    for p in sorted((HERE / "cases").glob("*/case.json")):
        cases.append(p)
    return cases


def cmd_list():
    for p in discover_cases():
        case = json.loads(p.read_text(encoding="utf-8"))
        print(f"{case.get('case_id')}\t{case.get('title','')}")


def ensure_credentials():
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        print("missing required env vars: " + ", ".join(missing), file=sys.stderr)
        print("live example requires credentials; fail (not skip).", file=sys.stderr)
        raise SystemExit(2)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--case")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--promote-evidence", action="store_true")
    ap.add_argument("--run-id", default="run-live")
    args = ap.parse_args(argv)

    if args.list:
        cmd_list()
        return 0

    ensure_credentials()
    # live model call path not fully wired in this minimal harness; require explicit --case/--all but fail clearly
    print("live model execution is not wired in this minimal offline harness; credentials were validated (present).", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
