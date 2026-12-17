#!/bin/sh
# LanguageTool (if its jars are in the image) in the background, then the jobs worker.
if [ -n "$(ls /opt/languagetool 2>/dev/null)" ]; then
  /opt/java/bin/java -Xms256m -Xmx"${LANGUAGETOOL_MEMORY:-2g}" -cp "/opt/languagetool/*" \
    org.languagetool.server.HTTPServer --port 8010 --public >/tmp/languagetool.log 2>&1 &
fi
exec python -m app.style
