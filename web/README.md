# Hollow Hearth — web clients

The whole game runs **in the browser**. There is no server and no backend: the
real Python engine (`engine/` + `clients/`) is loaded into
[Pyodide](https://pyodide.org) (CPython compiled to WebAssembly) and driven
through the same `execute()` the terminal REPL uses. Everything the panels show
comes from `clients/web_state.py`, which serializes the live sim to JSON.

It works cleanly because the engine is **pure Python stdlib** — no third-party
or C-extension dependencies — which is the ideal case for Pyodide.

## Two clients, one engine

| URL | Client | Look |
|---|---|---|
| `/` | **isometric** (`index.html`, `app.js`, `town3d.js`, `style.css`) | a 3-D valley under a fixed isometric camera, point-and-click, Baldur's Gate-style panels |
| `/classic/` | the original text client | Dwarf-Fortress ASCII map, typed commands |

Both run the same engine through the same three calls (`new_game`, `do`,
`view`) and share saves (the same `localStorage` keys).
A new game is the played game, the same as the CLI's `--play --mystery`: a
case to uncover, and the three-act arc (a cosy start, then tension, then the
case). Set-length games are at least 5 days long. A new game opens at
07:00, with the town already up. Saves are the engine snapshot, packed
(`snapshot.pack`: each rumour stored once, rows rather than repeated keys),
then zlib-compressed and base64-encoded (`{"v": 3, "z": …}`), since a site
gets only about 5 MB of localStorage. Older v1 and v2 saves still load. The
autosave runs only at quiet moments: when time stops, about 1.5 s after your
last command, when the tab is hidden or closed, or once per in-game day while
time plays. That's because a late-game save costs a noticeable fraction of a
second. A failed autosave is announced rather than ignored.

### The isometric client

- **The town is built at runtime** from `view().scene`, a geometry block
  `web_state.py` emits: every place with its engine `(x, y)`, the lane
  network, and the villagers you can **see**. Fog of war is applied in Python
  with the same rule as the ASCII map, so the 3-D view never shows anything the
  text game hides. Each place is dressed from a CC0 model kit (`DRESS` in
  `town3d.js`; cottages pick a style by name hash), lanes are laid along the
  roads, and trees are scattered by a seeded RNG. So every seed is a different
  valley, and the same seed always looks the same.
- **Clicks become commands.** Click a building to `go` there, or click the one
  you're at for the place menu (work, search, wait, cook, plant, sell…). Click a
  face for the full person menu (talk, ask, court, console, follow, warn,
  accuse…). Click yourself for your own doings. The menu builders are shared
  verbatim with the classic client, so every verb is still reachable.
- **Animation is interpolation.** The engine is turn-based: a command advances
  the clock. The client tweens you and the folk between the before and after
  views, along the real lanes.
- **Letting time pass.** The ▶ button in the header (or **P**) runs the engine
  ten minutes at a time (`api_tick`, the same as `wait` with the same lift among
  company), at 1×, 2× or 4×. While it plays, walkers move in step with the
  ticks, so travel looks continuous. Time holds while a menu, page, dialogue or
  save box is open. It stops outright when something touches *you*: a personal
  notice (rent, a missed shift, collapse…), energy or hunger running low, your
  shift starting elsewhere, or the end. Town gossip and aspiration hints only
  scroll past in the log.
- **Interiors.** When you're inside a building (`scene.me.inside`, the engine's
  `can_admit` rule; loitering by a stranger's fence doesn't count), its shell
  lifts away. A furnished room is laid out where it stood, corner-on to the
  camera. The walls on your side drop to a stub and the far walls stand, and
  this swaps as you rotate. The folk inside take their places: diners and
  drinkers seated, workers at their post (behind the bar, at the altar or
  forge), and sleepers in bed. A hearth fire lights the room, brighter at
  night. People walk in and out through the door. There are room layouts for
  cottages, the Tavern, Church, shops, Smithy, Surgery, Schoolhouse, Mill and
  Watch House (`ROOMS` in `town3d.js`).
- **Panels:** the narration log and the action bar sit at the bottom. Your
  portrait card shows your needs. "Here & about" lists who is present and who
  is passing on the lanes. Person-verbs answer in a dialogue window. Long
  answers (casebook, board, aspirations, memoir, catalogue…) open in a
  parchment *book* window, which also has Character / Your life / Holdings /
  Chronicle tabs.
- **Controls:** P plays/pauses time, Q/E rotate 90°, WASD/arrows or drag to pan, wheel to zoom,
  Space finds you, Esc closes things, and `` ` `` opens a command line (with
  tab-completion and history) for typing any command directly.
- **Day and night** follow the game clock to the minute.
- **Lantern light.** Lanterns stand by each public door and halfway along the
  longer lanes. From dusk, their flames glow (a GlowLayer limited to the flames
  and hearth fires) and throw warm pools on the ground. The pools are additive
  discs rather than real lights, so a lit valley stays cheap. Lamplit cottages
  spill a dimmer pool at the door until bedtime, and you carry a little light
  of your own. A storm lights the lamps early.
- **Rain and snow** follow the engine's storms exactly (`clock.storm`; there's
  no client-side weather). Rain falls as stretched streaks with lightning now
  and then, and the ground darkens with a wet sheen. In winter it falls as snow
  and whitens the grass. The weather follows the camera and is sized to the
  view. No drops fall inside a room you're in.
- **Festival days.** When the engine holds the season's feast (every tenth
  day, noon to six, `clock.festival_on`), the Market Square is dressed for it.
  The stalls are cleared, bunting is strung between flagpoles round the edge,
  and the middle holds the season's set-piece. Spring's Sowing Fair has a
  maypole whose ribbons turn with the dancers. The Midsummer revels have a
  minstrels' stage, a ring of flowers and archery butts. The Harvest Feast
  has long tables laid with pumpkins, where folk sit down to eat. The
  Midwinter fire is a log bonfire whose flicker lights the square. Up to
  sixteen villagers dance in two rings turning opposite ways. The rest stand
  watching or cheering. The header shows "✦ … today" while it's on.
- **Market day** (the engine's weekly "the square fills with stalls", or once
  midway through a set-length game) puts a ring of awning stalls and wares
  round the square from nine till five.

## Files

```
web/
  index.html     isometric client: canvas + HUD
  app.js         boots Pyodide + the 3-D view, drives execute(), paints the HUD
  town3d.js      Babylon.js scene: builds the valley, animates folk, picking
  style.css      the carved-wood & parchment skin
  assets/        CC0 KayKit models (town.glb, interior.glb, chars/*.glb) + CREDITS.md + licences
  classic/       the original ASCII client (index.html, app.js, style.css)
  build.sh       bundles engine/ + clients/ -> game.zip
  game.zip       the Python source Pyodide loads (generated; commit it so deploys
                 work with no build step — rerun build.sh after engine changes)
```

Libraries load from jsDelivr at pinned versions: Pyodide 0.26.2, Babylon.js
9.30.0 (Apache-2.0) and its glTF loader. Asset rebuild instructions are in
`../tools/assets/README.md`.

## Run locally

Any static file server works — you just need HTTP (Pyodide can't `fetch`
`game.zip` over `file://`):

```bash
web/build.sh                 # (re)bundle the engine after any engine/ change
cd web
python3 -m http.server 8000
# open http://localhost:8000
```

First load pulls Pyodide (~6–10 MB) and Babylon.js from the jsDelivr CDN, plus
about 11 MB of models (roughly 5 MB compressed). Pyodide and the models load in
parallel, and everything is cached afterwards.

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
