# The MCP tool server's image (lab 3). Build it:  docker build -t coding-agent-mcp:local .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
# requirements.lock pins every package and its hash, so a changed or tampered package fails the build.
COPY requirements.lock .
RUN pip install --only-binary :all: --no-deps --require-hashes -r requirements.lock
COPY server.py .
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin mcp
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)"]
CMD ["python", "server.py"]
