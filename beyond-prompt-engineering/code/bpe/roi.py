"""Stage 5: an ROI model for an AI use case, simple enough to explain to a finance partner.

The model, per month m (1..horizon):

    adoption(m)      = min(1, m / ramp_months)                 # people take time to use new tools
    deflected        = tickets * deflection_rate * adoption    # solved by self-service AI, no agent
    assisted         = (tickets - deflected)                   # still handled by an agent...
    hours_saved      = deflected * minutes / 60
                     + assisted * minutes * assist_time_saving * adoption / 60
                     - deflected * review_minutes / 60          # people still sample AI answers
    benefit          = hours_saved * loaded_hourly_cost
    ai_cost          = tickets * adoption * calls * (tokens_in * price_in + tokens_out * price_out) / 1e6
    net              = benefit - ai_cost - platform - run

    one-time cost    = build + change_and_training (month 0)
    NPV              = -one_time + sum(net(m) / (1 + r/12)^m)
    payback month    = first month where cumulative net >= one-time cost

"Hours saved" is capacity, not cash. It becomes cash only if the time goes to
other work you would otherwise pay for (backlog, fewer contractors, avoided hires).
Say that out loud in every business case.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import DATA_DIR

KEY_DRIVERS = ["tickets_per_month", "minutes_per_ticket", "loaded_hourly_cost", "deflection_rate",
               "assist_time_saving", "price_input_per_mtok", "run_cost_per_month", "build_cost"]


def load_inputs(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or DATA_DIR / "roi_inputs.json").read_text())


def scenario_inputs(base: dict[str, Any], name: str) -> dict[str, Any]:
    inputs = {k: v for k, v in base.items() if not k.startswith("_") and k != "scenarios"}
    inputs.update(base.get("scenarios", {}).get(name, {}))
    return inputs


@dataclass
class Month:
    month: int
    adoption: float
    hours_saved: float
    benefit: float
    ai_cost: float
    fixed_cost: float
    net: float
    cumulative: float


@dataclass
class RoiResult:
    months: list[Month]
    one_time: float
    npv: float
    payback_month: int | None
    roi_pct: float
    steady_net_per_month: float
    steady_hours_per_month: float
    steady_ai_cost_per_month: float
    ai_cost_per_ticket: float


def compute(p: dict[str, Any]) -> RoiResult:
    tickets = p["tickets_per_month"]
    minutes = p["minutes_per_ticket"]
    per_call = p["input_tokens_per_call"] * p["price_input_per_mtok"] + p["output_tokens_per_call"] * p["price_output_per_mtok"]
    ai_cost_per_ticket = p["ai_calls_per_ticket"] * per_call / 1e6
    fixed = p["platform_cost_per_month"] + p["run_cost_per_month"]
    one_time = p["build_cost"] + p["change_and_training_cost"]
    monthly_rate = p["annual_discount_rate"] / 12

    months: list[Month] = []
    cumulative = -one_time
    npv = -one_time
    payback = None
    for m in range(1, p["horizon_months"] + 1):
        adoption = min(1.0, m / max(p["ramp_months"], 1))
        deflected = tickets * p["deflection_rate"] * adoption
        assisted = tickets - deflected
        hours = (deflected * minutes / 60
                 + assisted * minutes * p["assist_time_saving"] * adoption / 60
                 - deflected * p["review_minutes_per_deflected"] / 60)
        benefit = hours * p["loaded_hourly_cost"]
        ai_cost = tickets * adoption * ai_cost_per_ticket
        net = benefit - ai_cost - fixed
        cumulative += net
        npv += net / (1 + monthly_rate) ** m
        if payback is None and cumulative >= 0:
            payback = m
        months.append(Month(m, adoption, hours, benefit, ai_cost, fixed, net, cumulative))

    total_cost = one_time + sum(x.ai_cost + x.fixed_cost for x in months)
    total_benefit = sum(x.benefit for x in months)
    last = months[-1]
    return RoiResult(
        months=months, one_time=one_time, npv=npv, payback_month=payback,
        roi_pct=(total_benefit - total_cost) / total_cost * 100 if total_cost else 0.0,
        steady_net_per_month=last.net, steady_hours_per_month=last.hours_saved,
        steady_ai_cost_per_month=last.ai_cost, ai_cost_per_ticket=ai_cost_per_ticket,
    )


def sensitivity(p: dict[str, Any], swing: float = 0.25) -> list[tuple[str, float, float]]:
    """NPV when each key driver moves down and up by `swing` (a tornado chart in table form)."""
    rows = []
    for key in KEY_DRIVERS:
        low, high = copy.deepcopy(p), copy.deepcopy(p)
        low[key] = p[key] * (1 - swing)
        high[key] = p[key] * (1 + swing)
        rows.append((key, compute(low).npv, compute(high).npv))
    rows.sort(key=lambda r: abs(r[2] - r[1]), reverse=True)
    return rows


def money(x: float) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def summary_table(base: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    for name in base.get("scenarios", {"expected": {}}):
        r = compute(scenario_inputs(base, name))
        rows.append({
            "Scenario": name,
            "Hours saved / month (full adoption)": f"{r.steady_hours_per_month:,.0f}",
            "AI usage cost / month": money(r.steady_ai_cost_per_month),
            "Net benefit / month": money(r.steady_net_per_month),
            "Payback": f"month {r.payback_month}" if r.payback_month else "not within horizon",
            "3-year NPV": money(r.npv),
            "3-year ROI": f"{r.roi_pct:,.0f}%",
        })
    return rows
