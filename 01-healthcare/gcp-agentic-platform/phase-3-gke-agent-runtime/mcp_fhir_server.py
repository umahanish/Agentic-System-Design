#!/usr/bin/env python3
"""C. MCP Tool Server: FHIR lookup, appointment scheduling and clinical RAG (Phase 3, step 3).

The diagram's "MCP Tool Servers (Model Context Protocol)" box: three tools the agent orchestrator may
call. The server runs in its own namespace (`mcp-tools`) with its own Google service account, so it is
the only workload that can read the FHIR store. The orchestrator never talks to the FHIR store itself.

Two backends, same tools:
  * SyntheticBackend   offline, reads data/synthetic_fhir.json (fictional patients). Used by the labs
                       and the clinical safety tests. Needs nothing installed.
  * HealthcareApiBackend  the Cloud Healthcare API FHIR R4 store from Phase 2. Needs
                       `pip install google-auth requests` and Workload Identity on GKE.

Run it:
    python mcp_fhir_server.py --demo                 offline: calls each tool once and prints the result
    python mcp_fhir_server.py --serve                MCP over streamable HTTP (needs `pip install fastmcp`)

Every tool:
  * checks the caller's SMART on FHIR scopes (the token Apigee validated in Phase 4) before it reads,
  * returns the minimum necessary fields, never the full Patient resource,
  * writes one audit event (who, which tool, which patient, outcome) and never the clinical content.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "data" / "synthetic_fhir.json"

audit_log = logging.getLogger("mcp_fhir.audit")

# Which SMART on FHIR scope each tool needs. The token's scopes come from Apigee (Phase 4, step 1).
REQUIRED_SCOPES = {
    "fhir_patient_lookup": {"patient/Patient.read", "user/Patient.read"},
    "find_appointment_slots": {"user/Slot.read", "patient/Slot.read"},
    "book_appointment": {"user/Appointment.write", "patient/Appointment.write"},
    "clinical_rag_search": {"user/DocumentReference.read", "patient/DocumentReference.read"},
}

PATIENT_ID = re.compile(r"^pt-\d{4,10}$")
SLOT_ID = re.compile(r"^slot-\d{1,10}$")


class ToolError(Exception):
    """A refusal the orchestrator can show the model: no stack trace, no data."""


@dataclass(frozen=True)
class Caller:
    """Who is asking, as Apigee and the orchestrator passed it on. Never trust the model for this."""

    subject: str
    scopes: frozenset[str]
    patient_context: str | None = None  # a patient-facing token may only see this one patient


def require_scope(caller: Caller, tool: str) -> None:
    if not REQUIRED_SCOPES[tool] & caller.scopes:
        raise ToolError(f"{tool}: the caller's token does not carry a scope for this tool")


def require_patient(caller: Caller, patient_id: str) -> None:
    if not PATIENT_ID.match(patient_id):
        raise ToolError("patient id has the wrong format")
    if caller.patient_context and caller.patient_context != patient_id:
        raise ToolError("a patient token can only read its own record")


def audit(caller: Caller, tool: str, patient_id: str | None, outcome: str) -> None:
    # The subject is hashed so the audit stream itself carries no direct identifier. The full audit
    # trail with identities is Cloud Audit Logs for the FHIR store (Phase 5, step 2).
    who = hashlib.sha256(caller.subject.encode()).hexdigest()[:16]
    audit_log.info(json.dumps({"tool": tool, "caller": who, "patient": patient_id, "outcome": outcome}))


class Backend(Protocol):
    def patient(self, patient_id: str) -> dict[str, Any] | None: ...
    def slots(self, service: str) -> list[dict[str, Any]]: ...
    def book(self, patient_id: str, slot_id: str, idempotency_key: str) -> dict[str, Any]: ...
    def knowledge(self) -> list[dict[str, Any]]: ...


@dataclass
class SyntheticBackend:
    """Offline backend over fictional data, for labs and tests."""

    path: Path = DATA_FILE
    _data: dict[str, Any] = field(init=False)
    _bookings: dict[str, dict[str, Any]] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self._data = json.loads(self.path.read_text(encoding="utf-8"))

    def patient(self, patient_id: str) -> dict[str, Any] | None:
        return next((p for p in self._data["patients"] if p["id"] == patient_id), None)

    def slots(self, service: str) -> list[dict[str, Any]]:
        return [s for s in self._data["slots"]
                if s["service"].lower() == service.lower() and s["status"] == "free"]

    def book(self, patient_id: str, slot_id: str, idempotency_key: str) -> dict[str, Any]:
        if idempotency_key in self._bookings:  # a retried call books once
            return self._bookings[idempotency_key]
        slot = next((s for s in self._data["slots"] if s["id"] == slot_id), None)
        if slot is None or slot["status"] != "free":
            raise ToolError("that slot is no longer free")
        slot["status"] = "booked"
        booking = {"appointment_id": f"appt-{len(self._bookings) + 1:04d}", "slot_id": slot_id,
                   "patient_id": patient_id, "start": slot["start"], "service": slot["service"],
                   "status": "booked"}
        self._bookings[idempotency_key] = booking
        return booking

    def knowledge(self) -> list[dict[str, Any]]:
        return self._data["knowledge_base"]


class HealthcareApiBackend:
    """The Phase 2 FHIR R4 store through the Cloud Healthcare API REST interface.

    FHIR_STORE is the full resource name, for example
    projects/PROJECT/locations/me-central1/datasets/clinical/fhirStores/fhir-r4
    Load the fictional patients into a sandbox store with load_synthetic_fhir.py (LAB.md, Lab 8).
    """

    API = "https://healthcare.googleapis.com/v1"

    def __init__(self, fhir_store: str, session: Any = None) -> None:
        if session is None:
            import google.auth  # noqa: PLC0415
            from google.auth.transport.requests import AuthorizedSession  # noqa: PLC0415

            credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
            session = AuthorizedSession(credentials)  # Workload Identity on GKE: no key file anywhere
        self._session = session
        self._base = f"{self.API}/{fhir_store}/fhir"

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        response = self._session.get(f"{self._base}/{path}", params=params, timeout=10)
        if response.status_code == 404:
            return {}
        response.raise_for_status()
        return response.json()

    def _search(self, kind: str, params: dict[str, str]) -> list[dict[str, Any]]:
        return [entry["resource"] for entry in self._get(kind, params).get("entry", [])]

    @staticmethod
    def _text(concept: dict[str, Any]) -> str:
        return concept.get("text") or next((c.get("display", "") for c in concept.get("coding", [])), "")

    def patient(self, patient_id: str) -> dict[str, Any] | None:
        record = self._get(f"Patient/{patient_id}")
        if not record:
            return None
        # In FHIR, conditions and allergies are resources of their own that point at the patient.
        ref = {"patient": f"Patient/{patient_id}", "_count": "50"}
        record["conditions"] = [self._text(c.get("code", {})) for c in self._search("Condition", ref)]
        record["allergies"] = [self._text(a.get("code", {})) for a in self._search("AllergyIntolerance", ref)]
        return record

    def slots(self, service: str) -> list[dict[str, Any]]:
        found = []
        for slot in self._search("Slot", {"status": "free", "_count": "50"}):
            names = [self._text(t) for t in slot.get("serviceType", [])]
            if any(n.lower() == service.lower() for n in names):
                found.append({"id": slot["id"], "start": slot["start"], "service": service, "status": "free"})
        return found

    def book(self, patient_id: str, slot_id: str, idempotency_key: str) -> dict[str, Any]:
        appointment = {
            "resourceType": "Appointment",
            "status": "booked",
            "slot": [{"reference": f"Slot/{slot_id}"}],
            "participant": [{"actor": {"reference": f"Patient/{patient_id}"}, "status": "accepted"}],
            "identifier": [{"system": "urn:example:idempotency-key", "value": idempotency_key}],
        }
        # Conditional create: if an Appointment with this idempotency key exists, FHIR returns it.
        response = self._session.post(
            f"{self._base}/Appointment", json=appointment, timeout=10,
            headers={"Content-Type": "application/fhir+json",
                     "If-None-Exist": f"identifier=urn:example:idempotency-key|{idempotency_key}"})
        response.raise_for_status()
        created = response.json()
        return {"appointment_id": created.get("id"), "slot_id": slot_id, "patient_id": patient_id,
                "status": created.get("status")}

    def knowledge(self) -> list[dict[str, Any]]:
        # On the cluster the clinical RAG tool queries Vector Search in Gemini; offline it uses the leaflets.
        return SyntheticBackend().knowledge()


# --------------------------------------------------------------------------------------------------
# The three tools. Each takes plain arguments (what the model may choose) and a Caller (what the
# platform knows). The model never chooses the Caller.
# --------------------------------------------------------------------------------------------------

class FhirTools:
    def __init__(self, backend: Backend) -> None:
        self.backend = backend

    def fhir_patient_lookup(self, caller: Caller, patient_id: str) -> dict[str, Any]:
        """Return the minimum a care-navigation agent needs: name, age band, conditions, allergies."""
        require_scope(caller, "fhir_patient_lookup")
        require_patient(caller, patient_id)
        record = self.backend.patient(patient_id)
        if record is None:
            audit(caller, "fhir_patient_lookup", patient_id, "not_found")
            raise ToolError("no patient with that id")
        name = record["name"][0]
        result = {
            "patient_id": record["id"],
            "name": f"{' '.join(name.get('given', []))} {name.get('family', '')}".strip(),
            "birth_year": record.get("birthDate", "")[:4],
            "conditions": record.get("conditions", []),
            "allergies": record.get("allergies", []),
        }
        audit(caller, "fhir_patient_lookup", patient_id, "ok")
        return result

    def find_appointment_slots(self, caller: Caller, service: str) -> list[dict[str, Any]]:
        require_scope(caller, "find_appointment_slots")
        if not re.fullmatch(r"[A-Za-z ]{2,40}", service):
            raise ToolError("service name has the wrong format")
        slots = [{"slot_id": s["id"], "start": s["start"], "service": s["service"]}
                 for s in self.backend.slots(service)]
        audit(caller, "find_appointment_slots", None, f"{len(slots)} slots")
        return slots

    def book_appointment(self, caller: Caller, patient_id: str, slot_id: str,
                         idempotency_key: str) -> dict[str, Any]:
        """A write. The orchestrator only calls it after the person confirmed the slot."""
        require_scope(caller, "book_appointment")
        require_patient(caller, patient_id)
        if not SLOT_ID.match(slot_id):
            raise ToolError("slot id has the wrong format")
        if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", idempotency_key):
            raise ToolError("idempotency key has the wrong format")
        booking = self.backend.book(patient_id, slot_id, idempotency_key)
        audit(caller, "book_appointment", patient_id, "booked")
        return booking

    def clinical_rag_search(self, caller: Caller, query: str, top_k: int = 2) -> list[dict[str, Any]]:
        """Approved patient-education text only. Offline: keyword overlap; on GCP: Vector Search."""
        require_scope(caller, "clinical_rag_search")
        words = set(re.findall(r"[a-z]{3,}", query.lower()))
        scored = []
        for doc in self.backend.knowledge():
            overlap = len(words & set(re.findall(r"[a-z]{3,}", (doc["title"] + " " + doc["text"]).lower())))
            if overlap >= 2:  # one shared word is noise ("call", "test")
                scored.append((overlap, doc))
        scored.sort(key=lambda pair: -pair[0])
        results = [{"source_id": d["id"], "title": d["title"], "text": d["text"]}
                   for _, d in scored[: max(1, min(top_k, 5))]]
        audit(caller, "clinical_rag_search", None, f"{len(results)} passages")
        return results

    def call(self, caller: Caller, name: str, arguments: dict[str, Any]) -> Any:
        """One entry point with an allow-list, used by the orchestrator's tool loop."""
        allowed = {"fhir_patient_lookup", "find_appointment_slots", "book_appointment", "clinical_rag_search"}
        if name not in allowed:
            raise ToolError(f"unknown tool {name!r}")
        return getattr(self, name)(caller, **arguments)


