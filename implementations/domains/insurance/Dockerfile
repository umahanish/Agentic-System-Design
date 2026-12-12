# Image for the insurance agent only. Build from the implementations/ folder:
#   docker build -f domains/insurance/Dockerfile -t agent-insurance:local .
#   docker run --rm -p 8080:8080 -e AGENT_MOCK=true agent-insurance:local
#
# The shared ../../Dockerfile builds one image for all five domains (pick one with AGENT_DOMAIN).
# This one holds only the shared core and the insurance domain, so:
#   - the image cannot be started as another domain by mistake,
#   - a change to another domain does not force a new insurance release,
#   - a security scan or audit of this image covers only insurance code.
# Coverage and payment decisions stay with licensed adjusters; the approve_payment tool is L4 and never runs.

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
COPY domains/insurance/__init__.py domains/insurance/domain.py domains/insurance/
COPY run.py server.py ./

USER 10001:10001
EXPOSE 8080

LABEL org.opencontainers.image.title="agent-insurance" \
      org.opencontainers.image.description="Starter insurance agent from Agentic-System-Design" \
      org.opencontainers.image.source="https://github.com/umahanish/Agentic-System-Design"

# The domain is fixed in this image. The limits are insurance defaults; Kubernetes and Compose can still override them.
# First-notice-of-loss chats are long, so fewer requests but a larger token budget.
ENV HOST=0.0.0.0 \
    PORT=8080 \
    AGENT_AUDIT_PATH=- \
    AGENT_DOMAIN=insurance \
    AGENT_EFFORT=medium \
    RATE_LIMIT_PER_MINUTE=15 \
    RATE_LIMIT_BURST=5 \
    DAILY_TOKEN_BUDGET=200000 \
    MAX_INFLIGHT=50

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"

CMD ["python", "server.py"]
