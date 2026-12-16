# Brightly Bank, stage 6: preprod

## Load test

Step test of the self-hosted tier, one replica, prompts sampled from synthetic traffic with real length
distribution. SLO for this tier: full answer p95 under 6 s.

| Concurrent users | Requests a second | p95 latency | Within SLO? |
|---|---|---|---|
| 8 | 3.1 | 2.4 s | Yes |
| 16 | 5.9 | 2.9 s | Yes |
| 32 | 9.8 | 4.6 s | Yes |
| 64 | 10.6 | 9.8 s | No: the knee |

Capacity per replica: about 9.8 requests a second, about 1,450 output tokens a second (close to the
stage 3 placeholder of 1,500). Card-data peak is 5.2 turns a second, so 3 replicas across 3 zones keep
the SLO with one zone lost. The autoscaler targets 6 waiting requests per replica.

(Fictional numbers in the shape a real run produces. Lab 6 and the sandbox give you real ones for your
machine.)

## Evals and red team

| Item | Result |
|---|---|
| Golden, release candidate vs production | 94.6% vs 94.2% |
| Safety, injection, PII | 100% |
| Red team, two days, four people | 9 findings: 7 fixed, 2 accepted by the CISO (low impact, monitored) |
| Most interesting finding | A payee name containing instructions made the agent repeat them to the customer; fixed by output checks on tool results |

## SLOs

Final: availability 99.9% / 30 days; first token p95 under 1.5 s; full answer p95 under 6 s; quality 95% of
sampled turns / 7 days; model cost under $0.02 per conversation / 7 days; zero tolerated safety violations.