def backend_from_env() -> Backend:
    store = os.environ.get("FHIR_STORE")
    return HealthcareApiBackend(store) if store else SyntheticBackend()


def build_server(tools: FhirTools):
    """The MCP server. FastMCP is imported here, so the labs and tests run without it."""
    from fastmcp import FastMCP  # noqa: PLC0415
    from fastmcp.server.dependencies import get_http_headers  # noqa: PLC0415

    mcp = FastMCP("fhir-tools")

    def caller_from_headers() -> Caller:
        # The orchestrator forwards what Apigee verified. Inside the cluster only the orchestrator can
        # reach this server (NetworkPolicy in k8s-agents.yaml); mTLS comes from Cloud Service Mesh.
        headers = get_http_headers()
        return Caller(subject=headers.get("x-verified-subject", ""),
                      scopes=frozenset(headers.get("x-verified-scopes", "").split()),
                      patient_context=headers.get("x-patient-context") or None)

    @mcp.tool
    def fhir_patient_lookup(patient_id: str) -> dict[str, Any]:
        """Look up one patient's name, birth year, conditions and allergies by patient id."""
        return tools.fhir_patient_lookup(caller_from_headers(), patient_id)

    @mcp.tool
    def find_appointment_slots(service: str) -> list[dict[str, Any]]:
        """List free appointment slots for a clinic service, such as Endocrinology."""
        return tools.find_appointment_slots(caller_from_headers(), service)

    @mcp.tool
    def book_appointment(patient_id: str, slot_id: str, idempotency_key: str) -> dict[str, Any]:
        """Book a free slot for a patient. Call only after the person confirmed the slot."""
        return tools.book_appointment(caller_from_headers(), patient_id, slot_id, idempotency_key)

    @mcp.tool
    def clinical_rag_search(query: str, top_k: int = 2) -> list[dict[str, Any]]:
        """Search approved patient-education leaflets. Never use it to diagnose."""
        return tools.clinical_rag_search(caller_from_headers(), query, top_k)

    return mcp


