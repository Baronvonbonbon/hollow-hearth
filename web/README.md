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

`web/` is a self-contained static site — no build step runs on Cloudflare, no
functions, no Workers. The repo-root `wrangler.toml` already points Pages at
`web/`, and `web/_headers` keeps the engine bundle from going stale.

### 1. Authenticate (one time)
```bash
npx wrangler login              # opens a browser for Cloudflare OAuth
# — or, non-interactive, export a scoped token instead of logging in:
#   export CLOUDFLARE_API_TOKEN=…   (Pages:Edit) and CLOUDFLARE_ACCOUNT_ID=…
```

### 2. Deploy (direct upload — works even though the repo is private)
```bash
web/build.sh                    # refresh game.zip if the engine changed
npx wrangler pages deploy       # reads wrangler.toml → publishes web/
```
First run creates the `hollow-hearth` project and prints a `…pages.dev` URL.
Re-run the same command to ship updates.

> Direct upload doesn't need Cloudflare to see the private GitHub repo. If you'd
> rather have **git-connected auto-deploys**, connect the repo in the dashboard
> (Workers & Pages → Create → Pages → Connect to Git), set **output dir** `web`
> and an empty build command (or `bash web/build.sh`), and grant Cloudflare
> access to the private repo.

### 3. Point a subdomain at it
Since your apex domain is already on Cloudflare, attach the subdomain to the
Pages project and the DNS record is created for you:

- Dashboard: **Workers & Pages → hollow-hearth → Custom domains → Set up a
  custom domain →** enter e.g. `hollow.yourdomain.com`.

Cloudflare adds the `CNAME hollow → hollow-hearth.pages.dev` (proxied) itself and
provisions the certificate. Within a minute or two the game is live on your
subdomain — HTTPS, on Cloudflare's edge, at no running cost (the Python executes
in each visitor's browser).

### Note on Pyodide hosting
`index.html` loads Pyodide from the jsDelivr CDN. If you'd rather self-host it
(no third-party CDN, tighter CSP), download a Pyodide release into
`web/pyodide/` and change `PYODIDE_URL` in `app.js` to `./pyodide/`.
