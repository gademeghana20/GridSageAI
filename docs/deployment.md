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
1. On https://render.com, create a **New Web Service** from the repo:
   - Runtime: Python 3.12
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
2. Add these environment variables:
   - `ANTHROPIC_API_KEY`
   - `GRIDSAGE_CORS_ORIGINS=https://<your-site>.netlify.app`
   - `GRIDSAGE_ASK_LIMIT_PER_MIN=10`
3. In the website host, set `VITE_API_URL=https://<your-api>.onrender.com` and redeploy.

The free tier sleeps when idle, so the first answer after a pause is slow. Without this step, the AI page explains how the analyst works and the rest of the site is unaffected.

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
