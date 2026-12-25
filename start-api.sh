#!/bin/sh
# LanguageTool (its jars are in the image) in the background on 127.0.0.1:8010, then the API.
if [ -n "$(ls /opt/languagetool 2>/dev/null)" ]; then
  /opt/java/bin/java -Xms256m -Xmx"${LANGUAGETOOL_MEMORY:-2g}" -cp "/opt/languagetool/*" \
    org.languagetool.server.HTTPServer --port 8010 >/tmp/languagetool.log 2>&1 &
fi
# GROBID (the structure of a paper: prose, authors, affiliations, references) on 127.0.0.1:8070
if [ -x /opt/grobid/grobid-service/bin/grobid-service ]; then
  ( cd /opt/grobid && JAVA_HOME=/opt/java LD_LIBRARY_PATH=/opt/grobid/grobid-home/lib/lin-64:/opt/grobid/syslib \
    JAVA_OPTS="-Xmx${GROBID_MEMORY:-3g}" \
    GROBID_SERVICE_OPTS="--add-opens java.base/java.lang=ALL-UNNAMED --add-opens java.base/sun.nio.ch=ALL-UNNAMED --add-opens java.base/java.io=ALL-UNNAMED" \
    ./grobid-service/bin/grobid-service >/tmp/grobid.log 2>&1 & )
fi
# The checker (levels 1-2 whenever the device is online) and its jobs' loop
sh /srv/start-checker.sh
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips "*" --workers 2
