# Image for the healthcare agent only. Build from the implementations/ folder:
#   docker build -f domains/healthcare/Dockerfile -t agent-healthcare:local .
#   docker run --rm -p 8080:8080 -e AGENT_MOCK=true agent-healthcare:local
#
# The shared ../../Dockerfile builds one image for all five domains (pick one with AGENT_DOMAIN).
# This one holds only the shared core and the healthcare domain, so:
#   - the image cannot be started as another domain by mistake,
#   - a change to another domain does not force a new healthcare release,
#   - a security scan or audit of this image covers only healthcare code.
# PHI: run only in a HIPAA-eligible account with a BAA for every service that sees this container's traffic.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN groupadd --system --gid 10001 agent && useradd --system --uid 10001 --gid agent --no-create-home agent

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-compile -r requirements.txt

COPY agentcore/ agentcore/
COPY domains/__init__.py domains/
COPY domains/healthcare/__init__.py domains/healthcare/domain.py domains/healthcare/
COPY run.py server.py ./

USER 10001:10001
EXPOSE 8080

LABEL org.opencontainers.image.title="agent-healthcare" \
      org.opencontainers.image.description="Starter healthcare agent from Agentic-System-Design" \
      org.opencontainers.image.source="https://github.com/umahanish/Agentic-System-Design"

# The domain is fixed in this image. The limits are healthcare defaults; Kubernetes and Compose can still override them.
# Patients rarely need more than 10 requests a minute; long symptom chats get a larger token budget.
ENV HOST=0.0.0.0 \
    PORT=8080 \
    AGENT_AUDIT_PATH=- \
    AGENT_DOMAIN=healthcare \
    AGENT_EFFORT=medium \
    RATE_LIMIT_PER_MINUTE=10 \
    RATE_LIMIT_BURST=5 \
    DAILY_TOKEN_BUDGET=150000 \
    MAX_INFLIGHT=50

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"

CMD ["python", "server.py"]
