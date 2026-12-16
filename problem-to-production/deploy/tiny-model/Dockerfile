# Pattern 2 of 2: bake the weights into the image, so what you scanned, signed and tested is exactly
# what runs. Pattern 1 (mount the weights from a volume) is in ../compose/compose.yaml.
#
#   python3 make_tiny_model.py
#   docker build -t brightly/tiny-bank-model:0.1.0 .
#   docker run --rm -p 8001:8000 --shm-size 1g brightly/tiny-bank-model:0.1.0
FROM vllm/vllm-openai-cpu:v0.35.0

# Run as a user with no privileges. The weights stay owned by root and read-only to the server.
RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin vllm
COPY out/ /models/bank/
ENV VLLM_CPU_KVCACHE_SPACE=1 HOME=/home/vllm
USER 10001
LABEL org.opencontainers.image.title="tiny-bank-model" \
      org.opencontainers.image.description="Random-weight teaching model served by vLLM on CPU" \
      org.opencontainers.image.version="0.1.0"
CMD ["/models/bank", "--served-model-name", "bank-selfhosted", "--max-model-len", "1024", "--dtype", "float32"]
