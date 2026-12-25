#!/bin/sh
# The checker (levels 1-2 whenever the device is online) on 127.0.0.1:8090, and the loop that runs its jobs one at
# a time. Started by start-api.sh inside the API container; the paths can be changed for a local run.
CHECKER_DIR="${CHECKER_DIR:-/opt/checker}"
MODEL_DIR="${MODEL_DIR:-/opt/models/global-proof-models-v1/gector-roberta-base-5k}"
if command -v node >/dev/null 2>&1 && [ -f "$CHECKER_DIR/server.mjs" ]; then
  ( cd "$CHECKER_DIR" && MODEL_DIR="$MODEL_DIR" DICT_DIR="$CHECKER_DIR/dict" PORT=8090 CHECK_THREADS="${CHECK_THREADS:-2}" \
    node server.mjs >"${CHECKER_LOG:-/tmp/checker.log}" 2>&1 & )
  ${PYTHON:-python} -m app.checks >"${CHECK_WORKER_LOG:-/tmp/check-worker.log}" 2>&1 &
fi
