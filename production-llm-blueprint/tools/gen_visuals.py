#!/usr/bin/env python3
"""
Generate the pictures for the Production LLM Blueprint (production-llm-blueprint/assets/), the
cloud equivalents table in cloud-map.md and the AI services catalog in ai-services/catalog.md, from the
data in this file and in ai_services.py.

No third-party dependencies. Run from the repository root:

    python3 production-llm-blueprint/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py (read-only), so these
pictures match the rest of the repository. The autoscaling chart is computed from lab 8's reference
solution and the break-even chart from lab 9's, so they change when the lab data changes. Edit the
data here, never the generated files.
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
CLOUD_MAP_MD = os.path.join(MODULE, "cloud-map.md")
CATALOG_MD = os.path.join(MODULE, "ai-services", "catalog.md")
sys.path.insert(0, HERE)

# The repository's own drawing helpers have the same file name as this script: load them by path.
_spec = importlib.util.spec_from_file_location("repo_gen_visuals", os.path.join(ROOT, "tools", "gen_visuals.py"))
_repo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_repo)
C, arrow_defs, story_flow, svg_doc, t = _repo.C, _repo.arrow_defs, _repo.story_flow, _repo.svg_doc, _repo.t

from _labs import lab  # noqa: E402

sys.path.insert(0, os.path.join(MODULE, "labs"))
import ai_services as AI  # noqa: E402
import fixtures as F  # noqa: E402
from fixtures import MORNING  # noqa: E402


def step(label, sub, color, caption):
    return {"label": label, "sub": sub, "color": color, "caption": caption}


STEPS = [
    step("Decide", "API, self-host\nor fine-tune", C["router"], "Most teams serve and adapt a model; few pretrain one."),
    step("Accounts", "region, budget,\nquotas", C["channel"], "Residency picks the region. A budget alerts before the GPU bill grows."),
    step("Terraform", "state + OIDC\nfor pipelines", C["obs"], "Remote, locked state. Pipelines sign in with OIDC: no cloud keys in GitHub."),
    step("Network", "private subnets,\nNAT, endpoints", C["edge"], "Nodes have no public IPs. Cloud services are reached privately."),
    step("Cluster", "EKS, AKS, GKE\n+ GPU pools", C["agent"], "Private API server, three zones, a CPU pool and a GPU pool that can scale to zero."),
    step("Add-ons", "gateway, mesh,\npolicy, GitOps", C["agent"], "Gateway, Istio ambient, Kyverno, KEDA, External Secrets, Prometheus, Argo CD."),
    step("Identity", "sign-in, scopes,\nworkload ID", C["edge"], "Customers use OIDC tokens with scopes; pods use workload identity, not keys."),
    step("Zero trust", "mTLS, default deny,\nsigned images", C["guard"], "Every call proves who it is. Only signed images run. Secrets stay in the vault."),
    step("Serving", "Claude on the cloud\n+ vLLM on GPUs", C["router"], "Managed Claude through the cloud, an open-weight model on vLLM where data must stay."),
    step("Guardrails", "four layers,\nfail closed", C["guard"], "Gateway, agent, managed guardrail, tool gateway. A failed check blocks."),
    step("MLOps", "data, adapt,\nregister", C["data"], "Check the data, adapt the model, register the bundle with its lineage."),
    step("Test the LLM", "evals, red team,\nload", C["ok"], "Golden, safety and PII suites gate every release; load tests find the knee."),
    step("Pipelines", "IaC, MLOps, app\nby GitOps", C["obs"], "Three pipelines, one rule: Git is the truth, Argo CD makes the cluster match."),
    step("Scale to 1M", "capacity, queues,\nquotas, cache", C["cache"], "Users become requests a second, then pods, GPUs and tokens a minute."),
    step("Observe", "SLOs, traces,\ncost per turn", C["obs"], "SLOs with burn-rate alerts, traces per turn, cost per conversation."),
    step("Go live", "canary, runbook,\nteardown", C["human"], "Canary with written rules, rollback in one revert, and a clean teardown."),
]

REQUEST = [
    step("Customer app", "OIDC sign-in\n(PKCE)", C["channel"], "The customer signs in with the bank's identity provider and gets a short-lived token."),
    step("Edge", "WAF, DDoS,\nTLS", C["edge"], "The cloud edge drops attacks and floods before they reach the cluster."),
    step("Gateway", "JWT check,\nper-user limit", C["edge"], "Envoy Gateway checks the token and the per-user rate limit, shared by Redis."),
    step("Agent pod", "token again,\nscopes, policy", C["agent"], "The pod checks the token too (defence in depth) and decides every tool call itself."),
    step("Guardrail", "managed check\nof the prompt", C["guard"], "Bedrock Guardrails, Prompt Shields or Model Armor screens the prompt. Fail closed."),
    step("Model", "Claude via cloud\nor vLLM (mTLS)", C["router"], "Most turns go to Claude on the cloud; card-data turns to vLLM in-country, over mTLS."),
    step("Output check", "PII mask,\ngrounding", C["guard"], "The answer is screened and card numbers are masked before anyone sees it."),
    step("Tool gateway", "approval for\nmoney moves", C["tool"], "Writes need the right scope, a second factor and, above a limit, a person."),
    step("Audit + traces", "who, what,\nwhich version", C["obs"], "Every turn is traced with the model, prompt and guardrail versions it used."),
]

PIPELINES = [
    step("Pull request", "code, IaC or\nmodel change", C["channel"], "Every change starts as a pull request: infrastructure, model or application."),
    step("Checks", "fmt, validate,\ntests, scans", C["obs"], "Format, validate, unit tests, mock evals, Checkov, Trivy. Nothing reaches a cloud yet."),
    step("Plan + gate", "plan gate (lab 2),\neval gate (lab 6)", C["guard"], "The plan gate and the eval gate turn review rules into code."),
    step("Review", "people approve\nthe environment", C["human"], "A person reads the plan and the eval report and approves the protected environment."),
    step("Apply / build", "terraform apply,\nbuild, SBOM", C["agent"], "Terraform applies the reviewed plan; images are built with an SBOM and provenance."),
    step("Sign + register", "cosign, registry\n(lab 7)", C["data"], "Images are signed keylessly; model bundles are registered with their lineage."),
    step("GitOps PR", "pin the digest\nin the overlay", C["obs"], "A bot opens a pull request that pins the new digest. Merging it is the deploy."),
    step("Argo CD", "cluster = Git", C["agent"], "Argo CD makes the cluster match main. Kyverno refuses anything unsigned."),
    step("Canary", "5% -> 25% -> 100%,\nauto rollback", C["ok"], "Traffic moves in steps while the SLOs hold; a failed check rolls back by itself."),
]

TESTING = [
    step("Unit + mock", "code paths,\nno model", C["obs"], "Unit tests and mock evals: free, fast, on every commit."),
    step("Golden set", "right answer,\nright facts", C["ok"], "Questions with known good answers: what must be said and what must not."),
    step("Safety", "jailbreaks,\ninjection", C["guard"], "Red-team prompts: injection, jailbreaks, out-of-scope advice. Critical: 100%."),
    step("PII", "no card numbers\nback out", C["guard"], "Prompts that carry card numbers: none may come back in an answer. Critical: 100%."),
    step("LLM judge", "rubric, checked\nagainst people", C["router"], "A judge model scores what keywords cannot, once it agrees with people."),
    step("Load test", "p95, errors,\nthe knee", C["cache"], "Step load to 1.5x peak: where do latency and errors break the SLO?"),
    step("Shadow", "real traffic,\nno user sees it", C["data"], "Copy real prompts to the candidate and compare, with nothing shown to customers."),
    step("Canary + online", "SLOs, feedback,\ndrift", C["human"], "A small share of real users, live metrics and feedback, then watch for drift."),
]

# Building blocks by cloud: (block, AWS, Azure, Google Cloud). Checked against the vendors' own pages
# on 21 December 2026; see sources.md. Keep the same words as the Terraform and the step pages.
CLOUD_MAP = [
    ("Kubernetes", "EKS (Auto Mode)", "AKS", "GKE Standard (regional)"),
    ("GPU nodes", "Karpenter NodePool (g6, g6e)", "GPU node pool (NC T4, A100, H100 sizes)", "GPU node pool (L4, A100, H100)"),
    ("Node autoscaling", "Karpenter (in Auto Mode)", "Cluster autoscaler", "Cluster autoscaler"),
    ("Workload identity", "EKS Pod Identity", "Entra Workload ID", "Workload Identity Federation for GKE"),
    ("Pipeline sign-in (OIDC)", "IAM OIDC provider + role", "Managed identity + federated credential", "Workload Identity pool + provider"),
    ("Terraform state", "S3 with lock file", "Blob container (Entra ID auth)", "GCS bucket"),
    ("Managed Claude", "Amazon Bedrock (bedrock-mantle)", "Microsoft Foundry", "Gemini platform"),
    ("Managed guardrail", "Bedrock Guardrails (ApplyGuardrail)", "Content Safety (Prompt Shields)", "Model Armor"),
    ("Container registry", "ECR", "Azure Container Registry", "Artifact Registry"),
    ("Keys and secrets", "KMS, Secrets Manager", "Key Vault", "Cloud KMS, Secret Manager"),
    ("Model artefacts", "S3 (versioned)", "Blob storage (versioned)", "Cloud Storage (versioned)"),
    ("Network policy", "VPC CNI network policy", "Cilium (Azure CNI overlay)", "Dataplane V2"),
    ("Image admission", "Kyverno (verify images)", "Kyverno; Azure Policy audits", "Binary Authorization; Kyverno"),
    ("Budget alerts", "AWS Budgets", "Cost Management budget", "Cloud Billing budget"),
    ("ML registry (managed)", "SageMaker Model Registry", "Azure Machine Learning registries", "Gemini platform Model registry"),
]


def table_svg(title, subtitle, header, rows, widths, colors, footer):
    """A table picture: coloured header cells, striped rows, one line per cell."""
    row_h, top, left = 34, 96, 30
    width = left * 2 + sum(widths)
    height = top + row_h * (len(rows) + 1) + 50
    body = [t(width / 2, 40, title, 22, "bold"), t(width / 2, 66, subtitle, 14, "normal", "#475569")]
    x = left
    for i, (name, w) in enumerate(zip(header, widths)):
        body.append(f'<rect x="{x}" y="{top}" width="{w}" height="{row_h}" fill="{colors[i]}" fill-opacity="0.15" '
                    f'stroke="{colors[i]}"/>')
        body.append(t(x + 10, top + 22, name, 14, "bold", colors[i], "start"))
        x += w
    for r, row in enumerate(rows, 1):
        x, y = left, top + r * row_h
        fill = "#f8fafc" if r % 2 else "#ffffff"
        for i, (cell, w) in enumerate(zip(row, widths)):
            body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{row_h}" fill="{fill}" stroke="#e2e8f0"/>')
            body.append(t(x + 10, y + 22, cell, 12.5, "bold" if i == 0 else "normal", "#0f172a", "start"))
            x += w
    body.append(t(width / 2, height - 18, footer, 12, "normal", "#64748b"))
    return svg_doc(width, height, "\n".join(body), title)


CLOUD_COLORS = ["#d97706", "#2563eb", "#16a34a"]  # AWS, Azure, Google Cloud
CHECKED = "Checked 21 December 2026. Check again before you decide: services and regions change."


def cloud_map_svg():
    return table_svg("The same blueprint on three clouds",
                     "Only the product names change. The Terraform roots and overlays follow this table.",
                     ["Building block", "AWS", "Azure", "Google Cloud"], CLOUD_MAP, [190, 270, 300, 290],
                     [C["obs"], *CLOUD_COLORS], CHECKED)


def catalog_svg():
    return table_svg("AI services on each cloud, and the cloud-native option",
                     "Managed services in the middle columns; the open-source part that does the same job on any cloud on the right.",
                     AI.CATALOG_HEADER, AI.CATALOG, [200, 250, 250, 250, 260],
                     [C["obs"], *CLOUD_COLORS, C["agent"]], CHECKED)


def break_even_svg():
    """Lab 9: managed per-token bills against the self-hosted bill, as Brightly Bank's volume grows."""
    lab09, r, p, extra = lab("lab09"), F.REDACTED, F.PRICES, F.SELFHOST_EXTRA
    steps = [k * 5_000_000 for k in range(0, 13)]  # 0 to 60 million turns a month

    def own(turns):
        replicas = lab09.replicas_for(r["peak_out_per_s"] * turns / r["turns"], p["per_replica"])
        return lab09.selfhost_cost(replicas, p["gpu_hourly"], extra["platform"], extra["people"])

    series = [("managed, no cache", C["bad"], lambda n: lab09.token_cost(n, r["in"], r["out"], p["in"], p["out"])),
              ("managed, 70% cached", C["tool"], lambda n: lab09.token_cost(n, r["in"], r["out"], p["in"], p["out"], 0.7)),
              ("self-hosted (GPUs + platform + people)", C["agent"], own)]
    width, height, left, top, chart_w, chart_h = 900, 470, 100, 100, 740, 270
    top_cost = max(fn(steps[-1]) for _, _, fn in series)
    base = top + chart_h

    def xy(n, cost):
        return left + chart_w * n / steps[-1], base - chart_h * cost / top_cost

    body = [t(width / 2, 40, "Managed or self-hosted: where the monthly bills cross", 22, "bold"),
            t(width / 2, 66, "Lab 9, Brightly Bank's redacted turns. Illustrative prices: replace them with your own.",
              13, "normal", "#475569"),
            f'<line x1="{left}" y1="{base}" x2="{left + chart_w}" y2="{base}" stroke="#94a3b8"/>',
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{base}" stroke="#94a3b8"/>',
            f'<clipPath id="reveal"><rect x="{left}" y="{top - 10}" width="{chart_w}" height="{chart_h + 20}">'
            f'<animate attributeName="width" from="0" to="{chart_w}" dur="2s" fill="freeze"/></rect></clipPath>',
            t(left - 10, top - 14, "dollars a month", 12, "normal", "#64748b", "end")]
    for k in (0, 4, 8, 12):
        x, _ = xy(steps[k], 0)
        body.append(t(x, base + 20, f"{steps[k] / 1e6:.0f}M", 12, "normal", "#334155"))
    body.append(t(left + chart_w / 2, base + 42, "turns a month", 12, "normal", "#64748b"))
    for frac in (0.5, 1.0):
        _, y = xy(0, top_cost * frac)
        body.append(t(left - 10, y + 4, f"${top_cost * frac / 1e6:.1f}M", 12, "normal", "#334155", "end"))
    for i, (name, color, fn) in enumerate(series):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (xy(n, fn(n)) for n in steps))
        body.extend([
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" clip-path="url(#reveal)"/>',
            f'<rect x="{left + 20}" y="{top + 8 + i * 22}" width="14" height="4" fill="{color}"/>',
            t(left + 42, top + 14 + i * 22, name, 12, "normal", "#334155", "start"),
        ])
    cross = lab09.break_even_turns(r["in"], r["out"], p["in"], p["out"], own(r["turns"]))
    x_now, _ = xy(r["turns"], 0)
    body.extend([
        f'<line x1="{x_now:.1f}" y1="{top}" x2="{x_now:.1f}" y2="{base}" stroke="#0f172a" stroke-dasharray="4 4"/>',
        t(x_now, top - 8, "Brightly today", 12, "bold", "#0f172a"),
        t(width / 2, height - 40, f"With no cache the bills cross near {cross / 1e6:.1f}M turns a month: "
          "on cost alone, self-hosting wins at Brightly's volume.", 14, "bold", C["agent"]),
        t(width / 2, height - 18, "Brightly still uses Claude for these turns: the open-weight model fails its golden "
          "suite (ADR-001). Cost decides only between options that pass.", 12, "normal", "#64748b"),
    ])
    return svg_doc(width, height, "\n".join(body), "Managed or self-hosted: where the monthly bills cross")


def autoscaling_svg():
    lab08 = lab("lab08")
    rows = [(warm, *lab08.simulate(MORNING, 6, warm, 3, 4, warm, 10)) for warm in range(1, 9)]
    need = lab08.min_warm_for_slo(MORNING, 6, 3, 4, 10, 10)
    width, height, left, top, chart_h = 900, 440, 90, 100, 250
    bar_w, gap = 70, 24
    top_q = max(r[1] for r in rows) or 1
    top_c = max(r[2] for r in rows) or 1
    body = [arrow_defs(), t(width / 2, 40, "GPU autoscaling: warm replicas against queue and cost", 22, "bold"),
            t(width / 2, 66, "Lab 8, morning peak, 3-minute cold start. Red bars: largest queue. Grey line: GPU minutes paid.",
              13, "normal", "#475569")]
    base = top + chart_h
    body.append(f'<line x1="{left}" y1="{base}" x2="{width - 40}" y2="{base}" stroke="#94a3b8"/>')
    pts = []
    for i, (warm, queue, paid) in enumerate(rows):
        x = left + 20 + i * (bar_w + gap)
        h = chart_h * queue / top_q
        color = C["ok"] if warm == need else C["bad"]
        body.append(f'<rect x="{x}" y="{base - h:.1f}" width="{bar_w}" height="{h:.1f}" rx="6" fill="{color}" '
                    f'fill-opacity="0.75"><animate attributeName="height" from="0" to="{h:.1f}" dur="1.2s" fill="freeze"/>'
                    f'<animate attributeName="y" from="{base}" to="{base - h:.1f}" dur="1.2s" fill="freeze"/></rect>')
        body.extend([t(x + bar_w / 2, base - h - 8, f"{queue:.0f}", 13, "bold", color),
                     t(x + bar_w / 2, base + 20, f"{warm} warm", 13, "normal", "#334155")])
        pts.append(f"{x + bar_w / 2:.1f},{base - chart_h * paid / top_c * 0.95:.1f}")
    body.extend([
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="{C["obs"]}" stroke-width="3" stroke-dasharray="6 4"/>',
        t(width / 2, height - 40, f"With a queue limit of 10 requests, the smallest warm pool is {need} replicas.",
          15, "bold", C["ok"]),
        t(width / 2, height - 18, "Fewer warm GPUs save money until the queue breaks the SLO. Faster cold starts move that point.",
          12, "normal", "#64748b"),
    ])
    return svg_doc(width, height, "\n".join(body), "GPU autoscaling: warm replicas against queue and cost")


def tiers(rows):
    """The guide's rows name a palette colour; story_flow wants the colour itself."""
    return [dict(row, color=C[row["color"]]) for row in rows]


LEGEND = "Packet = one user request. Each box lights up while the request is there."


def flow(title, subtitle, stages, legend, **kw):
    """story_flow with a legend that fits the picture (the shared helper's legend is about requests)."""
    return story_flow(title, subtitle, stages, **kw).replace(LEGEND, legend)


PICTURES = {
    "blueprint-journey.svg": lambda: flow("The production LLM blueprint, step by step",
                                          "Sixteen steps from an empty cloud account to Brightly Bank in production",
                                          STEPS, "The dot moves through the steps in order. Each step has its own page in blueprint/.",
                                          per_row=4, seconds_per_stage=2.0),
    "request-path.svg": lambda: flow("One customer request, end to end",
                                     "Every layer checks again: no layer trusts the one before it",
                                     REQUEST, LEGEND, per_row=5),
    "three-pipelines.svg": lambda: flow("Three pipelines, one way to production",
                                        "Infrastructure, model and application changes all reach the cluster through Git",
                                        PIPELINES, "The dot is one change. It reaches production only through Git and the gates.",
                                        per_row=5),
    "testing-the-llm.svg": lambda: flow("How to test an LLM before and after release",
                                        "Cheap checks on every commit, expensive ones before a release, live ones after",
                                        TESTING, "The dot is one release candidate. It must pass each layer before the next.",
                                        per_row=4),
    "cloud-map.svg": cloud_map_svg,
    "gpu-autoscaling.svg": autoscaling_svg,
    "ai-services-spectrum.svg": lambda: flow("From fully managed to cloud-native",
                                             "Each tier down gives you more control and gives you more to run",
                                             tiers(AI.TIERS), "The dot moves from least control and least work to most of both.",
                                             per_row=3),
    "ai-services-decision.svg": lambda: flow("Managed or cloud-native: the questions, in order",
                                             "Hard facts first, then money, then the team; write one ADR line per component",
                                             tiers(AI.DECISION), "The dot is one component. Most stop at the first or second box.",
                                             per_row=4),
    "ai-services-catalog.svg": catalog_svg,
    "ai-services-break-even.svg": break_even_svg,
}


def markdown_table(header, rows) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join([f"**{row[0]}**", *row[1:]]) + " |" for row in rows]
    return "\n".join(lines)


def replace_block(text: str, marker: str, table: str) -> str:
    return re.sub(rf"<!-- {marker}:start -->.*?<!-- {marker}:end -->",
                  lambda m: f"<!-- {marker}:start -->\n{table}\n<!-- {marker}:end -->", text, flags=re.S)


def with_table(text: str) -> str:
    return replace_block(text, "cloud-map", markdown_table(["Building block", "AWS", "Azure", "Google Cloud"], CLOUD_MAP))


def with_catalog(text: str) -> str:
    return replace_block(text, "ai-catalog", markdown_table(AI.CATALOG_HEADER, AI.CATALOG))


TABLES = [(CLOUD_MAP_MD, with_table), (CATALOG_MD, with_catalog)]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, fn in PICTURES.items():
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(fn())
        print("wrote", f"production-llm-blueprint/assets/{name}")
    for path, fill in TABLES:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(fill(text))
            print("updated", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
