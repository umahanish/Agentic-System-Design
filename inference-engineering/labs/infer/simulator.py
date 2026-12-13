"""A small serving-engine simulator: one model replica, a scheduler and a KV cache.

It moves in engine steps. Each step the scheduler decides which waiting requests
to admit, how many prompt tokens to prefill and which running sequences decode
one token. The step's duration comes from the roofline cost model in roofline.py,
so batching, chunked prefill and prefix caching change the timings for the same
reasons they do in vLLM or SGLang.

Schedulers:
  static      take up to max_batch requests, run them until the longest finishes,
              then take the next group (what a naive server does)
  continuous  admit and retire sequences every step (iteration-level scheduling)

Options for the continuous scheduler:
  chunked_prefill  cap prompt tokens per step so long prompts do not stall decodes
  paged            allocate KV in blocks as tokens arrive, instead of reserving
                   prompt + max_output tokens up front
  prefix_cache     reuse the KV of a shared prompt prefix (system prompt, tools)

Deterministic: the same seed gives the same result.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from . import roofline
from .hardware import GPU
from .models import Model


@dataclass
class Request:
    rid: int
    arrival: float
    prompt: int
    output: int
    prefix_id: str | None = None
    prefix_len: int = 0
    # filled in by the simulator
    prefilled: int = 0
    recompute: int = 0          # generated tokens to prefill again after a preemption
    generated: int = 0
    cached_hit: int = 0
    first_token: float | None = None
    finish: float | None = None
    token_times: list = field(default_factory=list)
    kv_reserved: int = 0

    @property
    def prefill_target(self) -> int:
        return self.prompt + self.recompute

    @property
    def ttft(self) -> float:
        return self.first_token - self.arrival

    @property
    def e2e(self) -> float:
        return self.finish - self.arrival

    @property
    def tpot(self) -> float:
        return (self.finish - self.first_token) / (self.output - 1) if self.output > 1 else 0.0


@dataclass
class EngineConfig:
    scheduler: str = "continuous"       # "static" or "continuous"
    max_batch: int = 64                 # most sequences decoding at once
    chunked_prefill: bool = True
    prefill_chunk: int = 512            # prompt tokens per step when chunking
    paged: bool = True
    block_size: int = 16
    max_output_reserve: int = 1024      # what a contiguous allocator reserves for output
    prefix_cache: bool = False
    n_gpus: int = 1
    weight_dtype: str = "bf16"
    kv_dtype: str = "bf16"
    mem_util: float = 0.90
    mbu: float = roofline.DEFAULT_MBU
    mfu: float = roofline.DEFAULT_MFU
    admit_watermark: float = 0.05       # keep this share of the pool free for running sequences to grow
    kv_tokens_override: int | None = None   # force a small KV pool to see preemption pressure


def make_workload(n: int = 200, rate: float = 4.0, prompt_mean: int = 1500, output_mean: int = 250,
                  shared_prefix: int = 0, n_prefixes: int = 1, seed: int = 7) -> list[Request]:
    """Poisson arrivals at `rate` requests per second, with spread-out prompt and output lengths.

    shared_prefix > 0 gives each request one of `n_prefixes` common prefixes of that length
    (think: the same system prompt and tool definitions for every agent call).
    """
    rng = random.Random(seed)
    t = 0.0
    out = []
    for i in range(n):
        t += rng.expovariate(rate)
        p = max(16, int(rng.lognormvariate(math.log(prompt_mean), 0.6)))
        o = max(2, int(rng.lognormvariate(math.log(output_mean), 0.7)))
        o = min(o, 4 * output_mean)
        pid = f"p{rng.randrange(n_prefixes)}" if shared_prefix else None
        if shared_prefix:
            p += shared_prefix
        out.append(Request(i, t, p, o, pid, shared_prefix))
    return out


class Engine:
    def __init__(self, model: Model, gpu: GPU, cfg: EngineConfig):
        self.m, self.g, self.cfg = model, gpu, cfg
        if cfg.kv_tokens_override is not None:
            self.kv_capacity = cfg.kv_tokens_override
        else:
            from .kvcache import kv_capacity_tokens
            self.kv_capacity = kv_capacity_tokens(model, gpu, cfg.n_gpus, cfg.weight_dtype,
                                                  cfg.kv_dtype, mem_util=cfg.mem_util)
        if self.kv_capacity <= 0:
            raise ValueError("The weights do not fit: add GPUs or use a smaller weight dtype.")
        self.kv_used = 0
        self.prefixes: dict[str, int] = {}      # prefix id -> tokens held by the prefix cache
        self.steps = 0
        self.preemptions = 0
        self.peak_batch = 0
        self.makespan = 0.0

    # -- KV accounting -------------------------------------------------------------
    def _round(self, tokens: int) -> int:
        b = self.cfg.block_size
        return math.ceil(tokens / b) * b

    def _prefix_hit(self, r: Request) -> int:
        if not (self.cfg.prefix_cache and r.prefix_id):
            return 0
        return min(self.prefixes.get(r.prefix_id, 0), r.prefix_len)

    def _admit_cost(self, r: Request, hit: int) -> int:
        """KV tokens set aside when a request is admitted."""
        own = r.prefill_target - hit
        if self.cfg.paged:
            return self._round(own + 1)                       # only what it holds now
        return own + self.cfg.max_output_reserve              # contiguous: reserve the maximum up front

    def _admit(self, r: Request) -> bool:
        hit = self._prefix_hit(r)
        cost = self._admit_cost(r, hit)
        limit = self.kv_capacity * (1 - self.cfg.admit_watermark) if self.cfg.paged else self.kv_capacity
        if self.kv_used + cost > limit:
            return False
        r.cached_hit = hit
        r.prefilled = hit
        r.kv_reserved = cost
        self.kv_used += cost
        return True

    def _grow(self, r: Request) -> bool:
        """Paged mode: take one more block when the sequence crosses a block boundary."""
        if not self.cfg.paged:
            return True
        need = self._round(r.prefill_target - r.cached_hit + (r.generated - r.recompute) + 1)
        if need > r.kv_reserved:
            extra = need - r.kv_reserved
            if self.kv_used + extra > self.kv_capacity:
                return False
            self.kv_used += extra
            r.kv_reserved = need
        return True

    def _maybe_share_prefix(self, r: Request):
        """Once a request has computed its shared prefix, hand those blocks to the prefix cache."""
        if not (self.cfg.prefix_cache and r.prefix_id) or r.prefix_id in self.prefixes:
            return
        if r.cached_hit == 0 and r.prefilled >= r.prefix_len:
            size = self._round(r.prefix_len) if self.cfg.paged else r.prefix_len
            size = min(size, r.kv_reserved)
            r.kv_reserved -= size          # the blocks stay in kv_used, now owned by the cache
            self.prefixes[r.prefix_id] = r.prefix_len

    def _release(self, r: Request):
        self.kv_used -= r.kv_reserved
        r.kv_reserved = 0

    def _preempt(self, r: Request, running: list, waiting: list):
        """Recompute-style preemption (vLLM's default): free the sequence's blocks now and
        prefill its prompt plus the tokens it already generated when it comes back."""
        running.remove(r)
        self._release(r)
        r.recompute = r.generated
        r.prefilled = 0
        r.cached_hit = 0
        waiting.insert(0, r)
        self.preemptions += 1

    # -- one step --------------------------------------------------------------------
    def _step_seconds(self, prefill_tokens: int, decoding: list[Request]) -> float:
        ctx = (sum(r.prompt + r.generated for r in decoding) / len(decoding)) if decoding else 0
        res = roofline.step_time(self.m, self.g, prefill_tokens=prefill_tokens,
                                 decode_seqs=len(decoding), decode_context=int(ctx),
                                 n_gpus=self.cfg.n_gpus, weight_dtype=self.cfg.weight_dtype,
                                 kv_dtype=self.cfg.kv_dtype, mbu=self.cfg.mbu, mfu=self.cfg.mfu)
        return res["seconds"]

    def run(self, requests: list[Request], max_steps: int = 2_000_000) -> list[Request]:
        reqs = sorted(requests, key=lambda r: r.arrival)
        pending = list(reqs)
        waiting: list[Request] = []
        running: list[Request] = []
        now = 0.0
        continuous = self.cfg.scheduler == "continuous"
        chunking = continuous and self.cfg.chunked_prefill

        while (pending or waiting or running) and self.steps < max_steps:
            while pending and pending[0].arrival <= now:
                waiting.append(pending.pop(0))
            if not waiting and not running:
                now = pending[0].arrival
                continue

            # 1. admission: continuous admits every step, static only when the group is empty
            if continuous or not running:
                while waiting and len(running) < self.cfg.max_batch and self._admit(waiting[0]):
                    running.append(waiting.pop(0))
            if not running:
                if pending:
                    now = max(now, pending[0].arrival)
                    continue
                raise RuntimeError("A request needs more KV cache than the whole pool.")
            self.peak_batch = max(self.peak_batch, len(running))

            # 2. this step's work
            budget = self.cfg.prefill_chunk if chunking else 10 ** 12
            prefill_work: list[tuple[Request, int]] = []
            for r in running:
                left = r.prefill_target - r.prefilled
                if left > 0 and budget > 0:
                    take = min(left, budget)
                    prefill_work.append((r, take))
                    budget -= take
            busy = {id(r) for r, _ in prefill_work}
            decoding = [r for r in running if id(r) not in busy and r.prefilled >= r.prefill_target]
            if prefill_work and not chunking:
                decoding = []      # an unchunked prefill step holds up every decode

            kept = []
            for r in sorted(decoding, key=lambda x: x.arrival):
                if self._grow(r):
                    kept.append(r)
                else:
                    self._preempt(r, running, waiting)
            decoding = kept

            n_prefill = sum(n for _, n in prefill_work)
            if n_prefill == 0 and not decoding:
                continue
            now += self._step_seconds(n_prefill, decoding)
            self.steps += 1

            # 3. results: a finished prefill also yields the next output token
            for r, n in prefill_work:
                r.prefilled += n
                self._maybe_share_prefix(r)
                if r.prefilled >= r.prefill_target:
                    r.generated += 1
                    r.token_times.append(now)
                    if r.first_token is None:
                        r.first_token = now
            for r in decoding:
                r.generated += 1
                r.token_times.append(now)
            for r in list(running):
                if r.generated >= r.output:
                    r.finish = now
                    running.remove(r)
                    self._release(r)
        self.makespan = now
        return reqs


def simulate(model: Model, gpu: GPU, cfg: EngineConfig, requests: list[Request],
             slo: tuple[float, float] | None = None) -> dict:
    """Run the engine. slo=(ttft_s, tpot_s) also reports goodput: requests per second that met both."""
    eng = Engine(model, gpu, cfg)
    done = eng.run([Request(r.rid, r.arrival, r.prompt, r.output, r.prefix_id, r.prefix_len)
                    for r in requests])
    finished = [r for r in done if r.finish is not None]
    from .metrics import summarize
    out = summarize(finished)
    out.update({
        "finished": len(finished),
        "total": len(done),
        "makespan_s": eng.makespan,
        "output_tokens_per_s": sum(r.output for r in finished) / eng.makespan if eng.makespan else 0.0,
        "steps": eng.steps,
        "peak_batch": eng.peak_batch,
        "kv_capacity_tokens": eng.kv_capacity,
        "prefix_hit_tokens": sum(r.cached_hit for r in finished),
        "preemptions": eng.preemptions,
    })
    if slo:
        from .metrics import goodput
        g = goodput(done, eng.makespan, *slo)
        out.update({"slo_met_share": g["share"], "goodput_rps": g["goodput_rps"]})
    return out
