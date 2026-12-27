# The model's image (labs 3 and 5): Ollama with your coding-helper model built in, so the
# cluster never downloads a model at start-up and every copy runs exactly the same model.
# Build it:  docker build -t coding-helper-model:local .      (downloads the base model, about 1 GB)
FROM ollama/ollama:0.13.5

ENV OLLAMA_MODELS=/models \
    OLLAMA_HOST=0.0.0.0:11434 \
    OLLAMA_NOPRUNE=1 \
    HOME=/tmp

COPY Modelfile /build/Modelfile

# Start Ollama for the build only, pull the base model named on the FROM line, build our model.
RUN ollama serve >/tmp/ollama-build.log 2>&1 & \
    for i in $(seq 1 30); do ollama list >/dev/null 2>&1 && break; sleep 1; done; \
    base="$(awk 'toupper($1)=="FROM" {print $2; exit}' /build/Modelfile)" && \
    ollama pull "$base" && \
    ollama create coding-helper -f /build/Modelfile && \
    ollama list && \
    chmod -R a+rX /models && rm -rf /tmp/.ollama /tmp/ollama-build.log

# Run as a normal user: the model files are readable by everyone, and Ollama writes only under /tmp.
USER 1000:1000
EXPOSE 11434
HEALTHCHECK --interval=10s --timeout=5s --retries=10 CMD ["ollama", "list"]
