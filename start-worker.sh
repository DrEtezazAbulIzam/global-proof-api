#!/bin/sh
# The jobs worker (LanguageTool runs in the API container, see start-api.sh).
exec python -m app.style
