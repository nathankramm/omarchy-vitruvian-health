#!/usr/bin/env python3
"""The unit suite with each test module in its own process, JOBS at a time, the slowest first (CI, D446).

    python3 -B tools/parallel_tests.py [--jobs N] [--timeout S] [--slowest N] [--record] [--engine-python PY]
                                       [MODULE ...]

The modules are the ones `python3 -B -m unittest discover -s . -t .` finds in tests/ (test*.py; the folder has no
packages). Each runs as `python3 -B -m unittest MODULE` in tests/, with a TMPDIR of its own right under this run's and
its VITRUVIAN_HOME inside it, so no two share a data folder. Keep TMPDIR short (CI uses /tmp): a print puts Chromium's
scratch folder in a TMPDIR of up to 40 characters, and its socket path, 85 characters more, must fit in 107 bytes.
A failing module's output is printed whole; one still running after --timeout seconds is stopped, with every process
it started, and fails. tests/durations.json orders the slowest first (--record rewrites it from this run). Exit 1 on
any failure. Needs VITRUVIAN_HOME in a temp folder and PYTHONDONTWRITEBYTECODE=1, as the tests do.

bin/vitruvian runs the engine on /usr/bin/python3, whatever runs the tests. --engine-python PY runs it on PY instead: a
copy of the engine (what tools/mutants.py copies) whose bin/vitruvian names PY, given to every module as
VITRUVIAN_ENGINE_ROOT. CI's newest Python and check.sh's 3.12 run use it (D450).
"""

import argparse
import concurrent.futures
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
DURATIONS = os.path.join(TESTS, "durations.json")
RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
# the engine as tools/mutants.py copies it, and bin/vitruvian's line naming the Python it runs on
ENGINE_PARTS = ("python", "data", "bin", "assets")
SYSTEM_PYTHON = "py=/usr/bin/python3\n"
VERDICT = re.compile(r"^(OK|FAILED)(?: \((.*)\))?\s*$", re.M)


def modules():
    """Every test module unittest's discovery finds in tests/, by name."""
    names = sorted(n[: -len(".py")] for n in os.listdir(TESTS) if n.startswith("test") and n.endswith(".py"))
    packages = [d for d in os.listdir(TESTS) if os.path.isfile(os.path.join(TESTS, d, "__init__.py"))]
    if packages:
        sys.exit(f"parallel_tests: tests/{packages[0]} is a package, which discovery would search too")
    return names


