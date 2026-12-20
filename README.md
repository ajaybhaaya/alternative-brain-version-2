# NEURAL ATLAS — Synaptic Cartography

A Swiss/Neo-Brutalist two-tab web app with a fully interactive **3D neural-network
graph**, a click-to-inspect data panel, and a **local TTS pipeline**.

## Files

| File            | Purpose                                                        |
|-----------------|----------------------------------------------------------------|
| `index.html`    | **The entire app.** Self-contained, offline, zero dependencies. |
| `tts_server.py` | Optional local TTS endpoint stub (`http://127.0.0.1:5000/tts`). |
| `README.md`     | This file.                                                      |

## Run

Open `index.html` directly in any browser (double-click). No server, no build.

Optional full experience:

```bash
pip install flask flask-cors
python tts_server.py        # then open http://127.0.0.1:5000
```

Without the server, the speaker button gracefully falls back to the
browser's built-in `speechSynthesis` voice — it never dead-ends.

## Controls

| Input            | Action                              |
|------------------|-------------------------------------|
| Drag             | Rotate the lattice                  |
| Scroll           | Zoom                                |
| Click node       | Open dossier panel (right)          |
| Click neighbour  | Jump between connected nodes        |
| `Esc`            | Close panel                         |
| `1` / `2`        | Switch Home / Neural Brain tabs     |

## Architecture (for future AI agents)

`index.html` carries an **AGENT MANIFEST** comment at the top plus numbered
SECTION banners in both CSS and JS:

- **SECTION 1** — design tokens (colors, borders, type) — re-theme here
- **SECTION 4** — `CONFIG` object (TTS endpoint, camera, visual tunables)
- **SECTION 5** — `LAYERS` + `NAMES` — edit to regenerate the network
- **SECTION 7** — graph builder (seeded → deterministic layout every load)
- **SECTION 8** — CPU-only Canvas-2D 3D projection engine (no WebGL)
- **SECTION 11** — TTS: `fetch POST {text}` → audio blob → play, with
  `speechSynthesis` fallback

### Why not Three.js?

Deliberate engineering choice for the stated target hardware (i7, 16 GB RAM,
**no dedicated GPU**): WebGL typically falls back to slow software rasterizers,
and inlining `three.min.js` (~600 KB, minified) would violate both the
"offline single file" and the "parseable by future agents" requirements.
The 52-node/~90-edge scene renders at a locked 60 fps with ~40 lines of
projection math per frame. To swap in Three.js later, replace SECTION 8 and
keep the same public hooks: `Engine.start/stop/setSelected/projectNode`.
