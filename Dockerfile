# Global-Proof API: docker compose up -d --build  ->  127.0.0.1:8000

# LanguageTool's jars (grammar rules, LGPL, unmodified). If they cannot be fetched, the image still builds and the
# rules check is simply unavailable (the app then keeps the device findings and the AI review).
FROM maven:3.9-eclipse-temurin-21 AS languagetool
WORKDIR /lt
COPY lt-pom.xml pom.xml
RUN mvn -q -B org.apache.maven.plugins:maven-dependency-plugin:3.6.1:copy-dependencies -DoutputDirectory=/lt/lib \
    || (echo "LanguageTool not fetched: rules check unavailable" && mkdir -p /lt/lib)

FROM eclipse-temurin:21-jre AS jre

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# Java and LanguageTool, started by the worker container (see docker-compose.yml)
COPY --from=jre /opt/java/openjdk /opt/java
COPY --from=languagetool /lt/lib /opt/languagetool
COPY start-worker.sh /srv/start-worker.sh
RUN useradd --system --uid 10001 globalproof && mkdir -p /releases && chown globalproof /releases
USER globalproof
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--workers", "2"]
