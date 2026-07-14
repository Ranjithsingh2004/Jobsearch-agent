# Job Scout: deployment runbook for Claude Code

You are deploying a tested, production-ready FastAPI app to Vercel. Do not
rewrite application code; your job is deployment, verification, and fixing
only what blocks deployment.

## What this app is
Daily AI job-scout agent. FastAPI (entrypoint `main.py`, auto-detected by
Vercel's Python runtime), Vercel Cron at 01:00 UTC hitting `/api/cron`,
all state in a Vercel Blob store (config, secrets, seen-jobs dedup, last
digest). LLM scoring via OpenRouter free tier with NVIDIA NIM failover.
The owner configures API keys later through the web UI; nothing secret
ships in this repo.

## Deploy steps (in order)

1. **Prerequisites**: Node 18+, then `npm i -g vercel@latest`.
   Run `vercel login` if not already authenticated (interactive; let the
   owner complete the browser step).

2. **Link**: from this directory run `vercel link` and create a NEW project
   named `job-scout` under the personal scope.

3. **Blob store (critical)**: create a **Private** Blob store and connect it
   to this project. Try the CLI first: run `vercel blob --help` and use the
   store-creation subcommand (e.g. `vercel blob store add job-scout-state`),
   choosing **private** access; accept the prompt to connect it to the
   linked project so `BLOB_READ_WRITE_TOKEN` is added automatically.
   If the CLI does not support store creation in the installed version,
   stop and tell the owner to do it in the dashboard: project -> Storage ->
   Create Database -> Blob -> access: Private -> Connect, then continue.

4. **Verify env**: `vercel env ls` must show `BLOB_READ_WRITE_TOKEN` for
   Production. Do not proceed until it does.

5. **Cron hardening**: generate a secret with `openssl rand -hex 24` and add
   it: `vercel env add CRON_SECRET production` (paste the generated value).
   Vercel sends it as a Bearer token on cron invocations; the endpoint
   rejects everything else once this exists.

6. **Deploy**: `vercel deploy --prod`. Python 3.12 is pinned via
   `.python-version`; `vercel.json` already sets the cron and
   `maxDuration: 300` for `main.py`. Do not change either.

7. **Verify the deployment**:
   - `curl https://<prod-url>/api/bootstrap` must return
     `{"initialized": false, "blob_enabled": true}`.
   - If `blob_enabled` is false: the store is not connected or the deploy
     predates the env var. Fix the connection, redeploy, re-verify.
   - `curl https://<prod-url>/api/cron` must return 401 (CRON_SECRET is
     set, so unauthenticated calls are rejected). That 401 is success.
   - Confirm the cron job appears in the project's Cron Jobs section.

8. **Report back** with the production URL and these remaining human steps:
   open the URL, create the admin password, paste the API keys
   (OpenRouter, NVIDIA, Adzuna, Jooble, Gmail app password, recipient),
   press Save, press Run now, check the inbox.

## Optional local checks before deploying
`pip install -r requirements-dev.txt` then `pytest -q` (5 tests, no keys
needed). Sources fail gracefully offline; that is by design.

## Rules
- Never commit or print values of `.env*` files or anything from
  `vercel env pull`.
- Do not add dependencies. Do not change the cron schedule, `maxDuration`,
  or the storage prefix `jobscout/`.
- If deployment fails, read the build log with `vercel inspect --logs` or
  the dashboard and fix the minimal thing; the app itself is tested.
