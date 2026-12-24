#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_record as R  # noqa: E402


def main():
    repo, blueprint = os.environ["REPO"], R.number_of(os.environ.get("BLUEPRINT"))
    if blueprint is None:
        print("begin: the blueprint lives in another repository, so this lead has no record")
        return 0
    R.open_new(repo, blueprint, os.environ["GITHUB_RUN_ID"], R.look(repo, blueprint))
    return 0


if __name__ == "__main__":
    sys.exit(main())
