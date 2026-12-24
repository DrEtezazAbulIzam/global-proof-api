# checker — levels 1-2 on the server

The same engines as the app (Harper, GECToR, the rules, the dictionaries), run on the document the app sends
whenever it is online (`POST /check-jobs` in the API, processed by the `check-worker` container).

- `server.mjs`, `package.json`, `dict/`: built in global-proof-app with `cd apps/checker && node build.mjs`, then copied here.
- `models/`: the GECToR bundle served to the apps (global-proof-web `models/global-proof-models-v1.tar.gz`), in parts
  under 50 MB; the image joins them and checks them against `SHA256SUMS`.
- The model weights (gotutiyan/gector-roberta-base-5k) are for non-commercial use; see NOTICE.txt in the bundle.
