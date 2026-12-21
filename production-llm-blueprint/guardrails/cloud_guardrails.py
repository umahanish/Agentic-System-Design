"""Managed guardrails on the three clouds, behind one function (blueprint step 10).

    verdict = check("aws", text, source="INPUT", config=cfg, transport=send)   # "allow" or "block"

Each cloud has its own API and JSON. This module builds the request, sends it with a transport you
pass in, and reads the answer with the rules from lab 5 (cloud_verdict), failing closed: an error, a
timeout or an answer it cannot read is a block.

  aws    Amazon Bedrock Guardrails, ApplyGuardrail:
         POST https://bedrock-runtime.<region>.amazonaws.com/guardrail/<id>/version/<version>/apply
         body {"source": "INPUT"|"OUTPUT", "content": [{"text": {"text": ...}}]}  (SigV4-signed)
  azure  Azure AI Content Safety, Prompt Shields:
         POST <endpoint>/contentsafety/text:shieldPrompt?api-version=2024-09-01
         body {"userPrompt": ..., "documents": [...]}  (Entra ID token, no keys)
  gcp    Model Armor: POST https://modelarmor.<location>.rep.googleapis.com/v1/<template>:sanitizeUserPrompt
         body {"userPromptData": {"text": ...}}; answers use :sanitizeModelResponse with
         {"modelResponseData": {"text": ...}}  (OAuth token from Workload Identity)

The transport signs and sends: `transport(cloud, url, body) -> dict`. Offline tests pass a fake one.
`default_transport()` builds a real one from boto3, azure-identity or google-auth if they are
installed; this file itself needs only the standard library. Check each API's current reference
before you rely on a field: the links are in ../sources.md.
"""

from __future__ import annotations

import importlib.util
import json
import urllib.request
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "plb_lab05", Path(__file__).resolve().parents[1] / "labs" / "solutions" / "lab05.py")
_lab05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_lab05)
cloud_verdict = _lab05.cloud_verdict

AZURE_API_VERSION = "2024-09-01"


def build_request(cloud: str, text: str, source: str, config: dict, documents: list | None = None) -> tuple:
    """(url, body) for one check. source is INPUT (the customer's message) or OUTPUT (the model's answer).
    documents: third-party text that came with the prompt (emails, web pages, tool results)."""
    if cloud == "aws":
        url = (f"https://bedrock-runtime.{config['region']}.amazonaws.com/guardrail/"
               f"{config['guardrail_id']}/version/{config['guardrail_version']}/apply")
        content = [{"text": {"text": t}} for t in [text, *(documents or [])]]
        return url, {"source": source, "content": content}
    if cloud == "azure":
        url = f"{config['endpoint'].rstrip('/')}/contentsafety/text:shieldPrompt?api-version={AZURE_API_VERSION}"
        return url, {"userPrompt": text, "documents": list(documents or [])}
    if cloud == "gcp":
        method, field = (("sanitizeUserPrompt", "userPromptData") if source == "INPUT"
                         else ("sanitizeModelResponse", "modelResponseData"))
        url = f"https://modelarmor.{config['location']}.rep.googleapis.com/v1/{config['template']}:{method}"
        return url, {field: {"text": text}}
    raise ValueError(f"unknown cloud {cloud!r}: use aws, azure or gcp")


def check(cloud: str, text: str, source: str, config: dict, transport, documents: list | None = None) -> str:
    """allow or block. Prompt Shields screens prompts only, so on Azure an OUTPUT check is allowed here
    and the answer is screened by the other layers (the agent's output guard and the eval suites)."""
    if cloud == "azure" and source == "OUTPUT":
        return "allow"
    try:
        url, body = build_request(cloud, text, source, config, documents)
        return cloud_verdict(cloud, transport(cloud, url, body))
    # Fail closed: any failure of the safety check blocks.
    except Exception:  # noqa: BLE001
        return "block"


def default_transport(timeout: float = 2.0):  # pragma: no cover - needs cloud credentials
    """A transport that signs requests with the workload's own identity. Needs, for the cloud you use:
    boto3 (aws), azure-identity (azure) or google-auth (gcp)."""
    def send(cloud: str, url: str, body: dict) -> dict:
        data = json.dumps(body).encode()
        headers = {"content-type": "application/json"}
        if cloud == "aws":
            import boto3
            from botocore.auth import SigV4Auth
            from botocore.awsrequest import AWSRequest
            session = boto3.Session()
            req = AWSRequest(method="POST", url=url, data=data, headers=headers)
            SigV4Auth(session.get_credentials(), "bedrock", session.region_name).add_auth(req)
            headers = dict(req.headers)
        elif cloud == "azure":
            from azure.identity import DefaultAzureCredential
            token = DefaultAzureCredential().get_token("https://cognitiveservices.azure.com/.default").token
            headers["authorization"] = f"Bearer {token}"
        else:
            import google.auth
            import google.auth.transport.requests
            creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
            creds.refresh(google.auth.transport.requests.Request())
            headers["authorization"] = f"Bearer {creds.token}"
        # build_request() makes the URL from each cloud's fixed host name and your own config.
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return json.load(resp)
    return send
