# Image for the ecommerce agent only. Build from the implementations/ folder:
#   docker build -f domains/ecommerce/Dockerfile -t agent-ecommerce:local .
#   docker run --rm -p 8080:8080 -e AGENT_MOCK=true agent-ecommerce:local
#
# The shared ../../Dockerfile builds one image for all five domains (pick one with AGENT_DOMAIN).
# This one holds only the shared core and the ecommerce domain, so:
#   - the image cannot be started as another domain by mistake,
#   - a change to another domain does not force a new ecommerce release,
#   - a security scan or audit of this image covers only ecommerce code.
# No payment card data ever reaches this container (PCI DSS scope stays with the payment provider).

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
COPY domains/ecommerce/__init__.py domains/ecommerce/domain.py domains/ecommerce/
COPY run.py server.py ./

USER 10001:10001
EXPOSE 8080

LABEL org.opencontainers.image.title="agent-ecommerce" \
      org.opencontainers.image.description="Starter ecommerce agent from Agentic-System-Design" \
      org.opencontainers.image.source="https://github.com/umahanish/Agentic-System-Design"

# The domain is fixed in this image. The limits are ecommerce defaults; Kubernetes and Compose can still override them.
# Shoppers browse fast; most turns are cached or go to the small model.
ENV HOST=0.0.0.0 \
    PORT=8080 \
    AGENT_AUDIT_PATH=- \
    AGENT_DOMAIN=ecommerce \
    AGENT_EFFORT=low \
    RATE_LIMIT_PER_MINUTE=30 \
    RATE_LIMIT_BURST=15 \
    DAILY_TOKEN_BUDGET=80000 \
    MAX_INFLIGHT=50

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"

CMD ["python", "server.py"]
