# Hollow Hearth — web client

The whole game runs **in the browser**. There is no server and no backend: the
real Python engine (`engine/` + `clients/`) is loaded into
[Pyodide](https://pyodide.org) (CPython compiled to WebAssembly) and driven
through the same `execute()` the terminal REPL uses. Everything the panels show
comes from `clients/web_state.py`, which serializes the live sim to JSON.

It works cleanly because the engine is **pure Python stdlib** — no third-party
or C-extension dependencies — which is the ideal case for Pyodide.

## Files

```
web/
  index.html   panel layout (map · console · here · condition · holdings · signs)
  style.css    the Dwarf-Fortress terminal skin
  app.js       boots Pyodide, unpacks game.zip, drives execute(), paints panels
  build.sh     bundles engine/ + clients/ -> game.zip
  game.zip     the Python source Pyodide loads (generated; commit it so deploys
               work with no build step — rerun build.sh after engine changes)
```

## Run locally

Any static file server works — you just need HTTP (Pyodide can't `fetch`
`game.zip` over `file://`):

```bash
web/build.sh                 # (re)bundle the engine after any engine/ change
cd web
python3 -m http.server 8000
# open http://localhost:8000
```

First load pulls Pyodide (~6–10 MB) from the jsDelivr CDN and takes a few
seconds; it's cached afterwards.

## Deploy to Cloudflare Pages

`web/` is a self-contained static site — point Cloudflare Pages at it.

**With Wrangler (direct upload):**
```bash
web/build.sh
npx wrangler pages deploy web --project-name hollow-hearth
```

**Or connect the GitHub repo in the Cloudflare dashboard:**
- Build command: `bash web/build.sh`  (needs `zip` + `python3`, both in the
  default build image) — or leave empty and rely on the committed `game.zip`
- Build output directory: `web`

That's it — no environment variables, no functions, no Workers. The Python runs
in each visitor's browser, so it scales for free and stays perfectly
deterministic per seed.

### Note on Pyodide hosting
`index.html` loads Pyodide from the jsDelivr CDN. If you'd rather self-host it
(no third-party CDN, tighter CSP), download a Pyodide release into
`web/pyodide/` and change `PYODIDE_URL` in `app.js` to `./pyodide/`.