def slowest_first(names):
    """The recorded slowest first; a module with no record counts as the median, so it neither leads nor trails."""
    try:
        with open(DURATIONS, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        known = {}
    seconds = sorted(known.values()) or [0]
    typical = seconds[len(seconds) // 2]
    return sorted(names, key=lambda n: (-known.get(n, typical), n))


def counts(output):
    """(tests run, failures, errors, skipped) from unittest's last lines; None without its verdict."""
    ran, verdict = RAN.findall(output), VERDICT.findall(output)
    if not ran or not verdict:
        return None
    tally = dict(re.findall(r"(\w+)=(\d+)", verdict[-1][1]))
    return int(ran[-1]), int(tally.get("failures", 0)), int(tally.get("errors", 0)), int(tally.get("skipped", 0))


def engine_on(python, under):
    """A copy of the engine in `under` whose bin/vitruvian runs on `python`: its root, for VITRUVIAN_ENGINE_ROOT."""
    if not (os.path.isfile(python) and os.access(python, os.X_OK)):
        sys.exit(f"parallel_tests: --engine-python {python} is not a program")
    root = os.path.join(under, "engine")
    for part in ENGINE_PARTS:
        shutil.copytree(os.path.join(ROOT, part), os.path.join(root, part))
    path = os.path.join(root, "bin", "vitruvian")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(SYSTEM_PYTHON) != 1:
        sys.exit("parallel_tests: bin/vitruvian no longer names /usr/bin/python3 on a line of its own")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(SYSTEM_PYTHON, f"py={shlex.quote(python)}\n"))
    return root


def run_one(name, timeout):
    """(name, seconds, exit code, output) of one module in its own process and folders."""
    own = tempfile.mkdtemp(prefix="v")
    env = {**os.environ, "VITRUVIAN_HOME": os.path.join(own, "home"), "TMPDIR": own, "PYTHONDONTWRITEBYTECODE": "1"}
    start = time.monotonic()
    # its own session, so a stop reaches every process the module started (a browser, the engine)
    proc = subprocess.Popen(
        [sys.executable, "-B", "-m", "unittest", name],
        cwd=TESTS,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    try:
        output, _ = proc.communicate(timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        output, _ = proc.communicate()
        output += f"\nparallel_tests: {name} was still running after {timeout} s and was stopped\n"
        code = -1
    shutil.rmtree(own, ignore_errors=True)
    return name, time.monotonic() - start, code, output


def report(results, jobs, wall, slowest):
    """Each failing module's output whole, the slowest modules, the totals; True when every module passed."""
    totals = [0, 0, 0, 0]
    failed = []
    for name, _, code, output in results:
        got = counts(output)
        for i, n in enumerate(got or (0, 0, 0, 0)):
            totals[i] += n
        if code != 0 or got is None or got[1] or got[2]:
            failed.append(name)
            print(f"\n=== {name} (exit {code})\n{output.rstrip()}\n", flush=True)
    print(f"\nSlowest {slowest} modules:")
    for name, seconds, _, _ in sorted(results, key=lambda r: -r[1])[:slowest]:
        print(f"{seconds:8.1f}s  {name}")
    summed = sum(r[1] for r in results)
    ran, failures, errors, skipped = totals
    print(f"\nRan {ran} tests in {len(results)} modules, {jobs} at a time: {wall:.0f} s ({summed:.0f} s summed)")
    print(f"failures={failures} errors={errors} skipped={skipped}")
    if failed:
        print("FAILED: " + " ".join(failed))
        return False
    print("OK")
    return True


def record(results):
    with open(DURATIONS, "w", encoding="utf-8") as f:
        json.dump({name: round(seconds, 1) for name, seconds, _, _ in sorted(results)}, f, indent=0, sort_keys=True)
        f.write("\n")


def main(argv):
    parser = argparse.ArgumentParser(prog="parallel_tests.py")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--timeout", type=int, default=900, help="seconds one module may run")
    parser.add_argument("--slowest", type=int, default=15)
    parser.add_argument("--record", action="store_true", help="rewrite tests/durations.json from this run")
    parser.add_argument("--engine-python", help="run the engine on this Python, not /usr/bin/python3")
    parser.add_argument("names", nargs="*", help="only these modules")
    args = parser.parse_args(argv)
    home = os.environ.get("VITRUVIAN_HOME")
    if not home or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        sys.exit("parallel_tests: set VITRUVIAN_HOME to a temp folder and PYTHONDONTWRITEBYTECODE=1")
    os.makedirs(home, mode=0o700, exist_ok=True)
    names = args.names or modules()
    # what each module's TMPDIR will be: from 23 to 40 characters, every PDF print's socket path is too long (D446)
    if 22 < len(os.path.join(tempfile.gettempdir(), "v" + "x" * 8)) <= 40:
        print(f"parallel_tests: TMPDIR {tempfile.gettempdir()} is too long for a PDF print: the PDF tests will fail")
    copy = None
    if args.engine_python:
        copy = tempfile.mkdtemp(prefix="v")
        os.environ["VITRUVIAN_ENGINE_ROOT"] = engine_on(os.path.abspath(args.engine_python), copy)
        print(f"parallel_tests: the engine runs on {args.engine_python}", flush=True)
    start = time.monotonic()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_one, n, args.timeout) for n in slowest_first(names)]
        # a line as each module ends, so a log cut off partway still says how far it got
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
            name, seconds, code, _ = results[-1]
            print(f"{len(results)}/{len(names)} {name} {seconds:.0f} s{'' if code == 0 else ' FAILED'}", flush=True)
    passed = report(results, args.jobs, time.monotonic() - start, args.slowest)
    if copy:
        shutil.rmtree(copy, ignore_errors=True)
    if args.record:
        record(results)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
