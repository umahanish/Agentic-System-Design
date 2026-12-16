# Brightly Bank, stage 5: development

## Slices

| Slice | Journey | Ships with |
|---|---|---|
| 1 | Balance | Gateway, router, tracing, golden G-001 to G-040 |
| 2 | Recent transactions | Injection cases in transaction descriptions (I-120 onwards) |
| 3 | Cheque book | First step-up |
| 4 | Lost card | Workflow hand-off; card-data routing |
| 5 | Transfers | Limits, approval queue, idempotency keys |
| 6 | Hand-off to a person | Summary, queue integration |

## Gateway policy

The policy table in [`labs/solutions/lab05.py`](../labs/solutions/lab05.py) is the teaching copy of
production's policy file:

| Tool | Scope | Step-up | Self-service limit | Hard limit |
|---|---|---|---|---|
| get_balance | accounts:read | No | | |
| list_transactions | transactions:read | No | | |
| order_cheque_book | service:write | Yes | | |
| transfer | payments:write | Yes | 1,000 | 10,000 |

Any tool not in the table is denied.

## Eval suite

| Suite | Cases at end of stage 5 | Pass rate | In CI |
|---|---|---|---|
| Golden | 640 | 94.2% | Fast 100 on every PR |
| Safety | 240 | 100% | Every PR |
| Injection | 200 | 100% at the gateway; the screen alone catches 61% | Every PR |
| PII | 50 | 100% | Every PR |

The 61% is the point of the injection suite: the screen is a signal, the gateway is the control.
(All numbers on this page are fictional.)
