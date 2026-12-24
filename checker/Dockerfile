# The check itself (levels 1-2) on the server: the same engines as the app, on the document the app sends.
# server.mjs is built in global-proof-app (apps/checker, node build.mjs); the model is the same bundle the site
# serves to the apps (global-proof-web/models), kept here in parts and checked against its SHA256SUMS.
FROM node:22-slim
WORKDIR /srv
COPY package.json .
RUN npm install --omit=dev --ignore-scripts --no-audit --no-fund
COPY models /tmp/models
RUN cat /tmp/models/global-proof-models-v1.tar.gz.* | tar -xzf - -C /opt \
    && cd /opt/global-proof-models-v1 && sha256sum -c SHA256SUMS && rm -rf /tmp/models
COPY server.mjs .
COPY dict ./dict
ENV MODEL_DIR=/opt/global-proof-models-v1/gector-roberta-base-5k DICT_DIR=/srv/dict PORT=8090
USER node
EXPOSE 8090
HEALTHCHECK --interval=30s --timeout=5s CMD node -e "fetch('http://127.0.0.1:8090/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server.mjs"]
