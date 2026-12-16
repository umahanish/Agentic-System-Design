# SLOs and alerts: <name>

> Stages 3, 6 and 7.

## SLOs

| SLI | Good event | Valid event | Objective | Window | Error budget |
|---|---|---|---|---|---|
| Availability | Turn answered without error | All turns | 99.9% | 30 days | |
| Time to first token | Under <x> s | Streamed turns | p95 | 30 days | |
| Full turn latency | Under <x> s | All turns | p95 | 30 days | |
| Quality | Sampled turn passes the rubric | Sampled turns | 95% | 7 days | |
| Safety | No policy violation | Sampled turns | 100% | always | Each violation is an incident |
| Cost | Cost per resolved contact under <x> | Resolved contacts | | 7 days | |

## Burn-rate alerts (multiwindow, from the Google SRE workbook)

| Severity | Long window | Short window | Burn rate | Routes to |
|---|---|---|---|---|
| Page | 1 h | 5 min | 14.4 | On-call phone |
| Page | 6 h | 30 min | 6 | On-call phone |
| Ticket | 3 d | 6 h | 1 | Team queue |

## Agent-specific alerts

| Alert | Condition | Severity | Runbook |
|---|---|---|---|
| Cost per hour | Over <x>% of the hourly budget | Page | |
| Tokens per turn | p95 up more than <x>% in an hour | Ticket | |
| Gateway denials | More than <x> per minute | Page | |
| Provider errors | Failover active for more than <x> minutes | Ticket | |
| Rate limit headroom | Over 70% of tokens per minute | Ticket | |
| Hand-offs to people | Share up more than <x> points | Ticket | |
