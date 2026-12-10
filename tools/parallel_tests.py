#!/usr/bin/env python3
"""The unit suite with each test module in its own process, JOBS at a time, the slowest first (CI, D446).

    python3 -B tools/parallel_tests.py [--jobs N] [--timeout S] [--slowest N] [--record] [--durations FILE]
                                       [--engine-python PY] [--shard K/N | --ci-budget] [--list] [MODULE ...]

The modules are the ones `python3 -B -m unittest discover -s . -t .` finds in tests/ (test*.py; the folder has no
packages). Each runs as `python3 -B -m unittest MODULE` in tests/, with a TMPDIR of its own right under this run's and
its VITRUVIAN_HOME inside it, so no two share a data folder. Any TMPDIR works: a print makes the browser's folder
where Chromium's socket path fits in its 107 bytes (D451); CI uses /tmp.
A failing module's output is printed whole; one still running after --timeout seconds is stopped, with every process
it started, and fails. tests/durations.json orders the slowest first (--record rewrites it from this run). Exit 1 on
any failure. --durations FILE orders the run by FILE instead, and --record rewrites FILE: CI's record has a journey
through the window at the second it takes to skip with no shell, so tools/check.sh's run with the shell orders by
tests/durations-shell.json, or its slowest journeys would start last (round 52, D462). Needs VITRUVIAN_HOME in a temp
folder and PYTHONDONTWRITEBYTECODE=1, as the tests do.

bin/vitruvian runs the engine on /usr/bin/python3, whatever runs the tests. --engine-python PY runs it on PY instead: a
copy of the engine (what tools/mutants.py copies) whose bin/vitruvian names PY, given to every module as
VITRUVIAN_ENGINE_ROOT. CI's newest Python and check.sh's 3.12 run use it (D450).

--shard K/N runs the Kth of N shards: every module in exactly one, each shard's recorded seconds as even as the
slowest-first rule makes them, so CI's jobs split the suite between runners (D456). --ci-budget, after a run of every
module, projects each of ci.yml's shards onto GitHub's runner from this run's own times (4 at a time, then
GITHUB_SLOWDOWN) and fails when one would pass half its job's timeout-minutes: tools/check.sh runs it on 4 CPUs.
--list prints the modules a run would start, in order, and runs none.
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
CI = os.path.join(ROOT, ".github", "workflows", "ci.yml")
# GitHub's 4-vCPU runner ran CI's test step in up to 2.3 times this machine's 4-CPU rehearsal of the same tree (runs
# #3 to #6 against round 51's rehearsal of 146a0dc, D456): a projection of a 4-CPU run onto GitHub multiplies by it
GITHUB_SLOWDOWN = 2.3
GITHUB_CPUS = 4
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


def recorded():
    """tests/durations.json's seconds by module, and the median a module with no record counts as."""
    try:
        with open(DURATIONS, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        known = {}
    seconds = sorted(known.values()) or [0]
    return known, seconds[len(seconds) // 2]


def slowest_first(names):
    """The recorded slowest first; a module with no record counts as the median, so it neither leads nor trails."""
    known, typical = recorded()
    return sorted(names, key=lambda n: (-known.get(n, typical), n))


def shards(names, count):
    """`count` lists of modules, every name in exactly one: each in turn, the recorded slowest first, joins the shard
    with the fewest recorded seconds so far (the first such). The same names and record give the same shards."""
    known, typical = recorded()
    loads = [0.0] * count
    split = [[] for _ in range(count)]
    for name in slowest_first(names):
        lightest = loads.index(min(loads))
        loads[lightest] += known.get(name, typical)
        split[lightest].append(name)
    return split


def makespan(seconds, jobs):
    """The wall time of modules taking these seconds, `jobs` at a time, the slowest first, each starting as a slot
    frees, as main() runs them."""
    slots = [0.0] * jobs
    for s in sorted(seconds, reverse=True):
        slots[slots.index(min(slots))] += s
    return max(slots)


def python_job(text):
    """ci.yml's python job: from its key to the next job's, or to the end."""
    return re.split(r"\n  [\w-]+:\n", text.split("\n  python:\n", 1)[1], maxsplit=1)[0]


def ci_job():
    """(timeout-minutes, shard count) of ci.yml's python job: the count its --shard names, 1 when it names none."""
    with open(CI, encoding="utf-8") as f:
        job = python_job(f.read())
    timeout = re.search(r"^    timeout-minutes: (\d+)", job, re.M)
    if not timeout:
        sys.exit("parallel_tests: ci.yml's python job names no timeout-minutes")
    shard = re.search(r'--shard "\$\{\{ matrix\.shard \}\}/(\d+)"', job)
    return int(timeout.group(1)), int(shard.group(1)) if shard else 1


def ci_budget(results):
    """Each of CI's shards projected onto GitHub from this run's seconds; True when each ends in half its timeout."""
    timeout, count = ci_job()
    budget = timeout * 60 / 2
    took = {name: seconds for name, seconds, _, _ in results}
    ok = True
    print(f"\nCI on GitHub, projected from this run ({GITHUB_CPUS} at a time, x{GITHUB_SLOWDOWN}):")
    for k, names in enumerate(shards(modules(), count), 1):
        missing = [n for n in names if n not in took]
        if missing:
            print(f"shard {k}/{count}: this run has no time for {' '.join(missing)}: --ci-budget needs every module")
            ok = False
            continue
        projected = makespan([took[n] for n in names], GITHUB_CPUS) * GITHUB_SLOWDOWN
        fits = projected <= budget
        ok &= fits
        past = "" if fits else " PAST HALF THE TIMEOUT"
        print(f"shard {k}/{count}: {projected:.0f} s of a {budget:.0f} s budget{past}")
    refused = os.environ.get("VITRUVIAN_UNPINNED")
    if refused:
        # the projection is from GitHub's 4 CPUs to this machine's 4 fast ones: a run the kernel kept off them
        # (tools/pinned.py) measured other CPUs, and says nothing of GitHub either way
        print(f"CI budget: not judged, this run was refused CPUs {refused} (half of timeout-minutes: {timeout})")
        return True
    print(f"CI budget: {'OK' if ok else 'FAILED'} (half of timeout-minutes: {timeout})")
    return ok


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
    """tests/durations.json with this run's seconds, and the recorded ones of modules it did not run (a shard's run)."""
    known, _ = recorded()
    known |= {name: round(seconds, 1) for name, seconds, _, _ in results}
    names = set(modules())
    with open(DURATIONS, "w", encoding="utf-8") as f:
        json.dump({name: known[name] for name in sorted(known) if name in names}, f, indent=0, sort_keys=True)
        f.write("\n")


def shard_of(text, parser):
    """K and N of K/N, 1 <= K <= N."""
    match = re.fullmatch(r"(\d+)/(\d+)", text)
    if not match or not 1 <= int(match.group(1)) <= int(match.group(2)):
        parser.error(f"--shard {text}: K/N with 1 <= K <= N")
    return int(match.group(1)), int(match.group(2))


def main(argv):
    parser = argparse.ArgumentParser(prog="parallel_tests.py")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--timeout", type=int, default=900, help="seconds one module may run")
    parser.add_argument("--slowest", type=int, default=15)
    parser.add_argument("--record", action="store_true", help="rewrite tests/durations.json from this run")
    parser.add_argument("--durations", help="order by this record, not tests/durations.json (and --record it)")
    parser.add_argument("--engine-python", help="run the engine on this Python, not /usr/bin/python3")
    parser.add_argument("--shard", help="K/N: only the Kth of N shards (CI's jobs)")
    parser.add_argument("--ci-budget", action="store_true", help="fail when CI's shards would pass half the timeout")
    parser.add_argument("--list", action="store_true", help="print the modules in the order a run starts them")
    parser.add_argument("names", nargs="*", help="only these modules")
    args = parser.parse_args(argv)
    if args.shard and (args.names or args.ci_budget):
        parser.error("--shard takes no MODULE and no --ci-budget")
    if args.durations and (args.shard or args.ci_budget):
        parser.error("--durations orders a run of its own: CI's shards and budget read tests/durations.json")
    if args.durations:
        global DURATIONS
        DURATIONS = os.path.abspath(args.durations)
    home = os.environ.get("VITRUVIAN_HOME")
    if not home or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        sys.exit("parallel_tests: set VITRUVIAN_HOME to a temp folder and PYTHONDONTWRITEBYTECODE=1")
    os.makedirs(home, mode=0o700, exist_ok=True)
    names = args.names or modules()
    if args.shard:
        k, n = shard_of(args.shard, parser)
        names = shards(names, n)[k - 1]
        print(f"parallel_tests: shard {k}/{n}, {len(names)} modules", flush=True)
    if args.list:
        print("\n".join(slowest_first(names)))
        return 0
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
    if args.ci_budget:
        passed = ci_budget(results) and passed
    if copy:
        shutil.rmtree(copy, ignore_errors=True)
    if args.record:
        record(results)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
