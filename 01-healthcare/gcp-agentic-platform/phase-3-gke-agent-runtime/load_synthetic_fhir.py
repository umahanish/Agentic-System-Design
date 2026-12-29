#!/usr/bin/env python3
"""Load the fictional patients, conditions, allergies and slots into a sandbox FHIR store (Lab 8).

    python load_synthetic_fhir.py --dry-run                      print the FHIR transaction, send nothing
    python load_synthetic_fhir.py --fhir-store projects/P/locations/me-central1/datasets/D/fhirStores/S

Only for the sandbox store that LAB.md's Lab 8 creates (enable_update_create = true, so the fictional
ids such as pt-1001 are kept). Never point it at a store that holds real patients. Needs
`pip install google-auth requests` and `gcloud auth application-default login`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def entry(resource: dict) -> dict:
    """One PUT in the transaction: create the resource with our id, or replace it if it exists."""
    return {"resource": resource, "request": {"method": "PUT", "url": f"{resource['resourceType']}/{resource['id']}"}}


def concept(text: str) -> dict:
    return {"text": text}


def build_bundle(data: dict) -> dict:
    entries = []
    for p in data["patients"]:
        patient = {k: p[k] for k in ("resourceType", "id", "identifier", "name", "gender", "birthDate", "telecom")}
        entries.append(entry(patient))
        ref = {"reference": f"Patient/{p['id']}"}
        for i, text in enumerate(p.get("conditions", []), 1):
            entries.append(entry({"resourceType": "Condition", "id": f"{p['id']}-cond-{i}", "subject": ref,
                                  "code": concept(text),
                                  "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]}}))
        for i, text in enumerate(p.get("allergies", []), 1):
            entries.append(entry({"resourceType": "AllergyIntolerance", "id": f"{p['id']}-allergy-{i}", "patient": ref,
                                  "code": concept(text)}))
    for service in sorted({s["service"] for s in data["slots"]}):
        entries.append(entry({"resourceType": "Schedule", "id": f"schedule-{service.lower()}",
                              "active": True, "serviceType": [concept(service)],
                              "actor": [{"display": f"{service} clinic (fictional)"}]}))
    for s in data["slots"]:
        start = s["start"]
        hour, rest = int(start[11:13]), start[13:]
        end = f"{start[:11]}{hour + 1:02d}{rest}"  # one-hour slots
        entries.append(entry({"resourceType": "Slot", "id": s["id"], "status": "free",
                              "schedule": {"reference": f"Schedule/schedule-{s['service'].lower()}"},
                              "serviceType": [concept(s["service"])], "start": start, "end": end}))
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fhir-store", help="full FHIR store name of your sandbox store")
    parser.add_argument("--dry-run", action="store_true", help="print the transaction bundle and stop")
    args = parser.parse_args()
    data = json.loads((HERE / "data" / "synthetic_fhir.json").read_text(encoding="utf-8"))
    bundle = build_bundle(data)
    if args.dry_run or not args.fhir_store:
        print(json.dumps(bundle, indent=2))
        print(f"\n{len(bundle['entry'])} resources. Pass --fhir-store to load them.")
        return
    import google.auth  # noqa: PLC0415
    from google.auth.transport.requests import AuthorizedSession  # noqa: PLC0415

    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    response = AuthorizedSession(credentials).post(
        f"https://healthcare.googleapis.com/v1/{args.fhir_store}/fhir", json=bundle, timeout=60,
        headers={"Content-Type": "application/fhir+json"})
    response.raise_for_status()
    statuses = [e["response"]["status"] for e in response.json().get("entry", [])]
    print(f"Loaded {len(statuses)} fictional resources: {sorted(set(statuses))}")


if __name__ == "__main__":
    main()
