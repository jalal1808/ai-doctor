# Design sources

Static design mockups. **Nothing here is served by Next.js** — it is reference material,
kept next to the app so the two don't drift apart.

| File | What it is |
|---|---|
| `index.html` | Standalone mirror of the live welcome screen (Abbott · Duphaston). Open it directly in a browser to view the design on its own. |
| `hero-splash.png` | Earlier full-bleed hero raster from the previous (Lilly) design. Not used by the app. |

The **live** welcome screen is [`../public/splash.html`](../public/splash.html) — the same
layout, with two differences: its image paths are absolute (`/abbott-duphaston-logo.png`,
`/abbott-photo-panel.png`, resolved from `frontend/public/`), and its Start button checks the
session token and routes into the app instead of logging to the console.

`index.html` points at `../public/*` for its images so both files share one copy of each
asset. If you change the design here, mirror it into `../public/splash.html` — that is the
file users actually see.
