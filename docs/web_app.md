# GridSage AI website (React)

The public-facing website is a React + TypeScript single-page app in `web/`. The Streamlit app in `app/` stays as an internal analysis tool.

## Architecture
```
data pipeline (Python) ──> data/app/*.parquet ──> src/app_data/export_web_json.py ──> web/public/data/*.json (1.4 MB)
                                                                                            │
                                               React site (static files, any free host) ◄────┘
                                                        │  only the AI Analyst page, when VITE_API_URL is set
                                                        ▼
                                               FastAPI (api/main.py) ──> Claude + 9 read-only tools
```

**Static and pre-computed.** All charts read small JSON files exported from the verified pipeline. The site has no server and no database, loads fast, and costs nothing to host.

**Exact aggregation in the browser.** The Patterns page ships sums and counts per (year, hour) and similar groupings, so any year range is combined exactly in the browser rather than by averaging averages.

**Time zones.** Hourly series are stored from a UTC start with a 1-hour step. The browser converts them to Europe/Berlin time, so clock-change days display correctly.

**AI Analyst page:**
- With `VITE_API_URL` set at build time, it is a live chat against the FastAPI `/ask` endpoint. The API allows only the origins listed in `GRIDSAGE_CORS_ORIGINS`.
- Without it, the page explains how the analyst works and never shows invented answers.

## Stack
| Part | Choice | Why |
|---|---|---|
| Framework | React 18 + TypeScript (strict) | Industry standard for analytics front ends; type safety |
| Build | Vite 5 | Fast builds; pages are code-split and the chart library is a separate chunk |
| Styling | Tailwind CSS 3 with CSS-variable tokens | Consistent design system; light and dark themes |
| Charts | Recharts 2 | Declarative, interactive tooltips |
| Icons and font | lucide-react, Inter (self-hosted) | Clean, professional look; no external font requests |
| Routing | react-router 6 | Clean URLs (`/patterns`, `/forecasting`, ...) |

## Design rules applied
- **Visual language:** an "energy control room" look, designed for this project.
  - Dark-first charcoal interface on a fine grid background, with a light mode available.
  - A slim top bar with tabs. The active tab has a glowing red underline.
  - Instrument-style panels: sharp corners, a red accent edge, small uppercase monospace labels.
  - Large monospace numbers with mini trend lines.
  - A sign-in screen with an animated power-grid pattern.
  - Fonts: Space Grotesk (UI and headings) and IBM Plex Mono (numbers and labels), self-hosted.
- **Colour:** the ColorBrewer "Reds" palette (`#fff5f0` … `#67000d`).
  - Sequential steps are used for the heatmap.
  - Two-series pairs were checked with the dataviz palette validator:
    - **Dark (default):** `#f26446` / `#c4161c` (colour-blind ΔE 15). The comparison series (ENTSO-E, weekend, expected load) is also drawn **dashed**, a second cue besides colour.
    - **Light:** `#a50f15` / `#fb6a4a` (colour-blind ΔE 24).
  - Minor baselines use neutral greys.
- **Axes and labels:** one y-axis per chart and clean tick values.
- **Accessibility:**
  - a Table view on every main chart
  - tooltips everywhere
  - keyboard-accessible controls
  - reduced motion respected for the animated sign-in background
  - scrollable tabs on mobile
- **Honesty:**
  - Caveats are shown next to their charts.
  - Every page credits ENTSO-E and OPSD and says the project is not endorsed by either.
## Pages
| URL | Content |
|---|---|
| `/` | Sign-in (Supabase Auth, email + password, one-click demo account; no self sign-up). Dashboard pages redirect here when signed out. Setup: `docs/deployment.md` step 0 |
| `/overview` | KPI cards, daily demand trend with a year filter, wind + solar share, weekend effect, key findings |
| `/patterns` | Year-range filter, typical day, weekday averages, hour × month heatmap, price vs load and residual load |
| `/forecasting` | 2019 / 2020 test periods, error by model, error by month, actual vs forecast for any week (up to 3 models) |
| `/anomalies` | Filters, events per quarter, selectable event list with a detail chart, detector sensitivity |
| `/analyst` | AI chat (when connected) and how the analyst stays grounded |
| `/about` | How the numbers are made, how results were checked, limitations, data source and credits (`/methodology` redirects here) |

## Develop and build
```
python src/app_data/export_web_json.py      # refresh web/public/data from the pipeline
python tests/test_web_data.py               # 14 checks: JSON vs verified outputs
cd web
npm install
npm run dev                                 # http://localhost:5173
npm run build                               # strict type-check + production build to web/dist
npm run preview                             # serve the build at http://localhost:4173
```
To connect the AI Analyst locally:
1. Run `uvicorn api.main:app --port 8100` with `ANTHROPIC_API_KEY` set.
2. Create `web/.env` containing `VITE_API_URL=http://127.0.0.1:8100`.

## Verified
- Strict TypeScript build passes.
- `tests/test_web_data.py` passes 14/14 (KPIs, 2019 MAPE recomputed from the hourly JSON, event positions, time zones).
- Every page was screenshotted in light and dark mode on desktop, plus phone width (390 px) for Overview, Forecasting and Anomalies. A browser error check runs on every page (0 JavaScript errors). The screenshots and error checks led to fixes for:
  - KPI rounding: 490 TWh, not 491
  - axis ticks
  - double-rounded correlations
  - a heatmap caption that was wrong in dark mode
  - mobile overflow
  - a crash on the AI Analyst page in newer browsers (an effect returned the result of `scrollIntoView`)
