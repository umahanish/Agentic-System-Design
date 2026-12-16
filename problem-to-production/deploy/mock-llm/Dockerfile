# The lab's mock model server as a container. Small, non-root, no packages beyond Python.
# Pin by digest in production (docker buildx imagetools inspect python:3.13-slim), not by tag alone.
FROM python:3.13-slim

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY server.py .
USER 10001

ENV MOCK_HOST=0.0.0.0 MOCK_PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python3 -c "import urllib.request,sys; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/health').status != 200)"
ENTRYPOINT ["python3", "server.py"]
