# SecureLife Insurance agent demo: one container per domain.
# Build:  docker build -t insurance-agent-demo .
# Run:    docker run --rm -p 3000:3000 -e JWT_SECRET=$(openssl rand -hex 32) insurance-agent-demo
#         add -e ANTHROPIC_API_KEY=... to call Claude instead of the mock LLM.
FROM node:22-slim

ENV NODE_ENV=production
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY server ./server
COPY public ./public

USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:3000/healthz').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"

CMD ["node", "server/index.js"]
