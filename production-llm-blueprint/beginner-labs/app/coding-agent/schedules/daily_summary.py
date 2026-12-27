"""schedules/daily_summary.py: a job that runs on a timer, not when someone types.

It counts the last 24 hours of conversations and saves the count as a note the agent can read.

Run it once (from coding-agent/):   python -m schedules.daily_summary
On a timer:  Docker Compose runs it every hour with `--profile schedules` (lab 4), and Kubernetes
runs it every day as a CronJob (k8s/base/daily-summary-cronjob.yaml, lab 7).
"""

from __future__ import annotations

from datetime import datetime, timezone

from memory import Memory


def main() -> str:
    memory = Memory()
    messages, conversations = memory.counts_since(hours=24)
    note = (f"Daily summary {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC: "
            f"{messages} messages in {conversations} conversations in the last 24 hours.")
    memory.add_note("schedules", note)
    print(note, flush=True)
    return note


if __name__ == "__main__":
    main()