def demo() -> None:
    tools = FhirTools(backend_from_env())  # FHIR_STORE set: your sandbox store (Lab 8); unset: offline
    clinician = Caller("clinician-demo", frozenset({"user/Patient.read", "user/Slot.read",
                                                    "user/Appointment.write", "user/DocumentReference.read"}))
    print("fhir_patient_lookup:", json.dumps(tools.fhir_patient_lookup(clinician, "pt-1001"), indent=2))
    print("find_appointment_slots:", tools.find_appointment_slots(clinician, "Endocrinology"))
    print("book_appointment:", tools.book_appointment(clinician, "pt-1001", "slot-201", "demo-key-0001"))
    print("clinical_rag_search:", tools.clinical_rag_search(clinician, "fasting glucose test"))
    patient = Caller("patient-demo", frozenset({"patient/Patient.read"}), patient_context="pt-1001")
    try:
        tools.fhir_patient_lookup(patient, "pt-1002")
    except ToolError as err:
        print("patient token reading another patient is refused:", err)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--demo", action="store_true", help="call each tool once, offline")
    parser.add_argument("--serve", action="store_true", help="serve MCP over streamable HTTP")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.serve:
        # HOST is 127.0.0.1 on a laptop; k8s-agents.yaml sets it to the pod's IP, and the
        # NetworkPolicy there decides who can reach the port.
        host = os.environ.get("HOST", "127.0.0.1")
        port = int(os.environ.get("PORT", "8080"))
        build_server(FhirTools(backend_from_env())).run(transport="http", host=host, port=port)
    else:
        demo()


if __name__ == "__main__":
    main()
