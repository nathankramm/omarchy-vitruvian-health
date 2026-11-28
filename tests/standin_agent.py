#!/usr/bin/env python3
"""A stand-in for the agent Make a plan opens (round 23), for the journey bench, which never launches one.

    standin_agent.py DATA plan STAMP HABIT   writes plan.json from DATA's plan brief (the sample's plan with HABIT as
                                             its one habit), runs plan-check as of STAMP, then stays a while, as the
                                             agent stays for questions
    standin_agent.py DATA close SECONDS      opens, writes nothing, and is gone after SECONDS: a terminal closed

Like an agent's terminal, it carries the request's id on its command line for as long as it runs."""

import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAY_SECONDS = 20


def request_id(data):
    with open(os.path.join(data, "request.json"), encoding="utf-8") as f:
        return json.load(f)["request_id"]


def write_plan(data, stamp, habit):
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import sample_fixture

    with open(os.path.join(data, "plan-brief.json"), encoding="utf-8") as f:
        brief = json.load(f)
    plan = {**sample_fixture.plan_body(brief), "habits": [habit]}
    plan["accounted"] = sample_fixture.accounted_rows(brief, plan)
    with open(os.path.join(data, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f)
    env = {**os.environ, "VITRUVIAN_NOW": stamp}
    bin_ = os.path.join(REPO, "bin", "vitruvian")
    done = subprocess.run([bin_, "--data", data, "plan-check"], env=env, capture_output=True, text=True)
    print(done.stdout.strip(), flush=True)


def main(argv):
    data, mode, *rest = argv
    # run again with the request's id on the command line, as Omarchy hands an agent its prompt
    if "--request" not in rest:
        os.execv(sys.executable, [sys.executable, "-I", "-B", __file__, *argv, "--request", request_id(data)])
    rest = rest[: rest.index("--request")]
    if mode == "close":
        time.sleep(float(rest[0]))
        return 0
    write_plan(data, *rest)
    time.sleep(STAY_SECONDS)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
