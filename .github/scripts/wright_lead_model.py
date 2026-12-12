#!/usr/bin/env python3
import os
import re
import sys

DEFAULT = "sonnet"
LINE = re.compile(r"^Lead model:\s*`?([\w.-]+)`?\s*$", re.M)


def lead_model(text):
    match = LINE.search(text)
    return match.group(1) if match else DEFAULT


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return lead_model(f.read())
    except OSError:
        return DEFAULT


def main(argv):
    model = read(argv[1])
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write("model=%s\n" % model)
    print("model=%s" % model)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
