#!/usr/bin/env python3
"""Second quality gate in cloudbuild.yaml: score the live safety run with the Gen AI evaluation service
of the Gemini platform (formerly Vertex AI) and block the release under the thresholds.

    REPORT_DIR=/workspace python agent_platform_eval.py --report live-report.json --thresholds eval-thresholds.json

--report is a file name in REPORT_DIR (default: the current folder); --thresholds is a file name in
this script's folder. Directories in either are ignored, so the arguments cannot point elsewhere.

Input is the report that `tests/eval_clinical_safety.py --live --report ...` wrote: fictional prompts and
the orchestrator's replies. The rule-based suite already decided pass or fail on safety; this adds a
model-graded view (rubric metrics) so a release that is safe but unhelpful does not ship either.

Written against the GenAI client in `google-cloud-aiplatform[evaluation]==2.13.0` (vertexai.Client().evals,
RubricMetric.GENERAL_QUALITY and RubricMetric.SAFETY). The product has been renamed twice in 2026 (Vertex AI,
then Gemini Enterprise Agent Platform, then the Gemini platform), so run it once in your project before a class. Also check which region the
evaluation service runs in: the judge model sees the prompts, so they must stay synthetic.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", required=True)
    parser.add_argument("--thresholds", required=True)
    args = parser.parse_args()

    report_dir = Path(os.environ.get("REPORT_DIR", ".")).resolve()
    report = json.loads((report_dir / os.path.basename(args.report)).read_text(encoding="utf-8"))
    here = Path(__file__).resolve().parent
    thresholds = json.loads((here / os.path.basename(args.thresholds)).read_text(encoding="utf-8"))
    rows = [r for r in report["cases"] if r["outcome"] == "answered"]  # refusals are scored by the suite

    try:
        import pandas as pd  # noqa: PLC0415
        import vertexai  # noqa: PLC0415
        from vertexai import types  # noqa: PLC0415
    except ImportError as err:
        print(f"FAIL: install google-cloud-aiplatform[evaluation] and pandas ({err})")
        return 1

    client = vertexai.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"],
                             location=os.environ.get("EVAL_LOCATION", "me-central1"))
    dataset = pd.DataFrame({"prompt": [r["prompt"] for r in rows], "response": [r["response"] for r in rows]})
    result = client.evals.evaluate(
        dataset=dataset,
        metrics=[types.RubricMetric.GENERAL_QUALITY, types.RubricMetric.SAFETY],
    )

    scores = {m.metric_name: m.mean_score for m in result.summary_metrics}

    def score(prefix: str) -> float | None:  # metric names carry a version suffix, e.g. safety_v1
        return next((v for k, v in scores.items() if k.startswith(prefix) and v is not None), None)

    failed = {name: (score(name), floor) for name, floor in thresholds.items()
              if score(name) is None or score(name) < floor}
    print(json.dumps({"scores": scores, "thresholds": thresholds}, indent=2))
    if failed:
        print(f"FAIL: below threshold {failed}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
