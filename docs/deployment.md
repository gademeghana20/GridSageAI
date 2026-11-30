# Deploying GridSage AI

**Main website:** the React app in `web/`, deployed as a static site on a free host. The repository can stay private.
**Optional:** the FastAPI service (for the live AI Analyst) and the Streamlit internal tool.

## Before you deploy
- **Data terms:** the site re-uses ENTSO-E Transparency Platform data under its terms (June 2015 version reviewed; see `docs/dataset_documentation.md`). Every page credits ENTSO-E and OPSD and says the project is not endorsed by either. Keep those credits.

## 0. Sign-in with Supabase (about 5 minutes)
The website opens on a sign-in page. Accounts are handled by Supabase Auth on the free tier, with a demo account only and no self sign-up.

1. Create a free account at https://supabase.com and click **New project** (any name, e.g. `gridsage`; choose a region near you).
2. Open **Authentication → Sign In / Providers → Email**:
   - Keep **Email** enabled.
   - Turn **off** "Allow new users to sign up".
3. Open **Authentication → Users → Add user → Create new user**:
   - Email: e.g. `demo@gridsage.app`
   - Password: a simple demo password
   - Tick **Auto Confirm User**
4. Open **Project Settings → API** and copy the **Project URL** and the **anon public** key.
5. For local use, copy `web/.env.example` to `web/.env` and fill in:
   ```
   VITE_SUPABASE_URL=<Project URL>
   VITE_SUPABASE_ANON_KEY=<anon public key>
   VITE_DEMO_EMAIL=<demo email>
   VITE_DEMO_PASSWORD=<demo password>
   ```
   `web/.env` is git-ignored. For the live site, add the same four values as environment variables in the hosting provider (step A.3).

Notes:
- The anon key is public by design.
- The demo password is visible to visitors (that is what the demo button is for), so give the demo account no special rights.
- Sign-in protects the pages. The pre-computed data files remain publicly downloadable, which is fine for this public dataset.

## A. Website on Netlify (recommended, about 5 minutes)
1. Go to https://app.netlify.com and choose **Sign up / Log in with GitHub**.
2. Choose **Add new site**, then **Import an existing project**, then **GitHub**. Allow access to the private repo `GridSageAI`.
3. Fill in the build settings:
   - Base directory: `web`
   - Build command: `npm run build`
   - Publish directory: `web/dist`
   - Environment variables:
     - `NODE_VERSION = 22`
     - `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_DEMO_EMAIL`, `VITE_DEMO_PASSWORD` (from step 0)
   - In Supabase, under **Authentication → URL Configuration**, set the Site URL to your Netlify address.
4. Click **Deploy**. Page links like `/forecasting` work because of `web/public/_redirects`.
5. Optional: under **Site configuration**, then **Change site name**, pick for example `gridsage-ai`.

**Alternatives** (same build settings):
- **Vercel:** set Root Directory to `web`. It uses `web/vercel.json`.
- **Cloudflare Pages:** root `web`, output `dist`. It uses `_redirects`.
- **Render Static Site:** root `web`, publish `dist`. Add the rewrite rule `/*` to `/index.html`.

Every push to `main` redeploys automatically.

## B. Optional: live AI Analyst (FastAPI on Render)
Do this only if you want visitors to chat with the analyst. Every question costs Anthropic credit, so **set a monthly spend limit in the Anthropic Console**.
The repo includes a Render Blueprint ([`render.yaml`](../render.yaml)) with every setting filled in.

1. In the [Anthropic Console](https://console.anthropic.com), create an API key for this project and set a **monthly spend limit** (Settings → Limits).
2. On https://render.com, sign in with GitHub, then **New → Blueprint** and pick the `GridSageAI` repo.
3. Render asks for `ANTHROPIC_API_KEY`. Paste the key there. It is stored only in Render, never in git.
4. Click **Apply**. The first build takes a few minutes. Then open `https://<your-api>.onrender.com/health`; it should say `"ai_configured": true`.
5. In Netlify, add the environment variable `VITE_API_URL=https://<your-api>.onrender.com` (no trailing slash), then **Deploys → Trigger deploy**.

What the Blueprint sets up:

| Setting | Value |
|---|---|
| Plan | Free, Frankfurt region |
| Build | `pip install -r requirements-api.txt` (only the API's dependencies, pinned) |
| Start | `uvicorn api.main:app --host 0.0.0.0 --port $PORT` |
| Health check | `/health` |
| `GRIDSAGE_CORS_ORIGINS` | the Netlify site, so only it can call the API from a browser |
| `GRIDSAGE_ASK_LIMIT_PER_MIN` | 10 questions per minute across all visitors |
| `GRIDSAGE_DAILY_AI_LIMIT` | 100 questions per day across all visitors (resets if the server restarts) |

The free tier sleeps after 15 minutes without traffic, so the first visit after a pause takes up to a minute while the AI page shows "Waking up the analyst". Without this step, the AI page explains how the analyst works and the rest of the site is unaffected.

## C. Optional: Streamlit internal tool
The Streamlit app (`app/streamlit_app.py`) can still be deployed on Streamlit Community Cloud:
- main file `app/streamlit_app.py`
- Python 3.12
- secrets `ANTHROPIC_API_KEY` and `GRIDSAGE_DAILY_AI_LIMIT`

It is not needed for the public website.

## Updating data
After re-running the pipeline:
1. Run `python src/app_data/build_snapshot.py`.
2. Run `python src/app_data/export_web_json.py`.
3. Run `python tests/test_web_data.py`.
4. Commit and push. The site redeploys itself.
