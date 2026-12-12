# Stage 5 lab: build a business case a CFO would sign (75 minutes)

No API key needed. Work in pairs: one person plays the project lead, the other plays a sceptical finance partner.

```bash
cd beyond-prompt-engineering/code
python stage5_roi.py
```

## Exercise 1: score your own use cases (10 minutes)

List three processes from your own work where people lose time. Score each on value, feasibility, risk and data readiness (1 to 5) using the table in the [lesson](README.md#3-pick-the-right-first-use-case). For the winner, write which stage of this course it needs: plain automation, context engineering, a workflow or an agent.

**Done when:** you can say in one sentence why the winner beats the runner-up.

## Exercise 2: stress the assumptions (15 minutes)

Run each line and write down the expected-case payback and NPV:

```bash
python stage5_roi.py --set deflection_rate=0.10                                 # people do not trust self-service
python stage5_roi.py --set loaded_hourly_cost=22.5                              # only half the saved time becomes money
python stage5_roi.py --set price_input_per_mtok=8 --set price_output_per_mtok=40 # the model costs twice as much
```

**Discuss:** which change hurts most? What would you do in the pilot to protect against it?

## Exercise 3: find the break-even point (10 minutes)

Write a short script that finds the lowest deflection rate at which the 3-year NPV is still positive when agents get no time saving at all. Then do the reverse: the lowest assist saving when there is no deflection.

**Done when:** you can tell a sponsor "the project pays for itself as long as at least X% of tickets are solved by self-service".

## Exercise 4: add cash realisation to the model (10 minutes)

The lesson says hours saved are capacity, not cash. Add an input `cash_realisation` (default 1.0) to `compute()` in [`bpe/roi.py`](../code/bpe/roi.py) so that only that share of the saved time counts as money.

**Done when:** `python stage5_roi.py --set cash_realisation=0.5` gives the same NPV as Exercise 2's `loaded_hourly_cost=22.5` run, and the unit tests still pass.

## Exercise 5: your own numbers (20 minutes)

Copy `data/roi_inputs.json` to `my_inputs.json`. Replace every number with your own estimate for the use case you picked in Exercise 1, and write next to each one (in the `_about` field or a notes file) where the number came from.

```bash
python stage5_roi.py --inputs my_inputs.json --markdown my-case-numbers.md
```

**Done when:** your finance partner has challenged every input and you have either defended it or changed it.

## Exercise 6: the one-page business case (10 minutes)

Fill in the [business case template](business-case-template.md) with your numbers. Present it in two minutes. The listener may ask one question only.

---

## Solutions

<details>
<summary>Exercise 1</summary>

There is no single right answer. Strong answers pick something frequent and measurable (for example "answering repeat questions about the VPN and password policy"), avoid starting with anything that changes accounts, money or access, and say which data already exists. A weak answer picks the most exciting idea rather than the most painful process.
</details>

<details>
<summary>Exercise 2</summary>

| What changed | Expected payback | Expected 3-year NPV |
|---|---|---|
| Nothing (baseline) | month 6 | $680,813 |
| Deflection 10% instead of 25% | month 8 | $412,121 |
| Only half the saved time becomes money | month 11 | $218,356 |
| Model price doubled | month 6 | $671,272 |

Half cash realisation hurts most; in that run the conservative case needs 29 months to pay back and makes only $14,274 over three years. The model price barely matters: AI usage goes from $324 to $648 a month next to $31,275 of monthly benefit. Protect against the big risks in the pilot: agree with the service desk manager *in advance* what the freed time will be used for (the backlog, absorbing growth without hiring), and publish the stage 4 scorecard so people trust self-service.
</details>

<details>
<summary>Exercise 3</summary>

```python
from bpe.roi import compute, load_inputs, scenario_inputs

base = scenario_inputs(load_inputs(), "expected")

def break_even(key, **fixed):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if compute({**base, **fixed, key: mid}).npv < 0:
            lo = mid
        else:
            hi = mid
    return hi

print(f"Deflection needed with no assist: {break_even('deflection_rate', assist_time_saving=0):.1%}")
print(f"Assist saving needed with no deflection: {break_even('assist_time_saving', deflection_rate=0):.1%}")
```

Output: about 10.8% deflection, or about 10.2% assist saving. Either lever alone at roughly a tenth of the work pays for the project over three years. That is a much easier promise to make than "25%".
</details>

<details>
<summary>Exercise 4</summary>

One line in `compute()`:

```python
benefit = hours * p["loaded_hourly_cost"] * p.get("cash_realisation", 1.0)
```

`python stage5_roi.py --set cash_realisation=0.5` then shows expected payback in month 11 and NPV $218,356, the same as halving the hourly cost. Using `p.get(..., 1.0)` keeps every existing input file and test working. Add `"cash_realisation": 1.0` to `data/roi_inputs.json` so the next reader sees the assumption.
</details>

<details>
<summary>Exercises 5 and 6</summary>

Check the finished case against this list:

- Every input has a source: a system, finance or a time study. Vendor claims are marked as such.
- Three scenarios, and the conservative one is believable on its own.
- Saved time is described as capacity, with a plan for what it will be used for.
- The risks section names the stage 4 evidence (accuracy, privacy, red-team) and the approval step for any action.
- There is one measurable success criterion for the pilot, with a date.
</details>
