#!/usr/bin/env python3
"""A stand-in for the agent Make a plan opens (round 23), for the journey bench, which never launches one.

    standin_agent.py DATA plan STAMP HABIT   writes plan.json from DATA's plan brief (the sample's plan with HABIT as
                                             its one habit), runs plan-check as of STAMP, then stays a while, as the
                                             agent stays for questions
    standin_agent.py DATA close SECONDS      opens, writes nothing, and is gone after SECONDS: a terminal closed
    standin_agent.py DATA ask-days DAYS      Ask your agent after the person's yes (round 71): `ask-set-days DAYS`, then
                                             a fresh plan brief and a plan of DAYS days through plan-check, then stays

Like an agent's terminal, it carries the request's id on its command line for as long as it runs: Make a plan's, or
"Vitruvian request <id>." from ask.json, as Ask's prompt carries it."""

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


def ask_id(data):
    with open(os.path.join(data, "ask.json"), encoding="utf-8") as f:
        return f"Vitruvian request {json.load(f)['request_id']}."


def engine(data, *argv, env=None):
    done = subprocess.run(
        [os.path.join(REPO, "bin", "vitruvian"), "--data", data, *argv],
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
    )
    print(done.stdout.strip(), flush=True)
    return done.returncode


def ask_days(data, days):
    """The open Ask's run: the days changed, then the whole week written for them, every day its own."""
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import sample_fixture

    if engine(data, "ask-set-days", days) or engine(data, "plan-brief"):
        return 1
    with open(os.path.join(data, "plan-brief.json"), encoding="utf-8") as f:
        brief = json.load(f)
    body = sample_fixture.plan_body(brief)
    sessions = body["sessions"]
    for n in range(len(sessions), int(days)):
        sessions.append({**sessions[n % 2], "name": f"Day {n + 1}: {sessions[n % 2]['name'].split(': ', 1)[1]}"})
    plan = sample_fixture.missed_day(brief, {**body, "sessions": sessions[: int(days)]})
    plan["accounted"] = sample_fixture.accounted_rows(brief, plan)
    with open(os.path.join(data, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f)
    return engine(data, "plan-check")


def write_plan(data, stamp, habit):
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import sample_fixture

    with open(os.path.join(data, "plan-brief.json"), encoding="utf-8") as f:
        brief = json.load(f)
    plan = sample_fixture.missed_day(brief, {**sample_fixture.plan_body(brief), "habits": [habit]})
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
        marker = ask_id(data) if mode == "ask-days" else request_id(data)
        os.execv(sys.executable, [sys.executable, "-I", "-B", __file__, *argv, "--request", marker])
    rest = rest[: rest.index("--request")]
    if mode == "close":
        time.sleep(float(rest[0]))
        return 0
    if mode == "ask-days":
        code = ask_days(data, *rest)
    else:
        code = 0
        write_plan(data, *rest)
    time.sleep(STAY_SECONDS)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
