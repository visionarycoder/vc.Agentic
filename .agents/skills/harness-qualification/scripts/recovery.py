"""Report the next due recovery action. Never dispatch or restart an agent."""

import argparse
from pathlib import Path

from qualify import load_policy


def seconds_or_count(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("expected a non-negative integer")
    return number


def next_action(policy, state):
    if state.sleeping:
        if state.role != "worker" or state.overdue or state.last_action or state.failed_attempts:
            raise ValueError("sleep requires a worker with no outstanding progress or recovery incident")
        return {"quiet": "wait", "eligible": "request-activation", "overdue": "escalate-pm"}[state.sleeping]
    if state.role != "worker" and (state.parked or state.long_operation or state.last_action):
        raise ValueError("wait exemptions and nudges apply only to workers")
    elapsed = max(state.silence, state.overdue)
    if state.role == "worker":
        if state.failed_attempts >= policy["maxWorkerRecoveryAttempts"]:
            return "escalate-owner"
        if state.parked:
            return "wait"
        if state.long_operation:
            elapsed = state.silence
        if elapsed < policy["workerRecoverySeconds"]:
            if elapsed >= policy["secondNudgeSeconds"] and state.last_action != "nudge-2":
                return "nudge-2"
            if elapsed >= policy["firstNudgeSeconds"] and not state.last_action:
                return "nudge-1"
            return "wait"
        return "recover-worker"

    if state.failed_attempts >= policy["maxSupervisorRecoveryAttempts"]:
        return "escalate-ceo"
    if state.role == "pm":
        if elapsed < policy["pmRecoverySeconds"]:
            return "wait"
    elif state.silence < policy["auditorHeartbeatSeconds"] * policy["missedHeartbeatThreshold"]:
        return "wait"
    return f"request-{state.role}-recovery"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--role", choices=("worker", "pm", "auditor"), required=True)
    parser.add_argument("--silence", type=seconds_or_count, required=True,
                        help="seconds since the last observed heartbeat or activation")
    parser.add_argument("--overdue", type=seconds_or_count, default=0,
                        help="seconds since the missed progress deadline on actionable work")
    parser.add_argument("--failed-attempts", type=seconds_or_count, default=0)
    parser.add_argument("--last-action", choices=("nudge-1", "nudge-2"))
    waits = parser.add_mutually_exclusive_group()
    waits.add_argument("--sleeping", choices=("quiet", "eligible", "overdue"),
                       help="confirmed worker sleep with no demand, eligible work or a missed wake deadline")
    waits.add_argument("--parked", action="store_true")
    waits.add_argument("--long-operation", action="store_true")
    args = parser.parse_args()
    try:
        print(next_action(load_policy(args.policy), args))
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Blocked: {error}\n")


if __name__ == "__main__":
    main()
