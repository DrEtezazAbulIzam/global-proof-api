#!/bin/sh
# LanguageTool (its jars are in the image) in the background on 127.0.0.1:8010, then the API.
if [ -n "$(ls /opt/languagetool 2>/dev/null)" ]; then
  /opt/java/bin/java -Xms256m -Xmx"${LANGUAGETOOL_MEMORY:-2g}" -cp "/opt/languagetool/*" \
    org.languagetool.server.HTTPServer --port 8010 >/tmp/languagetool.log 2>&1 &
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips "*" --workers 2
