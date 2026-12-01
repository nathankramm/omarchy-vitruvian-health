#!/usr/bin/env python3
"""tools/pinned.py CPUS COMMAND...: COMMAND on those CPUs where the kernel allows it, else wherever it does.

`taskset -c 4-11 COMMAND` dies before COMMAND starts when the kernel refuses the set. intel_lpmd confines an idle
session to four CPUs, and it parked the eight tools/check.sh had just tried between the try and the run: the run died
at once with "failed to set pid's affinity: Invalid argument", and the step failed with no test run (round 53, R53-4).
This asks once, in the process that then becomes COMMAND, so nothing can change between the asking and the run; refused,
it says so on stderr, tells COMMAND in VITRUVIAN_UNPINNED, and runs it all the same. CPUS is a list as taskset takes
it: 0-3 or 4,6,8-11.
"""

import os
import sys


def cpus(text):
    found = set()
    for part in text.split(","):
        first, _, last = part.partition("-")
        found |= set(range(int(first), int(last or first) + 1))
    return found


def main(argv):
    if len(argv) < 2:
        sys.exit("usage: tools/pinned.py CPUS COMMAND...")
    try:
        os.sched_setaffinity(0, cpus(argv[0]))
    except (OSError, ValueError) as e:
        sys.stderr.write(f"pinned: CPUs {argv[0]} refused ({e}): {argv[1]} runs unpinned\n")
        sys.stderr.flush()
        os.environ["VITRUVIAN_UNPINNED"] = argv[0]
    os.execvp(argv[1], argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
