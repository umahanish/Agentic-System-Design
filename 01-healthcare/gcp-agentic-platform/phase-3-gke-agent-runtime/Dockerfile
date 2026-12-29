# One image for both workloads: the orchestrator (--serve or --worker) and the MCP FHIR server (--serve).
# Cloud Build (Phase 4) builds it, signs it for Binary Authorization and deploys it by digest.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# requirements.lock pins every package, dependencies included, to exact versions and wheel hashes.
COPY requirements.lock .
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.lock

COPY agent_orchestrator.py mcp_fhir_server.py ./
COPY data/synthetic_fhir.json data/

# A fixed non-root user; k8s-agents.yaml also sets runAsNonRoot and a read-only root filesystem.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001

EXPOSE 8080
ENTRYPOINT ["python", "-I"]
CMD ["agent_orchestrator.py", "--serve"]
