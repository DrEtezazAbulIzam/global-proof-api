# Global-Proof API: docker compose up -d --build  ->  127.0.0.1:8000

# Java for LanguageTool (its jars are in languagetool/lib, see languagetool/README.md)
FROM eclipse-temurin:21-jre AS jre

# The check itself (levels 1-2) whenever the device is online: the same engines as the app, run by Node beside the
# API (checker/README.md). Its packages and the model (checker/models, checked against SHA256SUMS) are prepared here.
FROM node:22-slim AS checker
WORKDIR /opt/checker
COPY checker/package.json ./
RUN npm install --omit=dev --ignore-scripts --no-audit --no-fund
COPY checker/models /tmp/models
RUN mkdir -p /opt/models && cat /tmp/models/global-proof-models-v1.tar.gz.* | tar -xzf - -C /opt/models \
    && cd /opt/models/global-proof-models-v1 && sha256sum -c SHA256SUMS && rm -rf /tmp/models
COPY checker/server.mjs ./
COPY checker/dict ./dict

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
# Word files (.docx, .doc) to PDF (app/convert.py): LibreOffice Writer without its GUI, and fonts metrically
# compatible with Word's (Carlito = Calibri, Caladea = Cambria, Liberation = Times New Roman/Arial/Courier New),
# DejaVu and Amiri (Arabic), so pages break where they break in Word
RUN apt-get update && apt-get install -y --no-install-recommends \
      libreoffice-writer-nogui fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea \
      fonts-dejavu-core fonts-hosny-amiri \
    && rm -rf /var/lib/apt/lists/* /usr/share/doc/* /usr/share/man/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# Java and LanguageTool, started with the API (start-api.sh)
COPY --from=jre /opt/java/openjdk /opt/java
COPY languagetool/lib /opt/languagetool
# GROBID, built once into this repository (grobid/, see .github/workflows/grobid-bundle.yml): nothing is downloaded here
COPY grobid/parts /tmp/grobid-parts
RUN cat /tmp/grobid-parts/grobid.tar.gz.* | tar -xzf - -C /opt && rm -rf /tmp/grobid-parts
# Node and the checker, started with the API (start-api.sh)
COPY --from=checker /usr/local/bin/node /usr/local/bin/node
COPY --from=checker /usr/lib/x86_64-linux-gnu/libstdc++.so.6* /opt/nodelib/
# Node needs libstdc++: the system's own when it has one (never replaced by an older copy), else Node's image's
RUN (ldconfig -p | grep -q "libstdc++.so.6 " || cp -a /opt/nodelib/* /usr/lib/x86_64-linux-gnu/) && rm -rf /opt/nodelib
COPY --from=checker /opt/checker /opt/checker
COPY --from=checker /opt/models /opt/models
COPY start-worker.sh start-api.sh start-checker.sh /srv/
RUN useradd --system --uid 10001 globalproof && mkdir -p /releases /library && chown globalproof /releases /library && chown -R globalproof /opt/grobid
USER globalproof
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
# the API, with LanguageTool (127.0.0.1:8010), GROBID (8070) and the checker (8090) beside it
CMD ["sh", "/srv/start-api.sh"]
