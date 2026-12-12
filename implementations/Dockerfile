# Container image for any of the five starter agents. Build from the implementations/ folder:
#   docker build -t agent-starter:local .
#   docker run --rm -p 8080:8080 -e AGENT_DOMAIN=banking -e AGENT_MOCK=true agent-starter:local
# Pick the domain at run time with AGENT_DOMAIN, so one image serves all five deployments.

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# A fixed, unprivileged user. Kubernetes runs it with runAsNonRoot and a read-only root filesystem.
RUN groupadd --system --gid 10001 agent && useradd --system --uid 10001 --gid agent --no-create-home agent

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-compile -r requirements.txt

COPY agentcore/ agentcore/
COPY domains/ domains/
COPY run.py server.py ./

USER 10001:10001
EXPOSE 8080

# Listen on all interfaces inside the container, log the audit trail to stdout.
ENV HOST=0.0.0.0 \
    PORT=8080 \
    AGENT_AUDIT_PATH=- \
    AGENT_DOMAIN=banking

# Used by docker and docker compose. Kubernetes uses its own probes (see deploy/k8s).
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"

CMD ["python", "server.py"]
