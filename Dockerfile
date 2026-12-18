# Global-Proof API: docker compose up -d --build  ->  127.0.0.1:8000

# Java for LanguageTool (its jars are in languagetool/lib, see languagetool/README.md)
FROM eclipse-temurin:21-jre AS jre

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# Java and LanguageTool, started with the API (start-api.sh)
COPY --from=jre /opt/java/openjdk /opt/java
COPY languagetool/lib /opt/languagetool
# GROBID, built once into this repository (grobid/, see .github/workflows/grobid-bundle.yml): nothing is downloaded here
COPY grobid/parts /tmp/grobid-parts
RUN cat /tmp/grobid-parts/grobid.tar.gz.* | tar -xzf - -C /opt && rm -rf /tmp/grobid-parts
COPY start-worker.sh start-api.sh /srv/
RUN useradd --system --uid 10001 globalproof && mkdir -p /releases /library && chown globalproof /releases /library && chown -R globalproof /opt/grobid
USER globalproof
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
# the API, with LanguageTool beside it on 127.0.0.1:8010
CMD ["sh", "/srv/start-api.sh"]
