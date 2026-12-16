# Labs

Eight labs, one per stage, all on the Brightly Bank agent. Each lab is a few small functions you write
yourself; a stage demo then runs **your** code in a realistic scenario.

- Python 3.10 or newer, standard library only. No API keys, no network, no GPU.
- Docker is optional: it adds a real vLLM model server on your CPU (stages 4 and 6).
- Every lab has a reference answer in `solutions/`. Try first, then compare.

## How a lab works

```bash
cd problem-to-production/labs
python3 run_stage.py 3            # 1. watch the stage demo with the reference answer
python3 check.py lab03            # 2. write exercises/lab03.py until every check passes
python3 run_stage.py 3 --mine     # 3. run the same demo with your code
```

`check.py` names the fix for every failing case. `python3 check.py all` checks every lab;
`python3 run_stage.py all` runs every demo in about 15 seconds.

## The labs

| Lab | Stage | You write | The demo shows |
|---|---|---|---|
| lab01 | 1 Requirements | `vague_words()`, `is_measurable()`, `ears_pattern()`, `lint()` | A requirements linter failing "fast and secure" and passing EARS sentences |
| lab02 | 2 Planning | `call_cost()`, `monthly_cost()`, `self_hosted_cost_per_mtok()`, `break_even_mtok_per_month()`, `net_value_per_month()` | Four model mixes from $314,100 to $920,700 a month for the same traffic |
| lab03 | 3 Design | `peak_rps()`, `concurrency()`, `output_tokens_per_second()`, `replicas_needed()`, `zone_safe_replicas()`, `tokens_per_minute()` | 5 million customers become 104 turns a second and 3 GPU replicas |
| lab04 | 4 Sandbox | `chat_request()`, `read_chat_response()`, `metric_total()` | A smoke test of an OpenAI-compatible model server (mock, or vLLM in Docker) |
| lab05 | 5 Development | `authorize()`, `luhn_ok()`, `redact()`, `route_model()`, `injection_signs()` | Six turns through a zero-trust tool gateway, PII routing and an injection screen |
| lab06 | 6 Preprod | `percentile()`, `summarise()`, `goodput()`, `slo_breaches()`, `max_rps_within_slo()` | A step load test that finds the knee |
| lab07 | 7 Readiness | `error_budget()`, `burn_rate()`, `alert()`, `backoff_delays()`, `pick_provider()`, `readiness()` | Burn-rate paging, a provider outage drill with failover, a go/no-go |
| lab08 | 8 Go-live | `next_step()`, `canary_decision()`, `eval_gate()`, `release_plan()` | A canary that rolls itself back at 25% |

## Tools you can use on their own

| Command | What it does |
|---|---|
| `python3 ../deploy/mock-llm/server.py --port 8000` | An OpenAI-compatible mock model with fault injection (`--help` for the settings) |
| `python3 -m p2p.smoke --base-url URL --model NAME [--token KEY]` | Smoke-test any OpenAI-compatible server |
| `python3 -m p2p.loadgen --base-url URL --users 1 4 8 16 --p95-ms 400` | Step load test with an SLO check |
| `python3 run_stage.py 4 --base-url URL --model NAME` | Run a stage demo against your own server instead of the mock |

Inject a fault into a running mock (from the same machine only):

```bash
curl -s -X POST localhost:8000/admin/fault -d '{"error_rate": 0.3}'        # 30% of calls fail
curl -s -X POST localhost:8000/admin/fault -d '{"rate_limit_rps": 5}'      # 429 above 5 requests a second
curl -s -X POST localhost:8000/admin/fault -d '{"latency_ms": 2000}'       # slow first token
```

## With Docker: a real model server

See [deploy/README.md](../deploy/README.md). In short:

```bash
cd ../deploy/tiny-model && python3 make_tiny_model.py --out out      # needs numpy, tokenizers, safetensors
cd ../compose && docker compose --profile vllm-cpu up -d --build
cd ../../labs && python3 run_stage.py 4 --base-url http://127.0.0.1:8001
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests check every reference answer, the mock server, the smoke test, the load test's knee, the agent's
failover, PII routing and injection handling, and that every stage demo runs.

## What the labs are not

The agent in `p2p/agent.py` is a teaching model of the bank demo's architecture, small enough to read in
ten minutes. The injection screen is deliberately weak (stage 5 asks you to beat it). The load generator is
closed-loop and single-machine. For production, use the tools named in each stage.
