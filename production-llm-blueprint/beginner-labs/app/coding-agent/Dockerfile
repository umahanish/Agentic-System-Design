# The agent's image (lab 3). Build it:  docker build -t coding-agent:local .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
# Install the packages first: Docker reuses this layer until the lock file changes.
# requirements.lock pins every package and its hash, so a changed or tampered package fails the build.
COPY requirements.lock .
RUN pip install --only-binary :all: --no-deps --require-hashes -r requirements.lock

COPY agent.py memory.py instructions.md ./
COPY skills/ skills/
COPY sandbox/ sandbox/
COPY middleware/ middleware/
COPY tools/ tools/
COPY channels/ channels/
COPY schedules/ schedules/

# Run as a normal user, never as root. The sandbox folder is the only place the agent writes.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin agent \
    && chown -R 10001 /app/sandbox/workspace
USER 10001

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080/health', timeout=2)"]
CMD ["python", "-m", "channels.web"]
