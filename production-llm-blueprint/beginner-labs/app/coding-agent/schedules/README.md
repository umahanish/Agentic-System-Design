# schedules/

Jobs that run on a timer. `daily_summary.py` counts the last day's conversations and saves the
count as a note, which the agent sees in its prompt next time.

| Where | How it runs |
|---|---|
| Your laptop | `python -m schedules.daily_summary` (from `coding-agent/`) |
| Docker Compose | `docker compose --profile schedules up -d` starts a scheduler that runs it every hour |
| Kubernetes | The CronJob in `k8s/base/daily-summary-cronjob.yaml` runs it every day at 05:00 UTC |
